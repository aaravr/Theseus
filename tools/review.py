"""Check the review against its single parent, including file modes and raw bodies."""

import re
import subprocess
import sys


def git(*args):
    return subprocess.check_output(["git", *args])


def body(commit, brief):
    data = git("show", f"{commit}:{brief}")
    header = re.match(rb"---\n.*?^---(?:\n|$)", data, re.MULTILINE | re.DOTALL)
    if not header:
        sys.exit("Invalid brief")
    return data[header.end() :]


def validate(parent, tip, brief, report):
    if git("show", "-s", "--format=%P", tip).decode().strip() != parent:
        sys.exit("Unexpected review history")
    paths = git("diff", "--no-renames", "--name-only", "-z", parent, tip).split(b"\0")[
        :-1
    ]
    if report.encode() not in paths or any(
        path != brief.encode() and not path.startswith(b"docs/reviews/")
        for path in paths
    ):
        sys.exit("Unexpected review paths")
    if git("ls-tree", parent, brief)[:6] != git("ls-tree", tip, brief)[:6] or body(
        parent, brief
    ) != body(tip, brief):
        sys.exit("Review changed brief body or mode")
    lines = git("show", f"{tip}:{report}").splitlines()
    if [line for line in lines if line.startswith(b"Reviewed-Head:")] != [
        f"Reviewed-Head: {parent}".encode()
    ]:
        sys.exit("Missing or stale reviewed head")


if __name__ == "__main__":
    validate(*sys.argv[1:])
