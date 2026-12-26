"""Refuse configuration, policy and executables from untrusted locations.

The Windows filesystem (/mnt/*) is writable from Windows-side processes that
are outside the threat model's control, so nothing the runner trusts may live
there (008 W3). Trusted files must also not be writable by anyone but their
owner, and must be owned by root or by the runner's own user.
"""

import os
import shutil
import stat

# A test build may change this; the installed runner never does.
GUARDED_PREFIXES = ("/mnt/",)

SAFE_PATH = "/usr/bin:/bin"


class PathGuardError(Exception):
    pass


def refuse_guarded(path):
    real = os.path.realpath(path)
    for prefix in GUARDED_PREFIXES:
        if real == prefix.rstrip("/") or real.startswith(prefix):
            raise PathGuardError(f"refused: {real} is under {prefix}")
    return real


def _check_owner_and_mode(real, st):
    if st.st_uid not in (0, os.geteuid()):
        raise PathGuardError(f"refused: {real} is owned by uid {st.st_uid}")
    writable_by_others = st.st_mode & (stat.S_IWGRP | stat.S_IWOTH)
    if not writable_by_others:
        return
    # A root-owned sticky directory such as /tmp lets others create entries
    # but not replace ours.
    if stat.S_ISDIR(st.st_mode) and st.st_mode & stat.S_ISVTX and st.st_uid == 0:
        return
    raise PathGuardError(f"refused: {real} is writable by group or others")


def _check_ancestors(real):
    parent = os.path.dirname(real)
    while True:
        _check_owner_and_mode(parent, os.stat(parent))
        if parent == "/":
            return
        parent = os.path.dirname(parent)


def require_trusted_file(path):
    real = refuse_guarded(path)
    st = os.stat(real)
    if not stat.S_ISREG(st.st_mode):
        raise PathGuardError(f"refused: {real} is not a regular file")
    _check_owner_and_mode(real, st)
    _check_ancestors(real)
    return real


def require_trusted_dir(path):
    real = refuse_guarded(path)
    st = os.stat(real)
    if not stat.S_ISDIR(st.st_mode):
        raise PathGuardError(f"refused: {real} is not a directory")
    _check_owner_and_mode(real, st)
    _check_ancestors(real)
    return real


def require_trusted_tree(path):
    """A directory, and every file and directory below it, is trusted."""
    root = require_trusted_dir(path)
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for name in dirnames + filenames:
            full = os.path.join(dirpath, name)
            st = os.lstat(full)
            if stat.S_ISLNK(st.st_mode):
                raise PathGuardError(f"refused: {full} is a symlink")
            refuse_guarded(full)
            _check_owner_and_mode(full, st)
    return root


def require_trusted_executable(name):
    found = shutil.which(name, path=SAFE_PATH)
    if found is None:
        raise PathGuardError(f"refused: {name} not found on {SAFE_PATH}")
    return require_trusted_file(found)
