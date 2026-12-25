import fcntl
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from theseus import coordinator as loop

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def queue(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    folder = Path("docs/increments")
    folder.mkdir(parents=True)
    brief = folder / "001-test.md"
    brief.write_text("---\nstatus: todo\ncoder:\nreviewer:\nround: 1\n---\n")
    Path("Makefile").write_text("check:\n\ttouch checked\n")
    return brief


def test_retry_and_review(queue, monkeypatch):
    script = Path("agent.py")
    script.write_text(f"""
from pathlib import Path
import sys
p = Path({str(queue)!r})
name = sys.argv[1]
with open("calls", "a") as f:
    print(name, file=f)
if name == "codex":
    sys.exit("rate limit")
if name == "gemini":
    assert sys.argv[-1].endswith("as coder.")
    p.write_text(p.read_text().replace("todo","review").replace("coder:", "coder: gemini"))
else:
    assert Path("checked").exists()
    assert sys.argv[-1].endswith("as reviewer.")
    p.write_text(p.read_text().replace("review","done",1))
""")
    monkeypatch.setattr(
        loop, "COMMANDS", {n: [sys.executable, str(script), n] for n in loop.COMMANDS}
    )
    loop.run(3, 5)
    assert Path("calls").read_text().splitlines() == ["codex", "gemini", "claude"]
    assert (
        json.loads(Path("runs/providers.json").read_text())["codex"]["why"] == "quota"
    )
    assert json.loads(Path("runs/status.json").read_text())["status"] == "done"


@pytest.mark.parametrize(
    "message,expected",
    [("401 Unauthorized", "auth"), ("oops", "crash"), ("quota exceeded", "quota")],
)
def test_exit(message, expected):
    assert (
        loop.invoke([sys.executable, "-c", f"raise SystemExit({message!r})"], 3)
        == expected
    )


def test_timeout():
    assert (
        loop.invoke([sys.executable, "-c", "import time; time.sleep(5)"], 0.1)
        == "timeout"
    )


def test_no_reviewer(queue):
    queue.write_text(
        queue.read_text().replace("todo", "review").replace("coder:", "coder: codex")
    )
    Path("runs").mkdir()
    Path("runs/providers.json").write_text(
        json.dumps(
            {n: {"out_until": "2099-01-01T00:00:00Z"} for n in list(loop.COMMANDS)[1:]}
        )
    )
    loop.run(1, 1)
    assert "status: blocked" in queue.read_text()


def test_watchdog(queue):
    for status in ["coding", "blocked", "done"]:
        Path("runs").mkdir(exist_ok=True)
        Path("runs/status.json").write_text(json.dumps({"status": status}))
        subprocess.run(["sh", ROOT / "tools/watchdog.sh"], check=True)
    assert len(Path("runs/alerts.log").read_text().splitlines()) == 2


def test_failed_check_stops_review(queue, monkeypatch):
    queue.write_text(
        queue.read_text().replace("todo", "review").replace("coder:", "coder: codex")
    )
    Path("Makefile").write_text("check:\n\tfalse\n")
    monkeypatch.setattr(
        loop, "COMMANDS", {"gemini": [sys.executable, "-c", "open('ran','w')"]}
    )
    loop.run(1, 3)
    assert not Path("ran").exists()
    assert loop.read("status.json")["result"] == "check failed"


def test_scan():
    from tools.scan import PATTERN

    assert PATTERN.search(b"password=" + b"x" * 16)
    assert PATTERN.search(b"AKIA" + b"A" * 16)


def test_stale(queue):
    import os

    Path("runs").mkdir()
    path = Path("runs/status.json")
    path.write_text('{"status":"coding"}')
    os.utime(path, (1, 1))
    subprocess.run(["sh", ROOT / "tools/watchdog.sh"], check=True)
    assert "stale" in Path("runs/alerts.log").read_text()


@pytest.mark.parametrize("second_round", [False, True])
def test_publish_separate_trailers(tmp_path, monkeypatch, second_round):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")

    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    git("init", "-b", "main")

    def commit(trailer):
        git(
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "--allow-empty",
            "-m",
            "fixture",
            "-m",
            trailer,
        )

    Path("Makefile").write_text("check:\n\ttest ! -e dirty && test ! -e fail\n")
    git("add", "Makefile")
    commit("base")
    base = git("rev-parse", "HEAD")
    git("clone", "--bare", ".", "remote.git")
    git("remote", "add", "origin", str(tmp_path / "remote.git"))
    git("switch", "-c", "develop")
    Path("dirty").touch()
    Path("tools").mkdir()
    script = Path("tools/publish.sh")
    script.write_bytes((ROOT / script).read_bytes())
    commit("Coded-By: codex")
    if second_round:
        commit("Coded-By: claude")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == base
    assert not git("--git-dir=remote.git", "branch", "--list", "develop")
    commit("Reviewed-By: codex")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == base
    assert git("rev-parse", "main") == base
    Path("fail").touch()
    git("add", "fail")
    commit("Reviewed-By: gemini")
    Path("fail").unlink()
    subprocess.run(["bash", script], check=False)
    assert git("--git-dir=remote.git", "rev-parse", "main") == base
    assert git("rev-parse", "main") == base
    git("add", "-u")
    commit("Coded-By: codex")
    commit("Reviewed-By: gemini")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == base

    assert git("rev-parse", "main") == base
    git("switch", "-C", "develop", base)
    commit("Coded-By: claude")
    subprocess.run(["bash", script], check=True)
    assert not git("--git-dir=remote.git", "branch", "--list", "develop")
    assert git("--git-dir=remote.git", "rev-parse", "main") == base


@pytest.mark.parametrize("copied", [False, True])
def test_bundle_import(tmp_path, monkeypatch, copied):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")

    def git(*args):
        return subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                *args,
            ],
            text=True,
        ).strip()

    git("init", "-b", "develop")
    Path(".git/info/exclude").write_text("runs/\n")
    git("commit", "--allow-empty", "-m", "base")
    Path("runs").mkdir()
    bundle = "runs/feature.bundle"
    base = git("rev-parse", "develop")
    git("switch", "-c", "other")
    git("commit", "--allow-empty", "-m", "other")
    git("switch", "-c", "feature/001-test", "develop")
    Path("new").write_text("change")
    git("add", "new")
    git("commit", "-m", "change")
    tip = git("rev-parse", "HEAD")
    git("bundle", "create", bundle, "feature/001-test")
    git("switch", "develop")
    loop.run(0, 5)
    assert Path(bundle).exists()
    assert git("rev-parse", "HEAD") == base
    git("switch", "feature/001-test")
    git("reset", "--hard", "other")
    loop.run(0, 5)
    assert git("rev-parse", "HEAD") == git("rev-parse", "other")
    assert Path(bundle).exists()
    git("reset", "--hard", "other~1")
    if copied:
        Path("new").write_text("unrelated")
        loop.run(0, 5)
        assert Path(bundle).exists()
        assert Path("new").read_text() == "unrelated"
        Path("new").write_text("change")
    loop.run(0, 5)
    assert git("rev-parse", "HEAD") == tip
    assert Path("new").read_text() == "change"
    assert not Path(bundle).exists()
    assert git("rev-parse", "develop") == base


def watchdog():
    subprocess.run(["sh", ROOT / "tools/watchdog.sh"], check=True)


@pytest.mark.parametrize("status", ["todo", "review"])
@pytest.mark.parametrize("failure", ["check failed", "timeout", "crash"])
def test_failure_alert(queue, monkeypatch, status, failure):
    queue.write_text(queue.read_text().replace("todo", status))
    calls = []

    def fake(command, timeout):
        check = command == ["make", "check"]
        calls.append(check)
        if check:
            return "crash" if failure == "check failed" else "ok"
        return "ok" if failure == "check failed" else failure

    monkeypatch.setattr(loop, "invoke", fake)
    loop.run(3, 1)
    if failure == "check failed":
        assert calls == ([False, True] if status == "todo" else [True])
    else:
        assert calls == ([False] if status == "todo" else [True, False])
    assert loop.read("status.json")["result"] == failure
    watchdog()
    watchdog()
    log = Path("runs/alerts.log")
    assert len(log.read_text().splitlines()) == 1
    assert failure in log.read_text()
    loop.beat("ok")
    watchdog()
    loop.beat(failure)
    watchdog()
    assert len(log.read_text().splitlines()) == 2


@pytest.mark.parametrize(
    "brief", ["---\nstatus: blocked\n---", "missing", "---\ncoder: codex\n---"]
)
def test_stop_blocked(queue, monkeypatch, brief):
    queue.write_text(brief)
    monkeypatch.setattr(loop, "invoke", lambda *args: pytest.fail("unexpected agent"))
    loop.run(2, 1)
    assert loop.read("status.json")["status"] == "blocked"
    watchdog()
    watchdog()
    assert len(Path("runs/alerts.log").read_text().splitlines()) == 1


def test_scan_worktree(queue):
    subprocess.run(["git", "init"], check=True)
    subprocess.run(["git", "add", queue], check=True)
    queue.unlink()
    script = [sys.executable, ROOT / "tools/scan.py"]
    subprocess.run(script, check=True)
    Path("new").write_bytes(b"password=" + b"x" * 16)
    result = subprocess.run(script, check=False, capture_output=True)
    assert result.returncode == 1
    assert b"Possible secret in new" in result.stdout


def test_repair_and_history(queue, monkeypatch):
    subprocess.run(["git", "init", "-b", "develop"], check=True)
    queue.write_text("---\nstatus: changes\ncoder: gemini\nround: 2\n---\n")
    subprocess.run(["git", "add", queue], check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=test@example.invalid",
            "commit",
            "-m",
            "earlier round",
        ],
        check=True,
    )
    script = Path("repair.py")
    script.write_text(f"""
from pathlib import Path
import sys
p = Path({str(queue)!r})
if sys.argv[1] == "codex":
    assert sys.argv[-1].endswith("as coder.")
    p.write_text(p.read_text().replace("changes", "coding").replace("gemini", "codex"))
    p.write_text(p.read_text().replace("coding", "review"))
    import subprocess
    subprocess.run(["git", "commit", "-am", "repair"], check=True)
else:
    assert sys.argv[1] == "claude"
    assert sys.argv[-1].endswith("as reviewer.")
    p.write_text(p.read_text().replace("review", "done"))
    import subprocess
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True)
    Path("docs/reviews").mkdir()
    Path("docs/reviews/001-round2-claude.md").write_text("Reviewed-Head: " + head + "VERDICT: GO")
    subprocess.run(["git", "add", "docs"], check=True)
    subprocess.run(["git", "commit", "-m", "review", "-m", "Reviewed-By: claude"], check=True)
""")
    loop.git("config", "user.name", "Fixture")
    loop.git("config", "user.email", "a@b")
    monkeypatch.setattr(
        loop, "COMMANDS", {n: [sys.executable, str(script), n] for n in loop.COMMANDS}
    )
    loop.run(1, 5)
    assert loop.read("status.json")["status"] == "review"
    Path("runs/coders.json").unlink()
    loop.run(1, 5)
    assert loop.read("status.json")["status"] == "done"
    assert loop.read("status.json")["result"] == "ok"


def claim_first(queue, monkeypatch):
    subprocess.run(["git", "init", "-b", "develop"], check=True)
    subprocess.run(["git", "add", queue], check=True)
    subprocess.run(
        [
            "git",
            "-c",
            "user.name=Fixture",
            "-c",
            "user.email=a@b",
            "commit",
            "-m",
            "base",
        ],
        check=True,
    )
    monkeypatch.setattr(loop, "invoke", lambda *_: "crash")
    loop.run(1, 5)
    assert (
        subprocess.check_output(["git", "branch", "--show-current"], text=True).strip()
        == "feature/001-test"
    )


def test_claim_feature(queue, monkeypatch):
    claim_first(queue, monkeypatch)


def test_next_claim_waits_for_merge(queue, monkeypatch):
    claim_first(queue, monkeypatch)

    def git(*args):
        return subprocess.check_output(
            ["git", "-c", "user.name=Fixture", "-c", "user.email=a@b", *args],
            text=True,
        ).strip()

    queue.with_name("002-next.md").write_text(queue.read_text())
    queue.write_text(queue.read_text().replace("todo", "done"))
    git("add", "docs")
    git("commit", "-m", "GO")
    git("update-ref", "refs/remotes/origin/develop", "develop")
    loop.run(1, 5)
    assert git("branch", "--show-current") == "feature/001-test"
    git("update-ref", "refs/remotes/origin/develop", "HEAD")
    loop.run(1, 5)
    assert git("branch", "--show-current") == "feature/002-next"
    assert git("rev-parse", "HEAD") == git("rev-parse", "origin/develop")


@pytest.mark.parametrize(
    "case",
    [
        "pass",
        "missing",
        "self",
        "adjacent",
        "unmarked",
        "side_unmarked",
        "forged",
        "body",
        "stale",
        "later",
        "alternate_name",
        "side",
        "fail",
        "moved",
        "auth",
        "merged",
        "diverged",
        "changes",
        "absent",
    ],
)
def test_feature_publish(queue, tmp_path, monkeypatch, case):
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")
    monkeypatch.setenv("PATH", f"{tmp_path}:{os.environ['PATH']}")
    monkeypatch.setenv("CASE", case)

    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()

    git("init", "-b", "main")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "a@b")
    queue.write_text(
        queue.read_text().replace("round: 1", "round: 2") + "# Sample title\n"
    )
    if case == "alternate_name":
        queue = queue.rename(queue.with_name("001-other.md"))
    Path("Makefile").write_text("check:\n\ttest ! -e dirty && test ! -e fail\n")
    git("add", ".")
    git("commit", "-m", "base")
    git("branch", "develop")
    git("clone", "--bare", ".", "remote.git")
    git("remote", "add", "origin", str(tmp_path / "remote.git"))
    git("switch", "-c", "feature/001-test")
    if case == "fail":
        Path("fail").touch()
        git("add", "fail")
    if case in ("side", "side_unmarked"):
        git("switch", "-c", "repair")
    git("commit", "--allow-empty", "-m", "work", "-m", "Coded-By: codex")
    if case in ("unmarked", "side_unmarked"):
        git("commit", "--allow-empty", "-m", "no coder")
    if case in ("side", "side_unmarked"):
        git("switch", "feature/001-test")
        git("merge", "--no-ff", "repair", "-m", "merge", "-m", "Coded-By: claude")
    if case != "adjacent":
        git("commit", "--allow-empty", "-m", "repair", "-m", "Coded-By: claude")
    if case != "missing":
        reviewer = "codex" if case in ("self", "adjacent", "side") else "gemini"
        reviews = Path("docs/reviews")
        reviews.mkdir()
        (reviews / f"001-round1-{reviewer}.md").write_text("VERDICT: GO\n")
        if case != "absent":
            verdict = "CHANGES" if case == "changes" else "GO"
            (reviews / f"001-round2-{reviewer}.md").write_text(
                f"Reviewed-Head: {git('rev-parse', 'HEAD')}\nVERDICT: {verdict}\n"
            )
        queue.write_text(queue.read_text().replace("todo", "done"))
        if case == "body":
            queue.write_text(queue.read_text() + "extra")
        if case == "forged":
            Path("code").touch()
            git("add", "code")
        if case == "stale":
            git("commit", "--allow-empty", "-m", "later", "-m", "Coded-By: claude")
        git("add", "docs")
        git("commit", "--allow-empty", "-m", "GO", "-m", f"Reviewed-By: {reviewer}")

    if case == "later":
        git("commit", "--allow-empty", "-m", "later", "-m", "Coded-By: claude")
    tip = git("rev-parse", "HEAD")
    if case == "merged":
        git("branch", "-f", "develop", tip)
        git("push", "origin", "develop")
    if case == "diverged":
        other = git("commit-tree", "main^{tree}", "-p", "main", "-m", "other")
        git("push", "origin", f"{other}:refs/heads/feature/001-test")
    Path("dirty").touch()
    Path("tools").mkdir()
    for name in ("publish.sh", "notify.sh", "gate.py", "review.py"):
        (Path("tools") / name).write_bytes((ROOT / "tools" / name).read_bytes())
    Path("gh").write_text("""#!/bin/sh
echo "$@" >> calls
case "$1 $2" in
    "auth status") test "$CASE" != auth ;;
    "repo view") echo https://example.invalid/repo ;;
    "pr list") if test -f opened; then echo 42; fi ;;
    "pr create") touch opened; echo https://example.invalid/repo/pull/42 ;;
    "pr view") if test "$CASE" = moved; then echo stale; else git rev-parse HEAD; fi ;;
    "pr comment") exit 0 ;;
    "pr merge")
        set -e
        while test "$#" -gt 0 && test "$1" != --body; do shift; done
        merge=$(git commit-tree HEAD^{tree} -p develop -p HEAD -m Merge -m "$2")
        git push origin "$merge:refs/heads/develop"
        git branch -f develop "$merge" ;;
    *) exit 1 ;;
esac
""")
    Path("gh").chmod(0o755)
    for _ in range(2):
        subprocess.run(["bash", "tools/publish.sh"], check=True)
    calls = Path("calls").read_text()
    assert "pr merge" not in calls
    for branch in ("main", "develop"):
        assert git("--git-dir=remote.git", "rev-parse", branch) == git(
            "rev-parse", branch
        )
        assert git("rev-parse", branch) == (
            tip
            if case == "merged" and branch == "develop"
            else git("rev-list", "--max-parents=0", "HEAD")
        )
    if case == "auth":
        assert "pr " not in calls
        assert (
            "gh authentication unavailable, run gh auth login"
            in Path("runs/alerts.log").read_text()
        )
        return
    if case == "merged":
        assert "pr " not in calls
        assert not git("--git-dir=remote.git", "branch", "--list", "feature/*")
        return
    if case == "diverged":
        assert "pr " not in calls
        assert git("--git-dir=remote.git", "rev-parse", "feature/001-test") == other
        assert "diverged feature/001-test" in Path("runs/publish.log").read_text()
        return
    assert git("--git-dir=remote.git", "rev-parse", "feature/001-test") == tip
    assert calls.count("pr create") == 1
    assert "--base develop" in calls and "Sample title" in calls and queue.name in calls
    if case not in ("pass", "fail", "moved", "alternate_name"):
        assert "pr comment" not in calls
    if case in ("pass", "alternate_name"):
        assert f"make check passed for {tip}" in calls
    if case == "moved":
        assert f"make check passed for {tip}" in calls
        assert (
            "PR head changed for feature/001-test"
            in Path("runs/alerts.log").read_text()
        )
    if case in ("changes", "absent"):
        assert "pr comment" not in calls
    if case == "fail":
        assert f"make check failed for {tip}" in calls
        assert Path("runs/publish.log").read_text().count(f"check failed {tip}") == 1
    if case in ("fail", "pass"):
        assert calls.count("pr comment") == (2 if case == "pass" else 1)
        assert "pr comment" in calls and tip in calls and case in calls


@pytest.mark.parametrize("skipped", ["blocked", "proposed", "coding", "unknown"])
@pytest.mark.parametrize("eligible", ["todo", "changes", "review"])
def test_queue_eligibility(queue, monkeypatch, skipped, eligible):
    template = queue.read_text()
    queue.write_text(template.replace("todo", skipped))
    monkeypatch.setattr(loop, "invoke", lambda *args: pytest.fail("unexpected agent"))
    loop.run(1, 1)
    later = queue.with_name("002-next.md")
    later.write_text(template.replace("todo", eligible))
    path, fields = loop.current()
    assert path == later and fields["status"] == eligible


def test_lock_and_recovery(queue):
    queue.write_text(queue.read_text().replace("todo", "coding").replace("1", "2"))
    Path("runs").mkdir()
    loop.save("worker.json", {"increment": queue.name, "pid": 99999999})
    with Path("runs/coordinator.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        loop.run(0, 1)
        assert not Path("runs/status.json").exists()
        assert "coding" in queue.read_text()
    loop.run(0, 1)
    assert loop.current()[1]["status"] == "todo"
    assert loop.current()[1]["round"] == "2"


@pytest.mark.parametrize("raw", ["{", "[]", '{"codex":{"out_until":"bad"}}'])
def test_bad_providers(queue, monkeypatch, raw, capsys):
    Path("runs").mkdir()
    Path("runs/providers.json").write_text(raw)
    monkeypatch.setattr(loop, "invoke", lambda *_: "crash")
    loop.run(1, 1)
    assert loop.read("status.json")["provider"] == "codex"
    assert "providers.json" in capsys.readouterr().err


def test_naive_time(queue, monkeypatch):
    Path("runs").mkdir()
    loop.save("providers.json", {"codex": {"out_until": "2099-01-01T00:00:00"}})
    monkeypatch.setattr(loop, "invoke", lambda *_: "crash")
    loop.run(1, 1)
    assert loop.read("status.json")["provider"] == "gemini"


def test_provider_errors():
    assert loop.invoke([sys.executable, "-c", "print('quota exceeded')"], 3) == "quota"
    assert (
        loop.invoke([sys.executable, "-c", "exit('FAILED test_authentication')"], 3)
        == "crash"
    )


def test_gate(queue, monkeypatch):
    config = Path("home/.config/gh")
    config.mkdir(parents=True)
    (config / "hosts.yml").touch()
    monkeypatch.setenv("HOME", str(Path("home").resolve()))
    for key in ("GH_CONFIG_DIR", "GITHUB_CANARY", "CANARY_TOKEN"):
        monkeypatch.setenv(key, str(config.resolve()))
    Path("shared").mkdir()
    Path(".venv").symlink_to("shared")
    Path("Makefile").write_text("""check:
	test -z "$$GH_CONFIG_DIR$$GITHUB_CANARY$$CANARY_TOKEN"
	test ! -e "$$HOME/.config/gh/hosts.yml"
	touch .venv/probe
""")
    assert loop.invoke(["make", "check"], 5) == "ok"
    assert not Path("shared/probe").exists()


def test_gate_refuses_missing_unshare(queue, monkeypatch):
    from tools import gate

    def unavailable(*args, **kwargs):
        raise FileNotFoundError

    monkeypatch.setattr(subprocess, "run", unavailable)
    monkeypatch.setattr(subprocess, "call", lambda *_a, **_kw: pytest.fail("gate ran"))
    with pytest.raises(SystemExit, match="unshare -rn unavailable"):
        gate.check(Path("."))


def test_recover_foreign_pid(queue, monkeypatch):
    expected = queue.read_text().replace("round: 1", "round: 2")
    queue.write_text(expected.replace("todo", "coding"))
    Path("runs").mkdir()
    loop.save("worker.json", {"increment": queue.name, "pid": 123})

    def denied(pid, sig):
        assert (pid, sig) == (123, 0)
        raise PermissionError

    monkeypatch.setattr(os, "kill", denied)
    loop.recover()
    assert queue.read_text() == expected
    assert not Path("runs/worker.json").exists()


@pytest.mark.parametrize(
    "raw", [None, "{", "[1]", "{}", '{"pid":1}', '{"pid":0,"increment":"001-test.md"}']
)
def test_unusable_worker(queue, monkeypatch, raw):
    original = queue.read_text().replace("todo", "coding")
    queue.write_text(original)
    Path("runs").mkdir()
    if raw is not None:
        Path("runs/worker.json").write_text(raw)
    monkeypatch.setattr(os, "kill", lambda *_: pytest.fail("invalid worker"))
    loop.recover()
    assert queue.read_text() == original


def test_failed_state_write(queue, monkeypatch):
    Path("runs").mkdir()
    loop.save("status.json", {"status": "todo"})

    def fail_sync(fd):
        raise OSError("sync failed")

    monkeypatch.setattr(os, "fsync", fail_sync)
    with pytest.raises(OSError, match="sync failed"):
        loop.save("status.json", {"status": "coding"})
    assert loop.read("status.json") == {"status": "todo"}


def test_gate_network(queue):
    if subprocess.run(["/bin/sh", "-c", "unshare -rn true"], check=False).returncode:
        pytest.skip("unshare -rn unavailable")
    namespace = os.readlink("/proc/self/ns/net")
    Path("probe.py").write_text(f"""
import os
import socket

assert os.readlink("/proc/self/ns/net") != {namespace!r}
try:
    socket.create_connection(("192.0.2.1", 443), timeout=1)
except OSError as exc:
    import errno
    assert exc.errno in (errno.ENETUNREACH, errno.EPERM, errno.EACCES)
else:
    raise AssertionError("network connection succeeded")
""")
    Path("Makefile").write_text("check:\n\tpython3 probe.py\n")
    assert loop.invoke(["make", "check"], 5) == "ok"
