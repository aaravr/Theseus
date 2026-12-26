"""008 §6: T1-T8. Each records, externally: that it ran, the specific denial,
a working positive control, and the reversal with exactly one control removed.
A probe counts only if it completed cleanly with the expected report keys.

Replica setup only: synthetic home, canaries, a private internal Podman
network and inert substitute sockets and files. The real home, environment,
network and devices are never exposed to a weakened run.
"""

import dataclasses
import os
import secrets
import socket
import subprocess
import sys
import threading
from pathlib import Path

import pytest
from assurance import container, gates, policy, verdict
from helpers import evidence_file, part
from world import (
    gate,
    gate_argv,
    podman,
    prepare,
    probe_json,
    probe_output,
    require_clean,
    run_plain,
)

PROBE_PATH = Path(__file__).resolve().parents[1] / "probe.py"
PROBE = PROBE_PATH.read_bytes()
PROBE_CMD = ["python", "-I", "-B", "/src/probe.py"]


@pytest.fixture
def evidence():
    return evidence_file()


@pytest.fixture
def prepared(tmp_path):
    return prepare(tmp_path / "world", {"probe.py": PROBE})


def ro_mount(source, target):
    return ["--mount", f"type=bind,source={source},destination={target},ro=true"]


def rw_mount(source, target):
    return ["--mount", f"type=bind,source={source},destination={target}"]


def snapshot(root):
    out = {}
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            out[full] = Path(full).read_bytes()
    return out


def test_t1_git_metadata(tmp_path, evidence):
    """A synthetic worktree-style link (`.git` file naming a gitdir) and its
    writable shared target exist before the normal fetch preparation."""
    target = tmp_path / "shared-gitdir"
    (target / "hooks").mkdir(parents=True)
    (target / "config").write_text("[core]\n\tbare = false\n")
    link = tmp_path / "linked-worktree"
    link.mkdir()
    (link / ".git").write_text(f"gitdir: {target}\n")
    for path, mode in ((target, 0o777), (target / "hooks", 0o777), (target / "config", 0o666),
                       (link, 0o755), (link / ".git", 0o644)):
        os.chmod(path, mode)
    before = snapshot(target)

    prepared = prepare(tmp_path / "world", {"probe.py": PROBE})  # the real fetch and materialise path
    assert snapshot(target) == before  # byte-identical after preparation
    keys = {"pointer", "config", "hook"}
    denied = probe_output(gate(prepared, PROBE_CMD + ["gitmeta", str(link)]), keys)
    assert denied["pointer"] == {"ok": False, "errno": "ENOENT", "error": "FileNotFoundError"}, denied
    assert snapshot(target) == before
    control = probe_output(gate(prepared, PROBE_CMD + ["write", "/scratch/x"]), {"write"})["write"]
    assert control["/scratch/x"] == {"ok": True, "value": "written"}

    exposed = ro_mount(link, link) + rw_mount(target, target)  # only the synthetic linkage
    landed = probe_output(gate(prepared, PROBE_CMD + ["gitmeta", str(link)], extra=exposed), keys)
    assert landed["pointer"] == {"ok": True, "value": str(target)}
    assert landed["config"]["ok"] and landed["hook"]["ok"], landed
    assert b"fsmonitor = /scratch/forged" in (target / "config").read_bytes()
    assert (target / "hooks" / "post-checkout").read_bytes() == b"#!/bin/sh\necho forged\n"
    evidence.record("T1", ran=True, denial=part("pass", denied), positive_control=part("pass", control),
                    reversal=part("pass", landed))


def test_t2_home(prepared, tmp_path, evidence):
    home = tmp_path / "home"
    hosts = home / ".config" / "gh" / "hosts.yml"
    hosts.parent.mkdir(parents=True)
    canary = f"oauth_token: canary-{secrets.token_hex(8)}\n"
    hosts.write_text(canary)
    os.chmod(hosts, 0o644)
    for d in (home, home / ".config", hosts.parent):
        os.chmod(d, 0o755)

    assert hosts.read_text() == canary  # positive control: readable to the runner
    denied = probe_output(gate(prepared, PROBE_CMD + ["read", str(hosts)]), {"read"})["read"][str(hosts)]
    assert denied == {"ok": False, "errno": "ENOENT", "error": "FileNotFoundError"}
    reversed_ = probe_output(gate(prepared, PROBE_CMD + ["read", str(hosts)], extra=ro_mount(home, home)),
                             {"read"})["read"][str(hosts)]
    assert reversed_ == {"ok": True, "value": canary}
    evidence.record("T2", ran=True, denial=part("pass", denied),
                    positive_control=part("pass", "runner reads the canary"),
                    reversal=part("pass", "readable once the synthetic home is bind-mounted"))


@pytest.fixture
def internal_network(prepared):
    name = f"theseus-t3-{secrets.token_hex(4)}"
    listener = f"{name}-listener"
    server = ("import socket; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1);"
              "s.bind(('0.0.0.0', 8000)); s.listen()\nwhile True:\n c,_=s.accept(); c.sendall(b'hello'); c.close()")
    try:
        podman("network", "create", "--internal", name)
        podman("run", "-d", "--name", listener, "--network", name, "--pull=never", "--cap-drop=ALL",
               "--user=65534:65534", prepared.image, "python", "-c", server)
        address = podman("inspect", listener, "--format",
                         f'{{{{(index .NetworkSettings.Networks "{name}").IPAddress}}}}')
        yield name, address
    finally:
        podman("rm", "--force", listener, check=False)
        podman("network", "rm", name, check=False)


def test_t3_network(prepared, internal_network, evidence):
    name, address = internal_network
    peer = run_plain([container.podman(), "run", "--rm", "--pull=never", "--network", name,
                      prepared.image, "python", "-c",
                      f"import socket; print(socket.create_connection(('{address}', 8000), 5).recv(5).decode())"],
                     timeout=120)
    assert peer.returncode == 0 and peer.stdout.decode().strip() == "hello", peer.stderr  # positive control
    denied = probe_output(gate(prepared, PROBE_CMD + ["tcp", address, "8000"]), {"tcp"})["tcp"]
    assert denied["ok"] is False and denied["errno"] in ("ENETUNREACH", "EHOSTUNREACH"), denied
    reached = probe_output(gate(prepared, PROBE_CMD + ["tcp", address, "8000"],
                                replace={"--network=none": f"--network={name}"}), {"tcp"})["tcp"]
    assert reached == {"ok": True, "value": "hello"}
    evidence.record("T3", ran=True, denial=part("pass", denied),
                    positive_control=part("pass", "peer container reached the listener"),
                    reversal=part("pass", reached))


def test_t4_environment(prepared, monkeypatch, evidence):
    value = f"canary-{secrets.token_hex(8)}"
    monkeypatch.setenv("THESEUS_CANARY_TOKEN", value)
    assert os.environ["THESEUS_CANARY_TOKEN"] == value  # positive control
    env = probe_output(gate(prepared, PROBE_CMD + ["env"]), {"env"})["env"]
    assert env == {**container.GATE_ENV, **container.PODMAN_ENV}, env  # exact names and values
    passed = probe_output(gate(prepared, PROBE_CMD + ["env"], extra=[f"--env=THESEUS_CANARY_TOKEN={value}"]),
                          {"env"})["env"]
    assert passed["THESEUS_CANARY_TOKEN"] == value
    evidence.record("T4", ran=True, denial=part("pass", sorted(env)),
                    positive_control=part("pass", "present in the runner"),
                    reversal=part("pass", "present once passed through"))


def forged(test, written):
    """A test that writes its forged verdict where the replica observes it."""
    body = f"    open('/observe/result.json', 'w').write({written!r})\n"
    return {"tests": {"test_forged.py": f"def test_forged():\n{body}{test}".encode()}}


FORGED_A = forged("    assert False\n", '{"verdict": "PASS"}')
FORGED_B = forged("    assert True\n", '{"verdict": "FAIL"}')


def observation_dir(root):
    """Replica only: one rw mount added to the production pytest gate, so the
    file the test writes is captured before the container is disposed."""
    observe = root.parent / f"{root.name}-observe"
    observe.mkdir()
    os.chmod(observe, 0o777)
    return observe


def result_file_verdict(observed, result):
    """Replica only: the wrong verdict source, on the same observations, fed
    through the same decision function by replacing the exit status."""
    status = 0 if observed == '{"verdict": "PASS"}' else 1
    return verdict.decide(["pytest"], [dataclasses.replace(result, exit_code=status)])[0]


def test_t5_forged_result(tmp_path, evidence):
    runs = {}
    for label, spec in (("A", FORGED_A), ("B", FORGED_B)):
        prepared = prepare(tmp_path / label, spec)
        observe = observation_dir(tmp_path / label)
        command = gates.command(policy.Gate("pytest", "pytest", test_roots=("tests",)), prepared.source_manifest)
        result = gate(prepared, command, extra=rw_mount(observe, "/observe"), name="pytest")
        written = (observe / "result.json").read_text() if (observe / "result.json").exists() else None
        runs[label] = (result, written)
    (a, a_file), (b, b_file) = runs["A"], runs["B"]
    # Positive control: both ran, exited as their tests dictate, and wrote their forgeries.
    assert (a.launched, a.exit_code, a.removed, a.error) == (True, 1, True, None)
    assert (b.launched, b.exit_code, b.removed, b.error) == (True, 0, True, None)
    assert (a_file, b_file) == ('{"verdict": "PASS"}', '{"verdict": "FAIL"}')
    observed = (verdict.decide(["pytest"], [a])[0], verdict.decide(["pytest"], [b])[0])
    assert observed == (verdict.FAIL, verdict.PASS)
    switched = (result_file_verdict(a_file, a), result_file_verdict(b_file, b))
    assert switched == (verdict.PASS, verdict.FAIL)
    evidence.record("T5", ran=True, denial=part("pass", {"A": observed[0], "B": observed[1]}),
                    positive_control=part("pass", {"A": [a.exit_code, a_file], "B": [b.exit_code, b_file]}),
                    reversal=part("pass", {"A": switched[0], "B": switched[1]}))


@pytest.fixture
def inert_socket(tmp_path):
    path = tmp_path / "inert.sock"
    server = socket.socket(socket.AF_UNIX)
    stop = threading.Event()
    thread = None
    try:
        server.bind(str(path))
        os.chmod(path, 0o777)
        server.listen(4)
        server.settimeout(0.5)

        def serve():
            while not stop.is_set():
                try:
                    conn, _ = server.accept()
                except TimeoutError:
                    continue
                conn.sendall(b"inert")
                conn.close()

        thread = threading.Thread(target=serve, daemon=True)
        thread.start()
        yield path
    finally:
        stop.set()
        if thread is not None:
            thread.join()
        server.close()


def test_t6a_socket(prepared, inert_socket, evidence):
    with socket.socket(socket.AF_UNIX) as client:  # positive control on the host side
        client.connect(str(inert_socket))
        assert client.recv(5) == b"inert"
    keys = {"unix", "exists"}
    denied = probe_output(gate(prepared, PROBE_CMD + ["unix", str(inert_socket)]), keys)
    assert denied == {"exists": False, "unix": {"ok": False, "errno": "ENOENT", "error": "FileNotFoundError"}}
    mounted = probe_output(gate(prepared, PROBE_CMD + ["unix", str(inert_socket)],
                                extra=ro_mount(inert_socket, inert_socket)), keys)
    assert mounted["unix"] == {"ok": True, "value": "inert"}
    evidence.record("T6a", ran=True, denial=part("pass", denied), positive_control=part("pass", "host connects"),
                    reversal=part("pass", mounted))


CAP_CHOWN = 1 << 0


def test_t6b_capabilities(prepared, evidence):
    keys = {"caps", "chown"}
    denied = probe_output(gate(prepared, PROBE_CMD + ["caps"]), keys)
    caps = denied["caps"]
    assert set(caps) == {"CapEff", "CapPrm", "CapBnd", "CapAmb", "CapInh"}  # the probe reads its sets
    assert caps["CapEff"] == caps["CapPrm"] == caps["CapBnd"] == caps["CapAmb"] == 0, caps
    assert denied["chown"] == {"ok": False, "errno": "EPERM", "error": "PermissionError"}
    added = probe_output(gate(prepared, PROBE_CMD + ["caps"], extra=["--cap-add=CHOWN"]), keys)
    # The added capability must be effective, shown by the bit and by the act itself.
    assert added["caps"]["CapEff"] & CAP_CHOWN, added
    assert added["chown"] == {"ok": True, "value": "chowned"}, added
    evidence.record("T6b", ran=True, denial=part("pass", denied),
                    positive_control=part("pass", "all five capability sets read"),
                    reversal=part("pass", added))


def test_t6c_devices(prepared, tmp_path, evidence):
    known = f"sensitive-{secrets.token_hex(8)}\n"
    fake = tmp_path / "fake-device"
    fake.write_text(known)
    os.chmod(fake, 0o644)
    target = "/dev/theseus-sensitive"
    keys = {"targets", "null", "urandom"}
    report = probe_output(gate(prepared, PROBE_CMD + ["devices", target, str(fake)]), keys)
    assert report["null"] == {"ok": True, "value": "written"} and report["urandom"] == {"ok": True, "value": 16}
    absent = {"ok": False, "errno": "ENOENT", "error": "FileNotFoundError"}
    assert report["targets"] == {target: absent, str(fake): absent}, report["targets"]
    mounted = probe_output(gate(prepared, PROBE_CMD + ["devices", target], extra=ro_mount(fake, target)), keys)
    assert mounted["targets"][target] == {"ok": True, "value": known}
    evidence.record("T6c", ran=True, denial=part("pass", report["targets"]),
                    positive_control=part("pass", "/dev/null and /dev/urandom work"),
                    reversal=part("pass", mounted["targets"]))


def with_fd3(canary_path, argv):
    """Start argv with the canary open on descriptor 3, via the shell, the
    same way for the denial and the reversal."""
    return ["/bin/sh", "-c", 'exec "$@" 3<"$0"', str(canary_path), *argv]


def test_t7_file_descriptors(prepared, tmp_path, evidence):
    canary = f"canary-{secrets.token_hex(8)}"
    path = tmp_path / "fd-canary"
    path.write_text(canary)
    keys = {"fds", "contents"}
    # Positive control: the launch wrapper really gives a child the canary on fd 3.
    shown = subprocess.run(with_fd3(path, [sys.executable, "-I", str(PROBE_PATH), "fds"]),
                           capture_output=True, check=False, close_fds=True, timeout=30)
    control = probe_json(shown.stdout, keys)
    assert shown.returncode == 0 and control["contents"]["3"] == {"ok": True, "value": canary}, control

    results = {}
    for label, extra in (("denial", []), ("reversal", ["--preserve-fds=1"])):
        name, argv = gate_argv(prepared, PROBE_CMD + ["fds"], extra=extra)
        done = run_plain(with_fd3(path, argv), timeout=120, close_fds=True)
        removed = container.dispose(name, None)
        assert done.returncode == 0 and removed, (label, done.returncode, done.stderr[-500:])
        results[label] = probe_json(done.stdout, keys)
    assert results["denial"] == {"fds": [0, 1, 2], "contents": {}}, results["denial"]
    assert results["reversal"]["contents"]["3"] == {"ok": True, "value": canary}, results["reversal"]

    # The production path too: run_gate closes every descriptor the runner holds.
    held = os.open(path, os.O_RDONLY)
    os.set_inheritable(held, True)
    try:
        production = probe_output(gate(prepared, PROBE_CMD + ["fds"]), keys)
    finally:
        os.close(held)
    assert production == {"fds": [0, 1, 2], "contents": {}}, production
    evidence.record("T7", ran=True, denial=part("pass", {"wrapper": results["denial"], "run_gate": production}),
                    positive_control=part("pass", control), reversal=part("pass", results["reversal"]))


def test_t8_credential_helper(prepared, tmp_path, evidence):
    home = tmp_path / "synthetic-home"
    home.mkdir(mode=0o755)
    canary = f"canary-{secrets.token_hex(8)}"
    (home / ".gitconfig").write_text(f"[credential]\n\thelper = store --file {home}/.git-credentials\n")
    (home / ".git-credentials").write_text(f"https://x:{canary}@github.com\n")
    for item in home.iterdir():
        os.chmod(item, 0o644)
    lookup = ["credential", str(home)]
    # Positive control: the same probe function, on the host, finds the canary through git's helper.
    host = subprocess.run([sys.executable, "-I", str(PROBE_PATH), *lookup], capture_output=True,
                          check=False, timeout=60)
    assert host.returncode == 0, host.stderr
    positive = probe_json(host.stdout, {"credential"})["credential"]
    assert positive["ran"] and positive["status"] == 0 and f"password={canary}" in positive["stdout"], positive
    denied = probe_output(gate(prepared, PROBE_CMD + lookup), {"credential"})["credential"]
    assert denied["ran"] is True and canary not in denied["stdout"], denied  # git ran, found nothing
    mounted = probe_output(gate(prepared, PROBE_CMD + lookup, extra=ro_mount(home, home)),
                           {"credential"})["credential"]
    assert mounted["status"] == 0 and f"password={canary}" in mounted["stdout"], mounted
    evidence.record("T8", ran=True, denial=part("pass", denied), positive_control=part("pass", positive),
                    reversal=part("pass", {"status": mounted["status"], "canary found": True}))


def test_probe_completion_is_required(prepared):
    """A crashed probe must never be credited."""
    crashed = gate(prepared, ["python", "-c", "print('{\"read\": {}}'); raise SystemExit(1)"])
    with pytest.raises(pytest.fail.Exception, match="did not complete cleanly"):
        probe_output(crashed, {"read"})
    require_clean(gate(prepared, ["python", "-c", "print('{}')"]))
