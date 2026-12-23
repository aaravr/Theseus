import json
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

    commit("base")
    base = git("rev-parse", "HEAD")
    git("clone", "--bare", ".", "remote.git")
    git("remote", "add", "origin", str(tmp_path / "remote.git"))
    Path("tools").mkdir()
    script = Path("tools/publish.sh")
    script.write_bytes((ROOT / script).read_bytes())
    commit("Coded-By: codex")
    if second_round:
        commit("Coded-By: claude")
    commit("Reviewed-By: codex")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == base
    git("reset", "--soft", "HEAD~1")
    commit("Reviewed-By: gemini")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == git("rev-parse", "HEAD")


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
    subprocess.run(["git", "init"], check=True)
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
else:
    assert sys.argv[1] == "claude"
    assert sys.argv[-1].endswith("as reviewer.")
    p.write_text(p.read_text().replace("review", "done"))
""")
    monkeypatch.setattr(
        loop, "COMMANDS", {n: [sys.executable, str(script), n] for n in loop.COMMANDS}
    )
    loop.run(1, 5)
    assert loop.read("status.json")["status"] == "review"
    Path("runs/coders.json").unlink()
    loop.run(1, 5)
    assert loop.read("status.json")["status"] == "done"
