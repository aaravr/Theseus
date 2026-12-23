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


def test_publish_separate_trailers(tmp_path, monkeypatch):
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
    commit("Reviewed-By: codex")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == base
    git("reset", "--soft", "HEAD~1")
    commit("Reviewed-By: gemini")
    subprocess.run(["bash", script], check=True)
    assert git("--git-dir=remote.git", "rev-parse", "main") == git("rev-parse", "HEAD")
