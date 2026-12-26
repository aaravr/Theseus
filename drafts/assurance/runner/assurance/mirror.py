"""Fetch exactly the named head and base refs into a bare mirror (008 §2.1-2.2).

The URL comes from the runner's configuration only. After the fetch, the
fetched commits must equal the intended full commit IDs; anything else,
including a remote ref that has not caught up or has moved on, is refused.
"""

import os
import re
from pathlib import Path

from . import gitenv

SHA1 = re.compile(r"^[0-9a-f]{40}$")
REF = re.compile(r"^refs/(?:heads/[A-Za-z0-9._/-]+|pull/[0-9]+/head)$")
LOCAL = {"head": "refs/theseus/head", "base": "refs/theseus/base"}


class FetchRefused(Exception):
    pass


def check_sha(sha):
    if not isinstance(sha, str) or not SHA1.match(sha):
        raise FetchRefused(f"not a full commit ID: {sha!r}")
    return sha


def check_ref(ref):
    if not isinstance(ref, str) or not REF.match(ref):
        raise FetchRefused(f"ref not allowed: {ref!r}")
    parts = ref.split("/")
    for part in parts:
        if part in ("", ".", "..") or part.startswith(".") or part.endswith(".lock"):
            raise FetchRefused(f"ref not allowed: {ref!r}")
    if ".." in ref or "@{" in ref or ref.endswith("/"):
        raise FetchRefused(f"ref not allowed: {ref!r}")
    return ref


def ensure(git_dir):
    git_dir = Path(git_dir)
    if not git_dir.exists():
        git_dir.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        gitenv.init_bare(git_dir)
        os.chmod(git_dir, 0o700)
    return git_dir


def fetch_exact(git_dir, url, head_ref, head_sha, base_ref, base_sha):
    """Fetch both refs and return {"head": sha, "base": sha} once verified."""
    wanted = {
        "head": (check_ref(head_ref), check_sha(head_sha)),
        "base": (check_ref(base_ref), check_sha(base_sha)),
    }
    for local in LOCAL.values():
        gitenv.run(git_dir, "update-ref", "-d", local)
    refspecs = [f"+{ref}:{LOCAL[key]}" for key, (ref, _) in wanted.items()]
    gitenv.run(
        git_dir, "fetch", "--quiet", "--no-tags", "--no-recurse-submodules",
        "--no-write-fetch-head", url, *refspecs,
    )
    got = {}
    for key, (ref, sha) in wanted.items():
        try:
            fetched = gitenv.rev_parse(git_dir, f"{LOCAL[key]}^{{commit}}")
        except gitenv.GitError as error:
            raise FetchRefused(f"{key} {ref}: not fetched") from error
        if fetched != sha:
            raise FetchRefused(
                f"{key} {ref}: remote is at {fetched}, intended {sha} (stale or moved)"
            )
        got[key] = fetched
    return got
