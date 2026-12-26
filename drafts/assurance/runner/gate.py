#!/usr/bin/python3 -IB
"""Entry point. `-I` drops the script directory from sys.path and `-B` writes
no bytecode. Before importing anything from the package, check that this
directory is the protected installation: root-owned, writable by no one else,
no links, not on the Windows filesystem."""

import os
import stat
import sys

HERE = os.path.dirname(os.path.realpath(__file__))


def _bootstrap_refusal(root):
    if root == "/mnt" or root.startswith("/mnt/"):
        return f"{root} is on the Windows filesystem"
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        for full in [dirpath] + [os.path.join(dirpath, n) for n in dirnames + filenames]:
            st = os.lstat(full)
            if stat.S_ISLNK(st.st_mode):
                return f"{full} is a link"
            if st.st_uid != 0 or st.st_mode & 0o022:
                return f"{full} is not root-owned and protected"
    return None


if __name__ == "__main__":
    refusal = _bootstrap_refusal(HERE)
    if refusal:
        raise SystemExit(f"refused: {refusal}")
    sys.path.insert(0, HERE)
    from assurance.cli import main
    raise SystemExit(main(runner_dir=HERE))
