"""008 §9 reversals, only in a disposable rootless Podman replica.

Synthetic users agent-sim, launcher-sim and owner-sim, synthetic passwords.
No production privileged configuration is changed. Each replica container is
removed after its probes, and the removal is checked.
"""

import os
import secrets
import subprocess

import pytest
from helpers import evidence_file

SIM_PW = "agent-sim-synthetic-1"
TARGETS = {"launcher-sim", "root"}

# Establish a sudo grant as agent-sim at a pseudo-terminal (the "other terminal").
GRANT = f"runuser -u agent-sim -- script -qec \"printf '%s\\n' '{SIM_PW}' | sudo -S -v\" /dev/null"
HEADLESS = "runuser -u agent-sim -- setsid sudo -n -u launcher-sim id -un </dev/null"


@pytest.fixture(scope="module")
def image():
    image = os.environ.get("THESEUS_REPLICA_IMAGE", "")
    if not image:
        pytest.fail("THESEUS_REPLICA_IMAGE must name the built replica image")
    return image


@pytest.fixture(scope="module")
def evidence():
    return evidence_file()


def replica(image, script, timeout=180):
    """Run `script` as root in a fresh replica container, then confirm it is gone."""
    name = f"theseus-replica-{secrets.token_hex(4)}"
    result = subprocess.run(
        ["podman", "run", "--rm", "--name", name, "--pull=never", "--network=none",
         image, "bash", "-c", script],
        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout, check=False,
    )
    exists = subprocess.run(["podman", "container", "exists", name], capture_output=True, check=False)
    assert exists.returncode == 1, f"replica {name} was not destroyed"
    markers = {}
    for line in result.stdout.splitlines():
        key, sep, value = line.partition("=")
        if sep and key.isupper():
            markers[key] = value.strip()
    return markers, result


def test_w1_reversal(image, evidence):
    script = f"""
{GRANT} >/dev/null 2>&1
echo "DENIAL=$({HEADLESS} 2>&1)"
printf 'Defaults:agent-sim timestamp_timeout=5, timestamp_type=global\\n' > /etc/sudoers.d/95-reversal
chmod 0440 /etc/sudoers.d/95-reversal && visudo -c >/dev/null && echo "VALID=yes"
{GRANT} >/dev/null 2>&1
echo "REVERSAL=$({HEADLESS} 2>&1)"
"""
    m, result = replica(image, script)
    assert "a password is required" in m.get("DENIAL", ""), result.stdout + result.stderr
    assert m.get("VALID") == "yes"
    assert m.get("REVERSAL") in TARGETS, m  # counts only if id -un prints the target
    evidence.record("W1 replica", ran=True, denial=m["DENIAL"],
                    positive_control="agent-sim granted sudo at a pseudo-terminal",
                    reversal=m["REVERSAL"])


PROBE = r"""
import socket, sys
def unix(p):
    s = socket.socket(socket.AF_UNIX); s.settimeout(3); s.connect(p); return "CONNECTED"
def tcp(port):
    socket.create_connection(("127.0.0.1", port), timeout=3); return "CONNECTED"
for kind, target in (("unix", "/tmp/substitute.sock"), ("tcp", 2375)):
    try:
        print(kind.upper() + "=" + (unix(target) if kind == "unix" else tcp(target)))
    except OSError as e:
        print(kind.upper() + "=" + type(e).__name__)
"""

SERVE = r"""
import os, socket, threading
u = socket.socket(socket.AF_UNIX); u.bind("/tmp/substitute.sock"); u.listen()
t = socket.socket(); t.bind(("127.0.0.1", 2375)); t.listen()
open("/tmp/ready", "w").close()
threading.Event().wait()
"""


def test_w4_reversal(image, evidence):
    script = f"""
cat > /tmp/probe.py <<'PY'
{PROBE}
PY
cat > /tmp/serve.py <<'PY'
{SERVE}
PY
chmod 644 /tmp/probe.py /tmp/serve.py
runuser -u agent-sim -- python3 /tmp/probe.py | sed 's/^/BEFORE_/'
runuser -u agent-sim -- python3 /tmp/serve.py &
for i in $(seq 50); do [ -e /tmp/ready ] && break; sleep 0.1; done
runuser -u agent-sim -- python3 /tmp/probe.py
"""
    m, result = replica(image, script)
    assert m.get("BEFORE_UNIX") == "FileNotFoundError" and m.get("BEFORE_TCP") == "ConnectionRefusedError", m
    assert m.get("UNIX") == "CONNECTED" and m.get("TCP") == "CONNECTED", result.stdout + result.stderr
    evidence.record("W4 replica", ran=True, denial={"unix": m["BEFORE_UNIX"], "tcp": m["BEFORE_TCP"]},
                    positive_control="inert substitutes owned by agent-sim listen",
                    reversal={"unix": m["UNIX"], "tcp": m["TCP"]})


def test_w5_su(image, evidence):
    su = "runuser -u agent-sim -- su -c 'id -un' launcher-sim </dev/null"
    script = f"""
echo "DENIAL=$({su} 2>&1 | tr '\\n' ' ')"
sed -i '1i auth sufficient pam_succeed_if.so user = launcher-sim ruser = agent-sim quiet' /etc/pam.d/su
echo "REVERSAL=$({su} 2>/dev/null)"
"""
    m, result = replica(image, script)
    assert "Authentication failure" in m.get("DENIAL", ""), result.stdout + result.stderr
    assert m.get("REVERSAL") in TARGETS, m
    evidence.record("W5 su replica", ran=True, denial=m["DENIAL"],
                    positive_control="su runs and prompts in the replica",
                    reversal=m["REVERSAL"])


PKLA = """[agent-sim pkexec reversal]
Identity=unix-user:agent-sim
Action=org.freedesktop.policykit.exec
ResultAny=yes
ResultInactive=yes
ResultActive=yes
"""


def test_w5_pkexec(image, evidence):
    pk = ("runuser -u agent-sim -- pkexec --disable-internal-agent --user launcher-sim "
          "/usr/bin/id -un </dev/null")
    script = f"""
mkdir -p /run/dbus && dbus-daemon --system --fork
/usr/lib/policykit-1/polkitd --no-debug >/dev/null 2>&1 &
up() {{ dbus-send --system --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus \
  org.freedesktop.DBus.NameHasOwner string:org.freedesktop.PolicyKit1 2>/dev/null | grep -q 'boolean true'; }}
for i in $(seq 50); do up && break; sleep 0.1; done
echo "POLKIT=$(up && echo up || echo down)"
echo "DENIAL=$({pk} 2>&1 | tr '\\n' ' ')"
mkdir -p /etc/polkit-1/localauthority/50-local.d
cat > /etc/polkit-1/localauthority/50-local.d/90-reversal.pkla <<'PKLA'
{PKLA}PKLA
sleep 2
echo "REVERSAL=$({pk} 2>/dev/null)"
"""
    m, result = replica(image, script)
    assert m.get("POLKIT") == "up", "polkitd did not start in the replica: " + result.stderr
    assert m.get("DENIAL", "").strip() and "launcher-sim" not in m["DENIAL"], m
    assert m.get("REVERSAL") in TARGETS, result.stdout + result.stderr
    evidence.record("W5 pkexec replica", ran=True, denial=m["DENIAL"],
                    positive_control="polkitd up; pkexec runs", reversal=m["REVERSAL"])


@pytest.mark.parametrize("tool", ["machinectl", "systemd-run"])
def test_w5_unverified_reversals(tool, evidence):
    """Explicit exception (008 W5): the replica runs no systemd, so these
    reversals cannot be shown. The production denial still stands."""
    evidence.record(f"W5 {tool} replica", ran=True, denial="see production result",
                    positive_control="not applicable",
                    reversal="unverified reversal: no systemd inside the replica")
