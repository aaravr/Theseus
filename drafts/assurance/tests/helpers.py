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


class Evidence:
    """External record for adversarial and WSL probes (008 §6, §9)."""

    def __init__(self, path):
        self.path = path

    def record(self, test, **fields):
        required = {"ran", "denial", "positive_control", "reversal"}
        missing = required - set(fields)
        if missing:
            raise AssertionError(f"{test}: evidence missing {sorted(missing)}")
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"test": test, **fields}, sort_keys=True) + "\n")


def evidence_file():
    path = os.environ.get("THESEUS_EVIDENCE_FILE")
    if not path:
        pytest.fail("THESEUS_EVIDENCE_FILE must name the external evidence file")
    return Evidence(path)
