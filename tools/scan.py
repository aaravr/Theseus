"""Report paths only, never print credential values."""

import os
import re
import subprocess
from pathlib import Path

PATTERN = re.compile(
    rb"-----BEGIN (?:[A-Z0-9 ]+ )?PRIVATE KEY-----|(?:AKIA|ASIA)[A-Z0-9]{16}"
    rb"|gh[pousr]_[a-zA-Z0-9]{30,}|github_pat_[\w]{40,}|sk-[\w-]{20,}"
    rb"""|(?i:\b(?:password|passwd|api[_-]?key|secret|token)\b["']?\s*[:=]\s*["']?[\w/+.-]{8,})"""
)

if __name__ == "__main__":
    found = False
    command = ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"]
    for raw in subprocess.check_output(command).split(b"\0")[:-1]:
        path = Path(os.fsdecode(raw))
        if path.is_symlink():
            continue
        try:
            data = path.read_bytes()
        except FileNotFoundError:
            continue
        if PATTERN.search(data):
            print("Possible secret in", path)
            found = True
    raise SystemExit(found)
