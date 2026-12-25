import argparse
import json
import os
import re
import signal
import subprocess
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

COMMANDS = {
    "codex": ["codex", "exec", "-s", "workspace-write", "-C", "."],
    "gemini": ["gemini", "--approval-mode", "yolo", "-p"],
    "claude": ["claude", "--permission-mode", "acceptEdits", "-p"],
    "qwen-local": ["codex", "exec", "-p", "local", "-s", "workspace-write", "-C", "."],
}
RUNS = Path("runs")


def read(name):
    path = RUNS / name
    return json.loads(path.read_text()) if path.exists() else {}


def save(name, data):
    tmp = RUNS / (name + ".tmp")
    tmp.write_text(json.dumps(data) + "\n")
    tmp.replace(RUNS / name)


def invoke(command, timeout):
    try:
        with subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        ) as proc:
            try:
                output, _ = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                return "timeout"
    except OSError:
        return "crash"
    if not proc.returncode:
        return "ok"
    message = output[-4096:].lower()
    if re.search(rb"quota|rate[ _-]?limit|\b429\b|resource_exhausted", message):
        return "quota"
    if re.search(
        rb"unauthorized|authentication|invalid api key|\b401\b|login required", message
    ):
        return "auth"
    return "crash"


DISPATCHABLE = {"todo", "changes", "review"}


def current():
    pending = None
    for path in sorted(Path("docs/increments").glob("[0-9][0-9][0-9]-*.md")):
        match = re.match(r"---\n(.*?)^---$", path.read_text(), re.MULTILINE | re.DOTALL)
        if not match:
            return path, {"status": "blocked"}
        header = match[1]
        fields = dict(
            line.split(": ", 1) for line in header.splitlines() if ": " in line
        )
        if not fields.get("status"):
            return path, {"status": "blocked"}
        if fields["status"] in DISPATCHABLE:
            return path, fields
        # Keep unfinished work visible in the heartbeat when the queue is idle.
        if fields["status"] != "done" and pending is None:
            pending = path, fields
    return pending or (None, {"status": "done"})


def beat(result="", provider=""):
    path, fields = current()
    save(
        "status.json",
        dict(
            fields,
            increment=path.name if path else None,
            heartbeat=datetime.now(UTC).isoformat(),
            result=result,
            provider=provider,
        ),
    )
    return path, fields


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def resume_develop():
    # The publisher fetches origin. Only follow a merge that includes our tip.
    if not git("branch", "--show-current").startswith("feature/"):
        return
    remote = "refs/remotes/origin/develop"
    if not git("for-each-ref", "--format=%(objectname)", remote):
        return
    for ref in ("HEAD", "refs/heads/develop"):
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", ref, remote], check=False
        ).returncode:
            return
    if not git("status", "--porcelain", "--untracked-files=no"):
        git("switch", "develop")
        git("merge", "--ff-only", remote)


def claim(path):
    branch = f"feature/{path.stem}"
    active = git("branch", "--show-current")
    if active == branch:
        return True
    if active != "develop":
        # Do not stack another increment on a feature awaiting merge.
        return False
    if git("branch", "--list", branch):
        git("switch", branch)
    else:
        git("switch", "-c", branch, "develop")
    return True


def import_bundle():
    if (RUNS / "develop.bundle").exists():
        return False
    bundle = RUNS / "feature.bundle"
    if not bundle.exists():
        return True

    try:
        branch = git("symbolic-ref", "HEAD")
        if not branch.startswith("refs/heads/feature/"):
            return False
        git("bundle", "verify", bundle)
        heads = git("bundle", "list-heads", bundle).split()
        if len(heads) != 2 or heads[1] != branch:
            return False
        tip = heads[0]
        git("fetch", "--no-tags", "--no-write-fetch-head", bundle, heads[1])
        git("merge-base", "--is-ancestor", "HEAD", tip)
        git("diff", "--cached", "--quiet", "HEAD", "--")
        if git("status", "--porcelain", "--untracked-files=normal"):
            # A sandbox may have copied the finished tree back for handoff.
            # Compare it using an isolated index before moving the branch.
            with tempfile.TemporaryDirectory() as folder:
                env = dict(os.environ, GIT_INDEX_FILE=str(Path(folder) / "index"))
                subprocess.run(["git", "read-tree", tip], env=env, check=True)
                subprocess.run(["git", "diff", "--quiet", "--"], env=env, check=True)
                if subprocess.check_output(
                    ["git", "ls-files", "--others", "--exclude-standard"], env=env
                ):
                    return False
            git("reset", "--mixed", tip)
        else:
            git("merge", "--ff-only", tip)
        bundle.unlink()
        return True
    except (OSError, subprocess.CalledProcessError):
        return False


def run(steps, timeout):
    RUNS.mkdir(exist_ok=True)
    if not import_bundle():
        beat("bundle refused")
        return
    if steps and Path(".git").exists():
        resume_develop()
    path, fields = beat()
    for _ in range(steps):
        status = fields["status"]
        if status not in DISPATCHABLE:
            break
        if Path(".git").exists():
            if not claim(path):
                beat("waiting for develop")
                break
            # An existing branch may have progressed since it was cut.
            if current() != (path, fields):
                path, fields = beat()
                continue
        review = status == "review"
        history = read("coders.json")
        coders = history.setdefault(path.name, [])
        if review and Path(".git").exists():
            changes = subprocess.check_output(
                ["git", "log", "-p", "--", str(path)], text=True
            )
            for name in re.findall(r"^\+coder: (\S+)", changes, re.MULTILINE):
                if name not in coders:
                    coders.append(name)
        if fields.get("coder") and fields["coder"] not in coders:
            coders.append(fields["coder"])
        providers = read("providers.json")
        now = datetime.now(UTC)
        provider = next(
            (
                p
                for p in COMMANDS
                if not (review and p in coders)
                and (
                    p not in providers
                    or datetime.fromisoformat(providers[p]["out_until"]) <= now
                )
            ),
            None,
        )
        if not provider:
            if review:
                path.write_text(
                    path.read_text().replace("status: " + status, "status: blocked", 1)
                    + "\nBlocked because no eligible reviewer is available.\n"
                )
                subprocess.run(
                    [
                        "git",
                        "commit",
                        "-m",
                        "Block review without an eligible provider",
                        "--",
                        str(path),
                    ],
                    check=False,
                )
            beat("no eligible provider")
            break
        if status == "review" and invoke(["make", "check"], timeout) != "ok":
            beat("check failed")
            break
        if not review and provider not in coders:
            coders.append(provider)
        save("coders.json", history)
        role = "reviewer" if review else "coder"
        prompt = "Follow OPERATING.md in this repository. "
        if review:
            prompt += "Edit only the review report and brief. Do not edit code. "
        beat("running", provider)
        result = invoke(
            [
                *COMMANDS[provider],
                f"{prompt}Continue as {role}.",
            ],
            timeout,
        )
        if not import_bundle():
            beat("bundle refused", provider)
            break
        if result in ("quota", "auth"):
            providers = read("providers.json")
            providers[provider] = {
                "why": result,
                "out_until": (datetime.now(UTC) + timedelta(hours=1)).isoformat(),
            }
            save("providers.json", providers)
        elif (
            not review and result == "ok" and invoke(["make", "check"], timeout) != "ok"
        ):
            result = "check failed"
        path, fields = beat(result, provider)
        if result not in ("ok", "quota", "auth"):
            break


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--steps", type=int, default=1)
    parser.add_argument("--timeout", type=int, default=1200)
    args = parser.parse_args()
    run(args.steps, args.timeout)
