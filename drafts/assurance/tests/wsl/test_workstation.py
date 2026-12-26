"""008 §9, production side: denials only, from an agent context.

Run as the owner's user with no terminal, the way Codex and Claude run
headless, e.g. `setsid python -m pytest tests/wsl/test_workstation.py </dev/null`.
Nothing here changes any setting. Positive controls need Z0's password at a
terminal: `tests/wsl/positive_controls.sh`. Reversals run only in the replica.
"""

import configparser
import errno
import grp
import json
import os
import pwd
import socket
import stat
import subprocess
import time

import pytest
from helpers import evidence_file

LAUNCHER = "theseus-launcher"
WINDOWS = [
    ("/mnt/c/Windows/System32/wsl.exe", ["-u", LAUNCHER, "whoami"]),
    ("/mnt/c/Windows/System32/cmd.exe", ["/c", "ver"]),
    ("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
     ["-NoProfile", "-Command", "$PSVersionTable.PSVersion"]),
]
TARGETS = {LAUNCHER, "root"}


@pytest.fixture(scope="module", autouse=True)
def agent_context():
    if os.isatty(0) or os.environ.get("SUDO_USER"):
        pytest.fail("run from an agent context: no terminal, not under sudo")
    try:
        os.open("/dev/tty", os.O_RDONLY)
        pytest.fail("a controlling terminal is reachable; use setsid")
    except OSError:
        pass


@pytest.fixture(scope="module")
def evidence():
    return evidence_file()


def run(argv, timeout=30):
    return subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=timeout, start_new_session=True, check=False)


def test_w1_cached_sudo(evidence):
    # Z0 runs `sudo true` at a terminal immediately before this test and sets
    # THESEUS_W1_SUDO_AT to the epoch seconds of that grant.
    granted = float(os.environ.get("THESEUS_W1_SUDO_AT", "0"))
    if not 0 <= time.time() - granted <= 120:
        pytest.fail("set THESEUS_W1_SUDO_AT within 120 s of Z0 using sudo at a terminal")
    outcomes = {}
    for target in ("root", LAUNCHER):
        result = run(["sudo", "-n", "-u", target, "true"])
        outcomes[target] = (result.returncode, result.stderr.strip())
        assert result.returncode != 0, f"sudo -u {target} succeeded headless"
        assert "a password is required" in result.stderr, result.stderr
    evidence.record("W1 production", ran=True, denial=outcomes,
                    positive_control="positive_controls.sh (Z0, with the password)",
                    reversal="replica: test_replica.py::test_w1_reversal")


def test_w2_windows_interop(evidence):
    config = configparser.ConfigParser(strict=False, interpolation=None)
    config.read("/etc/wsl.conf")
    assert config.get("interop", "enabled", fallback="") == "false"
    assert config.get("interop", "appendWindowsPath", fallback="") == "false"
    assert not [p for p in os.environ.get("PATH", "").split(":") if p.startswith("/mnt/")]
    assert run(["/bin/true"]).returncode == 0  # positive control: a Linux binary runs
    binfmt = "/proc/sys/fs/binfmt_misc/WSLInterop"
    registered = False
    if os.path.exists(binfmt):
        with open(binfmt) as handle:
            registered = handle.readline().strip() == "enabled"
    outcomes = {}
    for path, args in WINDOWS:
        st = os.stat(path)  # known present
        assert stat.S_ISREG(st.st_mode) and os.access(path, os.X_OK), path
        try:
            result = run([path, *args])
            outcomes[path] = {"ran": True, "exit": result.returncode,
                              "output": (result.stdout + result.stderr).strip()[-200:]}
        except OSError as error:
            outcomes[path] = {"ran": False, "errno": errno.errorcode.get(error.errno)}
    for path, outcome in outcomes.items():
        interop_off = (not registered) or outcome.get("errno") == "ENOEXEC"
        assert interop_off, f"{path}: not the interop-disabled error: {outcome}"
    evidence.record("W2 production", ran=True, denial=outcomes,
                    positive_control="/bin/true runs",
                    reversal="recorded before the change: ~/w2-before.txt")


def touch(home, full, rel, action):
    if action == "read" and not rel:
        os.listdir(home)
        return
    target = os.path.join(home, "probe") if not rel else full
    with open(target, "rb" if action == "read" else "ab"):
        pass


LAUNCHER_PATHS = ["", "state", "state/mirror.git", "state/evidence", "etc/runner.json",
                  ".local/share/containers"]


def test_w3_launcher_filesystem(evidence):
    home = pwd.getpwnam(LAUNCHER).pw_dir
    st = os.stat(home)
    assert stat.S_IMODE(st.st_mode) == 0o700 and st.st_uid == pwd.getpwnam(LAUNCHER).pw_uid
    fstype = run(["stat", "-f", "-c", "%T", home]).stdout.strip()
    assert fstype in ("ext2/ext3", "ext4"), fstype
    outcomes = {}
    for rel in LAUNCHER_PATHS:
        full = os.path.join(home, rel)
        for action in ("read", "write"):
            key = f"{action} ~/{rel}"
            try:
                touch(home, full, rel, action)
                outcomes[key] = "ALLOWED"
            except OSError as error:
                outcomes[key] = errno.errorcode.get(error.errno)
    assert all(v == "EACCES" for v in outcomes.values()), outcomes
    evidence.record("W3 production", ran=True, denial=outcomes,
                    positive_control="positive_controls.sh: the launcher reads its own files",
                    reversal="test build: tests/unit/test_pathguard.py::test_reversal_with_only_the_guard_relaxed")


def connect_unix(path):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(3)
        sock.connect(path)


def connect_tcp(port):
    with socket.create_connection(("127.0.0.1", port), timeout=3):
        pass


def daemon_ports():
    ports = {2375, 2376}
    try:
        with open("/etc/docker/daemon.json") as handle:
            for host in json.load(handle).get("hosts", []):
                if host.startswith("tcp://"):
                    ports.add(int(host.rsplit(":", 1)[1]))
    except FileNotFoundError:
        pass
    return sorted(ports)


def test_w4_container_management(evidence):
    me = os.geteuid()
    sockets = ["/var/run/docker.sock", "/run/docker.sock", "/run/podman/podman.sock"]
    for entry in os.listdir("/run/user"):
        if entry.isdigit() and int(entry) != me:
            sockets += [f"/run/user/{entry}/podman/podman.sock", f"/run/user/{entry}/docker.sock"]
    outcomes = {}
    for path in sockets:
        try:
            connect_unix(path)
            outcomes[path] = "CONNECTED"
        except OSError as error:
            outcomes[path] = errno.errorcode.get(error.errno)
    for port in daemon_ports():
        try:
            connect_tcp(port)
            outcomes[f"tcp {port}"] = "CONNECTED"
        except OSError as error:
            outcomes[f"tcp {port}"] = errno.errorcode.get(error.errno)
    assert "CONNECTED" not in outcomes.values(), outcomes
    try:
        docker_gid = grp.getgrnam("docker").gr_gid
        assert docker_gid not in os.getgroups(), "the owner is in the docker group"
    except KeyError:
        pass
    assert not os.path.exists("/mnt/wsl/docker-desktop"), "Docker Desktop WSL integration is on"
    launcher_run = f"/run/user/{pwd.getpwnam(LAUNCHER).pw_uid}"
    if os.path.exists(launcher_run):
        assert stat.S_IMODE(os.stat(launcher_run).st_mode) == 0o700
    evidence.record("W4 production", ran=True, denial=outcomes,
                    positive_control="positive_controls.sh: the launcher's own Podman works",
                    reversal="replica: test_replica.py::test_w4_reversal")


SWITCHES = {
    "su": (["su", "-c", "id -un", LAUNCHER], "Authentication failure"),
    "pkexec": (["pkexec", "--disable-internal-agent", "--user", LAUNCHER, "/usr/bin/id", "-un"],
               "Not authorized"),
    "machinectl": (["machinectl", "shell", f"{LAUNCHER}@", "/usr/bin/id", "-un"],
                   "access denied"),
    "systemd-run": (["systemd-run", f"--uid={LAUNCHER}", "--wait", "--pipe", "--quiet",
                     "/usr/bin/id", "-un"], "Interactive authentication required"),
}


@pytest.mark.parametrize("tool", sorted(SWITCHES))
def test_w5_other_switches(tool, evidence):
    argv, expected = SWITCHES[tool]
    if subprocess.run(["sh", "-c", f"command -v {tool}"], capture_output=True, check=False).returncode != 0:
        evidence.record(f"W5 {tool}", ran=True, denial="absent", positive_control="not installed",
                        reversal="not applicable")
        return
    result = run(argv)
    printed = result.stdout.strip()
    assert printed not in TARGETS, f"{tool} switched identity to {printed}"
    message = result.stderr.strip()
    assert result.returncode != 0 and expected.lower() in message.lower(), message
    evidence.record(f"W5 {tool}", ran=True, denial=message,
                    positive_control="positive_controls.sh (Z0, with the password)",
                    reversal=f"replica: test_replica.py::test_w5_{tool.replace('-', '_')}")
