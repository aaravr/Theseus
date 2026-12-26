"""The evidence summary cannot report COMPLETE with a missing, failed, unmet
or disallowed unverified part, or with lines from another run."""

import json

import evidence
from helpers import part


def line(test, run="r1", ran=True, **parts):
    return json.dumps({"run": run, "test": test, "ran": ran, **parts})


def full(run="r1", status="pass"):
    return [line(t, run, denial=part(status, 1), positive_control=part("pass", 1), reversal=part("pass", 1))
            for t in evidence.EXPECTED]


def test_all_parts_passed_is_complete():
    assert evidence.summarise(full(), "r1") == ("COMPLETE", [])


def test_parts_may_come_from_separate_lines():
    lines = []
    for t in evidence.EXPECTED:
        lines += [line(t, denial=part("pass", 1)), line(t, positive_control=part("pass", 1)),
                  line(t, reversal=part("pass", 1))]
    assert evidence.summarise(lines, "r1")[0] == "COMPLETE"


def test_another_run_does_not_count():
    assert evidence.summarise(full(run="r0"), "r1")[0] == "INCOMPLETE"


def test_missing_failed_unmet_or_disallowed_unverified_is_incomplete():
    for status in ("fail", "unmet", "unverified"):
        status_, problems = evidence.summarise(full(status=status), "r1")
        assert status_ == "INCOMPLETE" and len(problems) == len(evidence.EXPECTED)
    lines = full()[1:]
    assert evidence.summarise(lines, "r1")[1] == [f"{evidence.EXPECTED[0]}: did not run"]


def test_only_listed_reversals_may_be_unverified():
    lines = [line(t, denial=part("pass", 1), positive_control=part("pass", 1),
                  reversal=part("unverified" if t in ("W5 machinectl", "W5 systemd-run") else "pass", 1))
             for t in evidence.EXPECTED]
    assert evidence.summarise(lines, "r1")[0] == "COMPLETE"


def test_a_line_that_did_not_run_may_only_be_unverified():
    lines = full() + [line("W5 machinectl", ran=False, reversal=part("unverified", "no systemd"))]
    assert evidence.summarise(lines, "r1")[0] == "COMPLETE"
    lines = full() + [line("T1", ran=False, reversal=part("pass", "claimed"))]
    assert evidence.summarise(lines, "r1") == ("INCOMPLETE", ["T1: a line that did not run claims a result"])
