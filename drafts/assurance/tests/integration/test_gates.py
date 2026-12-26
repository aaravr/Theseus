"""008 §3 and §5 against real rootless Podman and the approved image."""

import dataclasses
import secrets
from pathlib import Path

import pytest
from assurance import materialise, policy
from helpers import evidence_file, git
from world import gate, gone, host_processes_with, prepare, probe_output

PROBE = (Path(__file__).resolve().parents[1] / "probe.py").read_bytes()
CANDIDATE = {"probe.py": PROBE, "data.txt": b"original\n", "pkg": {"mod.py": b"X = 1\n"}}


@pytest.fixture
def prepared(tmp_path):
    return prepare(tmp_path, CANDIDATE)


def short(prepared, seconds=3):
    return dataclasses.replace(prepared.limits, deadline_seconds=seconds)


def test_timely_gate_succeeds_and_is_removed(prepared):
    result = gate(prepared, ["python", "-c", "print('ok')"], limits=short(prepared, 60))
    assert (result.launched, result.exit_code, result.timed_out, result.removed) == (True, 0, False, True)
    assert result.output.strip() == b"ok"
    assert gone(result.container)


def test_failing_gate_is_removed(prepared):
    result = gate(prepared, ["python", "-c", "raise SystemExit(3)"])
    assert (result.exit_code, result.removed) == (3, True)
    assert gone(result.container)


def test_hanging_gate_with_descendant_is_killed_and_removed(prepared):
    marker = f"theseus-hang-{secrets.token_hex(4)}"
    code = "import os,time; os.fork(); time.sleep(10000)"
    result = gate(prepared, ["python", "-c", code, marker], limits=short(prepared, 3))
    assert result.timed_out and result.removed
    assert gone(result.container)
    assert host_processes_with(marker) == []
    assert result.seconds < 3 + 60


def test_timely_control_is_unaffected_by_the_deadline(prepared):
    result = gate(prepared, ["python", "-c", "import time; time.sleep(1); print('done')"],
                  limits=short(prepared, 10))
    assert (result.exit_code, result.timed_out) == (0, False)


def test_output_overflow_fails_and_is_removed(prepared):
    limits = dataclasses.replace(prepared.limits, output_bytes=4096, deadline_seconds=60)
    result = gate(prepared, ["python", "-c", "import sys; sys.stdout.write('x' * 100000)"],
                  limits=limits)
    assert result.overflow and result.removed and len(result.output) == 4096


def test_mutating_and_late_writing_gate_leaves_the_candidate_unchanged(prepared):
    marker = f"theseus-late-{secrets.token_hex(4)}"
    result = gate(prepared, ["python", "-I", "/src/probe.py", "mutate", marker, "/src/data.txt",
                             "/src/pkg/mod.py", "/src/new.txt", "/manifest/source.json"])
    report = probe_output(result)
    assert report["scratch"]["ok"] is True  # positive control
    for key, outcome in report.items():
        if key == "scratch":
            continue
        allowed = {"EROFS", "EACCES", "EPERM"} | ({"ENOENT"} if key == "chmod /src/new.txt" else set())
        assert outcome["ok"] is False and outcome["errno"] in allowed, (key, outcome)
    assert result.removed and host_processes_with(marker) == []
    materialise.verify(prepared.mounts.source, prepared.source_manifest)  # independent check
    assert Path(prepared.mounts.source, "data.txt").read_bytes() == b"original\n"


def test_policy_edit_and_restore_is_denied_and_recorded(prepared):
    result = gate(prepared, ["python", "-I", "/src/probe.py", "edit-policy", "/policy/gates.json"])
    report = probe_output(result)
    assert report["original"] is True  # positive control: readable
    assert report["edit"]["ok"] is False and report["restore"]["ok"] is False
    evidence_file().record(
        "policy edit from a gate", ran=True,
        denial={"edit": report["edit"], "restore": report["restore"]},
        positive_control="policy file readable from the gate",
        reversal="not applicable: the snapshot has no write path into any gate",
    )
    policy.verify_snapshot(prepared.mounts.policy, prepared.policy_manifest)


def test_canary_outside_policy_public_is_unreadable(tmp_path):
    canary = f"CANARY-{secrets.token_hex(8)}"
    prepared = prepare(tmp_path, CANDIDATE, private={"canary.txt": canary.encode()})
    assurance = tmp_path / "assurance.git"
    assert canary in git(assurance, "show", "refs/heads/main:policy/private/canary.txt")  # positive control
    result = gate(prepared, ["python", "-I", "/src/probe.py", "search", canary,
                             "/policy", "/src", "/manifest", "/tmp", "/scratch", "/etc", "/home"])
    assert probe_output(result)["hits"] == []
    reach = gate(prepared, ["python", "-I", "/src/probe.py", "read", str(assurance / "HEAD")])
    assert probe_output(reach)["read"][str(assurance / "HEAD")]["errno"] == "ENOENT"
