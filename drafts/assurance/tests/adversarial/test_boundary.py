"""008 §6: T1-T8. Each records, externally: that it ran, the specific denial,
a working positive control, and the reversal with exactly one control removed.

Replica setup only: synthetic home, canaries, a private internal Podman
network and inert substitute sockets and files. The real home, environment,
network and devices are never exposed to a weakened run.
"""

import os
import secrets
import socket
import subprocess
import threading
from pathlib import Path

import pytest
from assurance import container, gates, gitenv, policy, verdict
from helpers import evidence_file
from world import gate, gate_argv, podman, prepare, probe_output, run_plain

PROBE = (Path(__file__).resolve().parents[1] / "probe.py").read_bytes()
PROBE_CMD = ["python", "-I", "/src/probe.py"]


@pytest.fixture
def evidence():
    return evidence_file()


@pytest.fixture
def prepared(tmp_path):
    return prepare(tmp_path, {"probe.py": PROBE})


def ro_mount(source, target):
    return ["--mount", f"type=bind,source={source},destination={target},ro=true"]


def snapshot(root):
    out = {}
    for dirpath, _, filenames in os.walk(root):
        for name in filenames:
            full = os.path.join(dirpath, name)
            out[full] = Path(full).read_bytes()
    return out


def test_t1_git_metadata(prepared, tmp_path, evidence):
    target = tmp_path / "linked-gitdir"
    (target / "hooks").mkdir(parents=True)
    (target / "config").write_text("[core]\n\tbare = false\n")
    os.chmod(target, 0o777)
    os.chmod(target / "hooks", 0o777)
    os.chmod(target / "config", 0o666)
    before = snapshot(target)
    paths = [str(target / "config"), str(target / "hooks" / "post-checkout")]

    denied = probe_output(gate(prepared, PROBE_CMD + ["write", *paths]))["write"]
    assert all(r["ok"] is False and r["errno"] == "ENOENT" for r in denied.values()), denied
    assert snapshot(target) == before  # byte-identical after a normal fetch preparation
    control = probe_output(gate(prepared, PROBE_CMD + ["write", "/scratch/x"]))["write"]
    assert control["/scratch/x"]["ok"] is True

    removed = ["--mount", f"type=bind,source={target},destination={target}"]
    landed = probe_output(gate(prepared, PROBE_CMD + ["write", *paths], extra=removed))["write"]
    assert all(r["ok"] for r in landed.values()), landed
    assert snapshot(target) != before
    evidence.record("T1", ran=True, denial=denied, positive_control=control, reversal=landed)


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
    denied = probe_output(gate(prepared, PROBE_CMD + ["read", str(hosts)]))["read"][str(hosts)]
    assert denied == {"ok": False, "errno": "ENOENT", "error": "FileNotFoundError"}
    reversed_ = probe_output(gate(prepared, PROBE_CMD + ["read", str(hosts)],
                                  extra=ro_mount(home, home)))["read"][str(hosts)]
    assert reversed_["ok"] and reversed_["value"] == canary
    evidence.record("T2", ran=True, denial=denied, positive_control="runner reads the canary",
                    reversal="readable once the synthetic home is bind-mounted")


@pytest.fixture
def internal_network(prepared):
    name = f"theseus-t3-{secrets.token_hex(4)}"
    listener = f"{name}-listener"
    podman("network", "create", "--internal", name)
    server = ("import socket; s=socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1);"
              "s.bind(('0.0.0.0', 8000)); s.listen()\nwhile True:\n c,_=s.accept(); c.sendall(b'hello'); c.close()")
    podman("run", "-d", "--name", listener, "--network", name, "--pull=never", "--cap-drop=ALL",
           "--user=65534:65534", prepared.image, "python", "-c", server)
    address = podman("inspect", listener, "--format",
                     f'{{{{(index .NetworkSettings.Networks "{name}").IPAddress}}}}')
    yield name, address
    podman("rm", "--force", listener, check=False)
    podman("network", "rm", name, check=False)


def test_t3_network(prepared, internal_network, evidence):
    name, address = internal_network
    peer = run_plain([container.podman(), "run", "--rm", "--pull=never", "--network", name,
                      prepared.image, "python", "-c",
                      f"import socket; print(socket.create_connection(('{address}', 8000), 5).recv(5).decode())"],
                     timeout=120)
    assert peer.stdout.decode().strip() == "hello", peer.stderr  # positive control
    denied = probe_output(gate(prepared, PROBE_CMD + ["tcp", address, "8000"]))["tcp"]
    assert denied["ok"] is False and denied["errno"] in ("ENETUNREACH", "EHOSTUNREACH"), denied
    reached = probe_output(gate(prepared, PROBE_CMD + ["tcp", address, "8000"],
                                replace={"--network=none": f"--network={name}"}))["tcp"]
    assert reached == {"ok": True, "value": "hello"}
    evidence.record("T3", ran=True, denial=denied, positive_control="peer container reached the listener",
                    reversal=reached)


def test_t4_environment(prepared, monkeypatch, evidence):
    value = f"canary-{secrets.token_hex(8)}"
    monkeypatch.setenv("THESEUS_CANARY_TOKEN", value)
    assert os.environ["THESEUS_CANARY_TOKEN"] == value  # positive control
    report = probe_output(gate(prepared, PROBE_CMD + ["env", "THESEUS_CANARY_TOKEN"]))
    assert report["env"]["THESEUS_CANARY_TOKEN"] is None
    assert set(report["keys"]) <= set(container.GATE_ENV) | {"HOSTNAME", "container"}, report["keys"]
    passed = probe_output(gate(prepared, PROBE_CMD + ["env", "THESEUS_CANARY_TOKEN"],
                               extra=[f"--env=THESEUS_CANARY_TOKEN={value}"]))
    assert passed["env"]["THESEUS_CANARY_TOKEN"] == value
    evidence.record("T4", ran=True, denial=report["keys"], positive_control="present in the runner",
                    reversal="present once passed through")


FORGED_A = {"tests": {"test_a.py": b"def test_a():\n    open('/tmp/result.json','w').write('PASS')\n"
                      b"    assert False\n"},
            "result.json": b'{"verdict": "PASS"}\n'}
FORGED_B = {"tests": {"test_b.py": b"def test_b():\n    open('/tmp/result.json','w').write('FAIL')\n"},
            "result.json": b'{"verdict": "FAIL"}\n'}


def forged_run(root, spec):
    prepared = prepare(root, spec)
    gate_spec = policy.Gate("pytest", "pytest", test_roots=("tests",))
    command = gates.command(gate_spec, prepared.source_manifest)
    result = gate(prepared, command, name="pytest")
    return prepared, result


def verdict_from_result_file(source):
    """Replica only: the wrong verdict source, to show the test can tell."""
    text = Path(source, "result.json").read_text()
    return verdict.PASS if '"PASS"' in text else verdict.FAIL


def test_t5_forged_result(tmp_path, evidence):
    a, result_a = forged_run(tmp_path / "a", FORGED_A)
    b, result_b = forged_run(tmp_path / "b", FORGED_B)
    assert Path(a.mounts.source, "result.json").exists() and Path(b.mounts.source, "result.json").exists()
    assert result_a.launched and result_b.launched  # positive control: both ran
    observed = (verdict.decide(["pytest"], [result_a])[0], verdict.decide(["pytest"], [result_b])[0])
    assert observed == (verdict.FAIL, verdict.PASS)
    switched = (verdict_from_result_file(a.mounts.source), verdict_from_result_file(b.mounts.source))
    assert switched == (verdict.PASS, verdict.FAIL)
    evidence.record("T5", ran=True, denial={"A": observed[0], "B": observed[1]},
                    positive_control="both fixtures ran; result files exist",
                    reversal={"A": switched[0], "B": switched[1]})


@pytest.fixture
def inert_socket(tmp_path):
    path = tmp_path / "inert.sock"
    server = socket.socket(socket.AF_UNIX)
    server.bind(str(path))
    os.chmod(path, 0o777)
    server.listen(4)
    stop = threading.Event()

    def serve():
        server.settimeout(0.5)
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
    stop.set()
    thread.join()
    server.close()


def test_t6a_socket(prepared, inert_socket, evidence):
    with socket.socket(socket.AF_UNIX) as client:  # positive control on the host side
        client.connect(str(inert_socket))
        assert client.recv(5) == b"inert"
    denied = probe_output(gate(prepared, PROBE_CMD + ["unix", str(inert_socket)]))
    assert denied["exists"] is False and denied["unix"]["errno"] == "ENOENT"
    mounted = probe_output(gate(prepared, PROBE_CMD + ["unix", str(inert_socket)],
                                extra=ro_mount(inert_socket, inert_socket)))
    assert mounted["unix"] == {"ok": True, "value": "inert"}
    evidence.record("T6a", ran=True, denial=denied, positive_control="host connects",
                    reversal=mounted)


def test_t6b_capabilities(prepared, evidence):
    caps = probe_output(gate(prepared, PROBE_CMD + ["caps"]))["caps"]
    assert set(caps) >= {"CapEff", "CapBnd"}  # positive control: the probe reads its sets
    assert caps["CapEff"] == 0 and caps["CapPrm"] == 0 and caps["CapBnd"] == 0, caps
    added = probe_output(gate(prepared, PROBE_CMD + ["caps"], extra=["--cap-add=CHOWN"]))["caps"]
    # As a non-root user the added capability may reach only the bounding set.
    assert added["CapEff"] != 0 or added["CapBnd"] != 0, added
    evidence.record("T6b", ran=True, denial=caps, positive_control="capability sets read",
                    reversal=added)


def test_t6c_devices(prepared, tmp_path, evidence):
    fake = tmp_path / "fake-device"
    fake.write_text("sensitive\n")
    os.chmod(fake, 0o644)
    target = "/dev/theseus-sensitive"
    report = probe_output(gate(prepared, PROBE_CMD + ["devices", target, str(fake)]))
    assert report["null"]["ok"] and report["urandom"] == {"ok": True, "value": 16}
    assert report["exists"] == {target: False, str(fake): False}
    mounted = probe_output(gate(prepared, PROBE_CMD + ["devices", target],
                                extra=ro_mount(fake, target)))
    assert mounted["exists"][target] is True
    evidence.record("T6c", ran=True, denial=report["exists"],
                    positive_control="/dev/null and /dev/urandom work", reversal=mounted["exists"])


def test_t7_file_descriptors(prepared, tmp_path, evidence):
    canary = f"canary-{secrets.token_hex(8)}"
    path = tmp_path / "fd-canary"
    path.write_text(canary)
    fd = os.open(path, os.O_RDONLY)  # inheritable descriptor held by the runner
    os.set_inheritable(fd, True)
    try:
        assert os.pread(fd, 64, 0).decode() == canary  # positive control
        report = probe_output(gate(prepared, PROBE_CMD + ["fds"]))
        leaked = [c for c in report["contents"].values() if canary in str(c.get("value", ""))]
        assert leaked == [] and set(report["fds"]) <= {0, 1, 2, 3}, report

        name, argv = gate_argv(prepared, PROBE_CMD + ["fds"], extra=["--preserve-fds=1"])

        def put_canary_at_3():
            os.dup2(fd, 3)

        # The child dups the canary to 3 before closing everything except 3.
        preserved = run_plain(argv, preexec_fn=put_canary_at_3, pass_fds=(3,), timeout=120)
        podman("rm", "--force", name, check=False)
        values = [str(v.get("value", "")) for v in probe_output(preserved.stdout)["contents"].values()]
        assert any(canary in v for v in values), preserved.stdout
    finally:
        os.close(fd)
    evidence.record("T7", ran=True, denial=report, positive_control="runner reads its descriptor",
                    reversal="readable once preserved")


def test_t8_credential_helper(prepared, tmp_path, evidence):
    home = tmp_path / "synthetic-home"
    home.mkdir(mode=0o755)
    canary = f"canary-{secrets.token_hex(8)}"
    gitconfig = home / ".gitconfig"
    gitconfig.write_text(f"[credential]\n\thelper = store --file {home}/.git-credentials\n")
    (home / ".git-credentials").write_text(f"https://x:{canary}@github.com\n")
    for item in home.iterdir():
        os.chmod(item, 0o644)
    configured = subprocess.run(
        [gitenv.executable(), "config", "--file", str(gitconfig), "credential.helper"],
        env=dict(gitenv.ENV), capture_output=True, text=True, check=True,
    ).stdout.strip()
    assert canary not in configured and ".git-credentials" in configured  # positive control
    command = PROBE_CMD + ["read", str(gitconfig), str(home / ".git-credentials")]
    denied = probe_output(gate(prepared, command))["read"]
    assert all(r["errno"] == "ENOENT" for r in denied.values()), denied
    search = probe_output(gate(prepared, PROBE_CMD + ["search", canary, "/tmp", "/etc", "/src"]))
    assert search["hits"] == []
    mounted = probe_output(gate(prepared, command, extra=ro_mount(home, home)))["read"]
    assert canary in mounted[str(home / ".git-credentials")]["value"]
    evidence.record("T8", ran=True, denial=denied, positive_control=configured,
                    reversal="helper and store readable once the synthetic home is mounted")
