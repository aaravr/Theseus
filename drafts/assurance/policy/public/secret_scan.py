"""Secret scan over the candidate manifest (008 §4). Reports paths only.

Walks the manifest the runner wrote, not `git ls-files`, so no ignore rules
apply. Usage: python -I secret_scan.py /manifest/source.json /src
Exit 0: nothing found. 1: possible secret. 2: the scan could not complete.
"""

import json
import os
import re
import sys

PATTERN = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|(?:AKIA|ASIA)[A-Z0-9]{16}"
    rb"|gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[\w]{40,}|sk-[\w-]{20,}"
    rb"""|(?i:\b(?:password|passwd|api[_-]?key|secret|token)\b["']?\s*[:=]\s*["']?[\w/+.-]{8,})"""
)
FILE_MODES = {"100644", "100755"}


def main(manifest_path, root):
    with open(manifest_path, encoding="utf-8") as handle:
        entries = json.load(handle)["entries"]
    found = False
    for entry in entries:
        if entry["mode"] not in FILE_MODES:
            continue
        fd = os.open(os.path.join(root, entry["path"]), os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as handle:
            if PATTERN.search(handle.read()):
                print("Possible secret in", entry["path"])
                found = True
    print(f"scanned {len(entries)} entries")
    return 1 if found else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main(sys.argv[1], sys.argv[2]))
    except (OSError, ValueError, KeyError, IndexError) as error:
        print(f"scan incomplete: {type(error).__name__}")
        raise SystemExit(2)
