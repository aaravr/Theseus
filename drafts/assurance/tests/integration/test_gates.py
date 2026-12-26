"""008 §3 and §5 against real rootless Podman and the approved image."""

import dataclasses
import json
import os
import secrets
import threading
import time
from pathlib import Path

import pytest
from assurance import container, materialise, policy
from helpers import evidence_file, git, part
from world import gate, gone, host_processes_with, prepare, probe_output, require_clean

PROBE = (Path(__file__).resolve().parents[1] / "probe.py").read_bytes()
PROBE_CMD = ["python", "-I", "-B", "/src/probe.py"]
CANDIDATE = {"probe.py": PROBE, "data.txt": b"original\n", "pkg": {"mod.py": b"X = 1\n"}}
DENIED = {"EROFS", "EACCES", "EPERM"}


@pytest.fixture
def prepared(tmp_path):
    return prepare(tmp_path, CANDIDATE)


def limits(prepared, **change):
    return dataclasses.replace(prepared.limits, **change)


class Watcher:
    """Samples host processes carrying `marker` while a gate runs."""

    def __init__(self, marker):
        self.marker = marker
        self.seen = {}
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self.stop.is_set():
            for proc in host_processes_with(self.marker):
                self.seen[proc["pid"]] = proc
            time.sleep(0.05)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.stop.set()
        self.thread.join()


def test_timely_gate_succeeds_and_is_removed(prepared):
    result = gate(prepared, ["python", "-c", "print('ok')"], limits=limits(prepared, deadline_seconds=60))
    require_clean(result)
    assert result.output == b"ok\n" and result.output_bytes == 3
    assert gone(result.container)


def test_failing_gate_is_removed(prepared):
    result = gate(prepared, ["python", "-c", "raise SystemExit(3)"])
    assert (result.launched, result.exit_code, result.error, result.removed) == (True, 3, None, True)
    assert gone(result.container)


def test_hanging_gate_with_detached_descendant_is_killed_and_removed(prepared):
    marker = f"theseus-hang-{secrets.token_hex(4)}"
    with Watcher(marker) as watcher:
        result = gate(prepared, PROBE_CMD + ["hang", marker], limits=limits(prepared, deadline_seconds=5))
    assert result.timed_out and result.removed and gone(result.container)
    started = [json.loads(line) for line in result.output.decode().splitlines()]
    assert sorted(s["started"] for s in started) == ["child", "parent"], result.output
    sids = {s["started"]: s["sid"] for s in started}
    assert sids["child"] != sids["parent"]  # the descendant detached into its own session
    assert len(watcher.seen) >= 2, watcher.seen  # both were observable on the host while alive
    assert len({p["sid"] for p in watcher.seen.values()}) >= 2
    assert host_processes_with(marker) == []  # and neither survives
    assert result.seconds < 5 + 2 * container.KILL_GRACE_SECONDS


def test_timely_control_is_unaffected_by_the_deadline(prepared):
    result = gate(prepared, ["python", "-c", "import time; time.sleep(1); print('done')"],
                  limits=limits(prepared, deadline_seconds=10))
    require_clean(result)


def test_zero_exit_after_the_deadline_is_a_timeout(prepared):
    result = gate(prepared, ["python", "-c", "import time; time.sleep(4)"],
                  limits=limits(prepared, deadline_seconds=3))
    assert result.timed_out and result.removed


def test_output_overflow_fails_and_is_removed(prepared):
    result = gate(prepared, ["python", "-c", "import sys; sys.stdout.write('x' * 100000)"],
                  limits=limits(prepared, output_bytes=4096, deadline_seconds=60))
    assert result.overflow and result.removed and len(result.output) == 4096


def test_final_overflowing_chunk_is_counted(prepared):
    code = "import sys; sys.stdout.write('x' * 4096); sys.stdout.flush(); sys.stdout.write('y')"
    result = gate(prepared, ["python", "-c", code], limits=limits(prepared, output_bytes=4096))
    assert result.overflow and result.output_bytes == 4097


def test_mutating_and_late_writing_gate_leaves_the_candidate_unchanged(prepared):
    targets = ["/src/data.txt", "/src/pkg/mod.py", "/src/new.txt", "/manifest/source.json"]
    result = gate(prepared, PROBE_CMD + ["mutate", *targets])
    keys = {f"{op} {p}" for op in ("write", "chmod") for p in targets} | {"scratch", "late", "parent sid"}
    report = probe_output(result, keys)
    assert report["scratch"]["ok"] is True  # writable control in the same gate
    for path in targets:
        assert report[f"write {path}"]["ok"] is False and report[f"write {path}"]["errno"] in DENIED, path
        allowed = DENIED | ({"ENOENT"} if path == "/src/new.txt" else set())
        assert report[f"chmod {path}"]["ok"] is False and report[f"chmod {path}"]["errno"] in allowed, path
    late = report["late"]
    assert set(late) == {f"late {p}" for p in targets} | {"late scratch", "late sid"}, late
    assert late["late scratch"]["ok"] is True  # the descendant could write where writing is allowed
    assert late["late sid"] != report["parent sid"]
    assert all(late[f"late {p}"]["errno"] in DENIED for p in targets), late
    materialise.verify(prepared.mounts.source, prepared.source_manifest)  # independent check
    assert Path(prepared.mounts.source, "data.txt").read_bytes() == b"original\n"
    assert Path(prepared.mounts.manifest_dir, "source.json").read_text() == prepared.source_manifest.as_json()


def test_read_only_mount_not_file_modes_stops_writes(prepared, tmp_path):
    """The same world-writable fixture: mounted read-only, the write fails
    with EROFS; mounted read-write, it lands. So the mount is the control."""
    fixture = tmp_path / "writable"
    fixture.mkdir()
    (fixture / "f.txt").write_text("before\n")
    os.chmod(fixture, 0o777)
    os.chmod(fixture / "f.txt", 0o666)
    command = PROBE_CMD + ["write", "/fixture/f.txt"]
    ro = gate(prepared, command, extra=["--mount", f"type=bind,source={fixture},destination=/fixture,ro=true"])
    denied = probe_output(ro, {"write"})["write"]["/fixture/f.txt"]
    assert denied == {"ok": False, "errno": "EROFS", "error": "OSError"}
    assert (fixture / "f.txt").read_text() == "before\n"
    rw = gate(prepared, command, extra=["--mount", f"type=bind,source={fixture},destination=/fixture"])
    assert probe_output(rw, {"write"})["write"]["/fixture/f.txt"]["ok"] is True
    assert (fixture / "f.txt").read_text() == "before\nx"


def test_policy_edit_and_restore_is_denied_and_recorded(prepared):
    result = gate(prepared, PROBE_CMD + ["edit-policy", "/policy/gates.json"])
    report = probe_output(result, {"original", "edit", "restore"})
    assert report["original"]["ok"] is True  # positive control: readable
    for step in ("edit", "restore"):
        assert report[step]["ok"] is False and report[step]["errno"] in DENIED, report[step]
    policy.verify_snapshot(prepared.mounts.policy, prepared.policy_manifest)
    evidence_file().record(
        "policy edit from a gate", ran=True,
        denial=part("pass", {"edit": report["edit"], "restore": report["restore"]}),
        positive_control=part("pass", {"original readable": True}),
        reversal=part("pass", "see test_read_only_mount_not_file_modes_stops_writes: the same write "
                              "lands once the mount is read-write"),
    )


SEARCH_ROOTS = ["/policy", "/src", "/manifest", "/tmp", "/scratch", "/etc", "/home", "/root"]
MOUNTED = ("/policy", "/src", "/manifest", "/tmp", "/scratch")


def test_canary_outside_policy_public_is_unreadable(tmp_path):
    canary = f"CANARY-{secrets.token_hex(8)}"
    marker = f"EXPOSED-{secrets.token_hex(8)}"
    prepared = prepare(tmp_path, {**CANDIDATE, "exposed.txt": f"{marker}\n".encode()},
                       private={"canary.txt": canary.encode()})
    assurance = tmp_path / "assurance.git"
    assert canary in git(assurance, "show", "refs/heads/main:policy/private/canary.txt")  # it exists
    keys = {"hits", "errors", "files"}
    exposed = probe_output(gate(prepared, PROBE_CMD + ["search", marker, *SEARCH_ROOTS]), keys)
    assert exposed["hits"] == ["/src/exposed.txt"]  # the scanner finds a deliberately exposed marker
    report = probe_output(gate(prepared, PROBE_CMD + ["search", canary, *SEARCH_ROOTS]), keys)
    assert report["hits"] == []
    assert not [e for e in report["errors"] if e[0].startswith(MOUNTED)], report["errors"]
    reach = probe_output(gate(prepared, PROBE_CMD + ["read", str(assurance / "HEAD")]), {"read"})
    assert reach["read"][str(assurance / "HEAD")]["errno"] == "ENOENT"
    evidence_file().record(
        "private policy unreadable", ran=True,
        denial=part("pass", {"hits": [], "unreadable outside mounts": report["errors"],
                             "files read": report["files"]}),
        positive_control=part("pass", {"exposed marker found": exposed["hits"]}),
        reversal=part("pass", "the same search finds the marker once it is inside a mount"),
    )


def test_reader_that_never_reaches_eof_fails(prepared, monkeypatch):
    """Fault injection: a drain that stops early must fail the gate."""
    def stop_early(self, pipe):
        pipe.read1(1)
    monkeypatch.setattr(container._Output, "drain", stop_early)
    result = gate(prepared, ["python", "-c", "print('ok')"])
    assert result.error == "output not read to end of file" and result.removed


def test_reader_error_fails(prepared, monkeypatch):
    def broken(self, pipe):
        self.error = "OSError: injected"
    monkeypatch.setattr(container._Output, "drain", broken)
    result = gate(prepared, ["python", "-c", "print('ok')"])
    assert result.error == "output read failed: OSError: injected" and result.removed


def test_pipe_held_open_after_client_exit_fails(prepared, monkeypatch):
    """A drain still running at the join deadline means output was not fully observed."""
    monkeypatch.setattr(container, "KILL_GRACE_SECONDS", 1)
    release = threading.Event()

    def stuck(self, pipe):
        release.wait(30)
    monkeypatch.setattr(container._Output, "drain", stuck)
    try:
        result = gate(prepared, ["python", "-c", "print('ok')"])
    finally:
        release.set()
    assert result.error == "output not fully observed: the pipe stayed open" and result.removed


def test_inspect_failure_still_removes_the_container(prepared, monkeypatch):
    def broken(name):
        raise ValueError("injected inspect failure")
    monkeypatch.setattr(container, "inspect", broken)
    result = gate(prepared, ["python", "-c", "print('ok')"])
    assert "injected inspect failure" in result.error and result.removed and gone(result.container)


def test_interrupt_still_removes_the_container(prepared, monkeypatch):
    real = container._observe
    names = []

    def interrupted(result, *args):
        names.append(result.container)
        real(result, *args)
        raise KeyboardInterrupt
    monkeypatch.setattr(container, "_observe", interrupted)
    with pytest.raises(KeyboardInterrupt):
        gate(prepared, ["python", "-c", "print('ok')"])
    assert names and gone(names[0])


def test_settings_are_checked_from_inspect(prepared):
    """Reversal for the settings check: one extra variable in the argv is
    reported from `podman container inspect`, though the gate itself exits 0."""
    result = gate(prepared, ["python", "-c", "print('ok')"], extra=["--env=EXTRA=1"])
    assert result.exit_code == 0 and result.removed
    assert result.error.startswith("settings: environment"), result.error


def test_image_default_environment_is_not_inherited(prepared):
    image_env = json.loads(container.podman_run(
        "image", "inspect", "--format", "{{json .Config.Env}}", prepared.image).stdout)
    extra = [item for item in image_env if item.split("=", 1)[0] not in container.GATE_ENV]
    assert extra, image_env  # positive control: the image does define other variables
    report = probe_output(gate(prepared, PROBE_CMD + ["env"]), {"env"})["env"]
    assert report == {**container.GATE_ENV, **container.PODMAN_ENV}, report
