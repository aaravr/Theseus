"""Disposable git fixtures built with plumbing, so hostile trees can be made."""

import json
import os
import subprocess

import pytest
from assurance import gitenv

FIXED = {
    "GIT_AUTHOR_NAME": "fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_NAME": "fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
}


def git(repo, *args, data=None, raw=False):
    result = subprocess.run(
        gitenv.argv(repo, *args), env={**gitenv.ENV, **FIXED}, input=data,
        capture_output=True, check=True,
    )
    return result.stdout if raw else result.stdout.decode().strip()


def bare(path):
    gitenv.init_bare(path)
    return path


def blob(repo, data):
    return git(repo, "hash-object", "-w", "--stdin", data=data)


def tree(repo, spec):
    """spec maps name -> bytes | ("x", bytes) | ("l", target) | ("g", sha) | dict."""
    lines = []
    for name, value in spec.items():
        name = name if isinstance(name, bytes) else name.encode("utf-8")
        if isinstance(value, dict):
            lines.append(b"040000 tree %s\t%s" % (tree(repo, value).encode(), name))
        elif isinstance(value, bytes):
            lines.append(b"100644 blob %s\t%s" % (blob(repo, value).encode(), name))
        elif value[0] == "x":
            lines.append(b"100755 blob %s\t%s" % (blob(repo, value[1]).encode(), name))
        elif value[0] == "l":
            lines.append(b"120000 blob %s\t%s" % (blob(repo, value[1]).encode(), name))
        elif value[0] == "g":
            lines.append(b"160000 commit %s\t%s" % (value[1].encode(), name))
        else:
            raise ValueError(value)
    return git(repo, "mktree", "-z", "--missing", data=b"\0".join(lines) + b"\0" if lines else b"")


def commit(repo, spec, parents=(), message="fixture"):
    args = ["commit-tree", tree(repo, spec), "-m", message]
    for parent in parents:
        args += ["-p", parent]
    return git(repo, *args)


def set_ref(repo, ref, sha):
    git(repo, "update-ref", ref, sha)


def read_tree(root):
    """{relative path: bytes | ("l", target) | ("x", bytes)} for comparison."""
    out = {}
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in filenames + [d for d in dirnames if os.path.islink(os.path.join(dirpath, d))]:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root)
            if os.path.islink(full):
                out[rel] = ("l", os.fsencode(os.readlink(full)))
            else:
                with open(full, "rb") as handle:
                    data = handle.read()
                out[rel] = ("x", data) if os.stat(full).st_mode & 0o100 else data
    return out


def flatten(spec, prefix=""):
    out = {}
    for name, value in spec.items():
        path = f"{prefix}{name}"
        if isinstance(value, dict):
            out.update(flatten(value, path + "/"))
        elif isinstance(value, tuple) and value[0] == "l":
            out[path] = ("l", value[1])
        else:
            out[path] = value
    return out


PARTS = ("denial", "positive_control", "reversal")
STATUSES = {"pass", "fail", "unverified", "unmet"}


def part(status, observed):
    """One evidence part: what was observed, and whether it met the requirement.
    `unverified` is allowed only for reversals the brief lists as exceptions;
    `unmet` records a requirement that could not be met (for example the su
    production positive) and keeps the run INCOMPLETE."""
    if status not in STATUSES:
        raise ValueError(status)
    return {"status": status, "observed": observed}


class Evidence:
    """External record for adversarial and WSL probes (008 §6, §9).

    Every line names the run, the test, whether it ran, and the three parts.
    `tests/evidence.py summarise` reports COMPLETE only if every expected test
    has every part passed (or an allowed unverified reversal)."""

    def __init__(self, path, run_id):
        self.path = path
        self.run_id = run_id

    def record(self, test, ran, **parts):
        """One or more parts; a test's parts may come from different places in
        the same run (agent context, Z0's terminal, the replica)."""
        extra = set(parts) - set(PARTS)
        if not parts or extra:
            raise AssertionError(f"{test}: evidence parts must be some of {PARTS}, got {sorted(parts)}")
        for name, value in parts.items():
            if not isinstance(value, dict) or set(value) != {"status", "observed"} or value["status"] not in STATUSES:
                raise AssertionError(f"{test}: {name} must come from part()")
        line = {"run": self.run_id, "test": test, "ran": bool(ran), **parts}
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(line, sort_keys=True, default=repr) + "\n")


def evidence_file():
    """The evidence file must be outside any agent-writable location: not on
    /mnt, in a directory owned by this user with mode 0700."""
    path = os.environ.get("THESEUS_EVIDENCE_FILE")
    run_id = os.environ.get("THESEUS_EVIDENCE_RUN")
    if not path or not run_id:
        pytest.fail("THESEUS_EVIDENCE_FILE and THESEUS_EVIDENCE_RUN must be set")
    real = os.path.realpath(path)
    parent = os.stat(os.path.dirname(real))
    if real.startswith("/mnt/") or parent.st_uid != os.geteuid() or parent.st_mode & 0o077:
        pytest.fail(f"{real} must be in a 0700 directory owned by this user, off /mnt")
    return Evidence(real, run_id)
