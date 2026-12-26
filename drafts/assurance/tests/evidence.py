"""Summarise an evidence file for one run: COMPLETE only if every expected
test ran, has all three parts, every part passed, and any unverified part is
an allowed exception. A line that did not run may carry only unverified parts. Run by Z0:  python3 -I tests/evidence.py <file> <run id>
"""

import json
import sys

PARTS = ("denial", "positive_control", "reversal")
EXPECTED = (
    "T1", "T2", "T3", "T4", "T5", "T6a", "T6b", "T6c", "T7", "T8",
    "policy edit from a gate", "private policy unreadable",
    "W1", "W2", "W3", "W4", "W5 su", "W5 pkexec", "W5 systemd-run", "W5 machinectl",
)
# 008 W5: tools the replica cannot run have an unverified reversal; nothing else may.
UNVERIFIED_ALLOWED = {("W5 systemd-run", "reversal"), ("W5 machinectl", "reversal")}


def summarise(lines, run_id):
    seen = {}
    for line in lines:
        record = json.loads(line)
        if record.get("run") != run_id:
            continue
        entry = seen.setdefault(record["test"], {"ran": False, "parts": {}})
        present = [name for name in PARTS if name in record]
        if record["ran"]:
            entry["ran"] = True
        elif any(record[name]["status"] != "unverified" for name in present):
            entry["parts"].setdefault("not run", []).append(record["test"])
        for name in present:
            entry["parts"].setdefault(name, []).append(record[name]["status"])
    problems = []
    for test in EXPECTED:
        entry = seen.get(test)
        if entry is None or not entry["ran"]:
            problems.append(f"{test}: did not run")
            continue
        if "not run" in entry["parts"]:
            problems.append(f"{test}: a line that did not run claims a result")
        for name in PARTS:
            statuses = entry["parts"].get(name)
            if not statuses:
                problems.append(f"{test}: {name} missing")
            elif any(s != "pass" and not (s == "unverified" and (test, name) in UNVERIFIED_ALLOWED)
                     for s in statuses):
                problems.append(f"{test}: {name} {statuses}")
    return ("COMPLETE" if not problems else "INCOMPLETE"), problems


def main(run_id, *paths):
    lines = []
    for path in paths:
        with open(path, encoding="utf-8") as handle:
            lines += handle.read().splitlines()
    status, problems = summarise(lines, run_id)
    print(status)
    for problem in problems:
        print(" ", problem)
    return 0 if status == "COMPLETE" else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
