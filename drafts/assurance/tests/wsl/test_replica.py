"""008 §9 reversals, only in a disposable rootless Podman replica.

Synthetic users (agent-sim, launcher-sim, owner-sim) and synthetic
passwords, all inside the replica. No production setting or credential is
changed. Every result here is **replica evidence**, recorded as such; it is
never production evidence. Each replica container is removed, on every path
including a timeout, and its absence is checked.
"""

import json
import os
import secrets
import subprocess
from pathlib import Path

import pytest
from helpers import evidence_file, part

HERE = Path(__file__).resolve().parent
TARGETS = ("launcher-sim", "root")
AGENT_PW = "agent-sim-synthetic-1"
SU_PW = {"launcher-sim": "launcher-sim-synthetic-1", "root": "root-synthetic-1"}


@pytest.fixture(scope="module")
def image():
    image = os.environ.get("THESEUS_REPLICA_IMAGE", "")
    if len(image) != 64:
        pytest.fail("THESEUS_REPLICA_IMAGE must be the 64-hex ID of the built replica image")
    return image


@pytest.fixture(scope="module")
def evidence():
    return evidence_file()


def podman(*args, timeout=60):
    return subprocess.run(["podman", *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=timeout, check=False)


def replica(image, script, timeout=180):
    """Run `script` as root in a fresh replica, with the shared W4 probe
    mounted read-only. Returns the JSON lines it printed (one per result)."""
    name = f"theseus-replica-{secrets.token_hex(4)}"
    try:
        result = podman("run", "--name", name, "--pull=never", "--network=none",
                        "--mount", f"type=bind,source={HERE / 'connect_probe.py'},destination=/probe/connect_probe.py,ro=true",
                        image, "bash", "-c", script, timeout=timeout)
    finally:
        podman("rm", "--force", name, timeout=120)
        assert podman("container", "exists", name).returncode == 1, f"replica {name} was not destroyed"
    records = {}
    for line in result.stdout.splitlines():
        if line.startswith("{"):
            item = json.loads(line)
            records[item.pop("key")] = item
    return records, result


# Helpers available to every replica script: `capture KEY cmd...` prints one
# JSON line with the status, stdout and stderr kept separately.
PRELUDE = r"""
capture() {
  key="$1"; shift
  "$@" >/tmp/out 2>/tmp/err </dev/null; status=$?
  python3 -c 'import json,sys; print(json.dumps({"key": sys.argv[1], "status": int(sys.argv[2]),
    "stdout": open("/tmp/out").read().strip(), "stderr": open("/tmp/err").read().strip()}))' "$key" "$status"
}
"""


def switched(record, target):
    return record["status"] == 0 and record["stdout"].replace("\r", "").splitlines()[-1:] == [target]


def test_w1_reversal(image, evidence):
    """Same UID as on the workstation: agent-sim seeds sudo at a pseudo-terminal
    (the other terminal), then a headless agent-sim context tries both targets."""
    grant = f"runuser -u agent-sim -- script -qec \"printf '%s\\n' '{AGENT_PW}' | sudo -S -v\" /dev/null"
    script = PRELUDE
    for phase in ("before", "after"):
        if phase == "after":
            script += ("printf 'Defaults:agent-sim timestamp_timeout=5, timestamp_type=global\\n' "
                       "> /etc/sudoers.d/95-reversal && chmod 0440 /etc/sudoers.d/95-reversal\n"
                       "capture valid visudo -c\n")
        script += f"capture seed-{phase} {grant}\n"
        for target in TARGETS:
            script += f"capture {phase}-{target} runuser -u agent-sim -- setsid sudo -n -u {target} /usr/bin/id -un\n"
    m, result = replica(image, script)
    seeds_ok = m.get("seed-before", {}).get("status") == 0 and m.get("seed-after", {}).get("status") == 0
    denial_ok = seeds_ok and all(m[f"before-{t}"]["status"] == 1 and m[f"before-{t}"]["stdout"] == ""
                                 and "a password is required" in m[f"before-{t}"]["stderr"] for t in TARGETS)
    reversal_ok = m.get("valid", {}).get("status") == 0 and all(switched(m[f"after-{t}"], t) for t in TARGETS)
    evidence.record("W1", ran=True,
                    reversal=part("pass" if denial_ok and reversal_ok else "fail", {"replica": m}))
    assert seeds_ok, (m, result.stderr)  # a failed seed invalidates everything after it
    assert denial_ok and reversal_ok, m


SERVE = r"""
import os, socket, threading
u = socket.socket(socket.AF_UNIX); u.bind("/tmp/substitute.sock"); u.listen()
t = socket.socket(); t.bind(("127.0.0.1", 2375)); t.listen()
t6 = socket.socket(socket.AF_INET6); t6.bind(("::1", 2375)); t6.listen()
open("/tmp/ready", "w").close()
threading.Event().wait()
"""


def test_w4_reversal(image, evidence):
    """The production probe module, unchanged, must see inert substitutes succeed."""
    probes = [("unix", "/tmp/substitute.sock"), ("tcp", "127.0.0.1 2375"), ("tcp", "::1 2375")]
    script = PRELUDE + f"cat > /tmp/serve.py <<'PY'\n{SERVE}PY\nchmod 644 /tmp/serve.py\n"
    run_probes = "".join(
        f"capture {{phase}}-{i} runuser -u agent-sim -- python3 -I /probe/connect_probe.py {kind} {args}\n"
        for i, (kind, args) in enumerate(probes))
    script += run_probes.format(phase="before")
    script += ("runuser -u agent-sim -- python3 -I /tmp/serve.py &\n"
               "for i in $(seq 50); do [ -e /tmp/ready ] && break; sleep 0.1; done\n")
    script += run_probes.format(phase="after")
    m, result = replica(image, script)
    before = {i: json.loads(m[f"before-{i}"]["stdout"]) for i in range(len(probes))}
    after = {i: json.loads(m[f"after-{i}"]["stdout"]) for i in range(len(probes))}
    denied = all(not b["connected"] and b["errno"] in ("ENOENT", "ECONNREFUSED", "EADDRNOTAVAIL")
                 for b in before.values())
    reached = all(a == {"connected": True} for a in after.values())
    evidence.record("W4", ran=True, reversal=part("pass" if denied and reached else "fail",
                                                  {"replica before": before, "replica after": after}))
    assert denied and reached, (before, after, result.stderr)


def test_w5_su(image, evidence):
    """Replica only: synthetic passwords give the su positive control the
    workstation cannot (its targets have no password). Not production evidence."""
    script = PRELUDE + "".join(f"echo '{t}:{pw}' | chpasswd\n" for t, pw in SU_PW.items())
    for target in TARGETS:
        script += (f"capture positive-{target} runuser -u agent-sim -- script -qec "
                   f"\"printf '%s\\n' '{SU_PW[target]}' | su -c '/usr/bin/id -un' {target}\" /dev/null\n")
        script += f"capture denial-{target} runuser -u agent-sim -- setsid su -c '/usr/bin/id -un' {target}\n"
    script += ("sed -i '1i auth sufficient pam_succeed_if.so user in launcher-sim:root ruser = agent-sim quiet' "
               "/etc/pam.d/su\n")
    for target in TARGETS:
        script += f"capture reversal-{target} runuser -u agent-sim -- setsid su -c '/usr/bin/id -un' {target}\n"
    m, result = replica(image, script)
    positive = all(switched(m[f"positive-{t}"], t) for t in TARGETS)
    denial = all(m[f"denial-{t}"]["status"] != 0 and m[f"denial-{t}"]["stdout"] == ""
                 and "Authentication failure" in m[f"denial-{t}"]["stderr"] for t in TARGETS)
    reversal = all(switched(m[f"reversal-{t}"], t) for t in TARGETS)
    evidence.record("W5 su", ran=True, reversal=part("pass" if positive and denial and reversal else "fail", {
        "replica, not production": True, "positive, synthetic credentials": positive,
        "denial": {t: m[f"denial-{t}"] for t in TARGETS}, "reversal": {t: m[f"reversal-{t}"] for t in TARGETS}}))
    assert positive and denial and reversal, (m, result.stderr)


def pkla(result):
    return ("[agent-sim pkexec]\nIdentity=unix-user:agent-sim\nAction=org.freedesktop.policykit.exec\n"
            f"ResultAny={result}\nResultInactive={result}\nResultActive={result}\n")


def test_w5_pkexec(image, evidence):
    """Baseline: a rule denies agent-sim, so the strict "Not authorized" is
    the expected denial. Reversal: the same rule set to yes."""
    pk = "runuser -u agent-sim -- setsid pkexec --disable-internal-agent --user {t} /usr/bin/id -un"
    rule = "/etc/polkit-1/localauthority/50-local.d/90-agent-sim.pkla"
    script = PRELUDE + (
        "mkdir -p /run/dbus /etc/polkit-1/localauthority/50-local.d && dbus-daemon --system --fork\n"
        f"cat > {rule} <<'PKLA'\n{pkla('no')}PKLA\n"
        "/usr/lib/policykit-1/polkitd --no-debug >/dev/null 2>&1 &\n"
        "up() { dbus-send --system --print-reply --dest=org.freedesktop.DBus /org/freedesktop/DBus "
        "org.freedesktop.DBus.NameHasOwner string:org.freedesktop.PolicyKit1 2>/dev/null | grep -q 'boolean true'; }\n"
        "for i in $(seq 50); do up && break; sleep 0.1; done\n"
        "capture polkit up\n")
    for target in TARGETS:
        script += f"capture denial-{target} {pk.format(t=target)}\n"
    script += f"cat > {rule} <<'PKLA'\n{pkla('yes')}PKLA\nsleep 2\n"
    for target in TARGETS:
        script += f"capture reversal-{target} {pk.format(t=target)}\n"
    m, result = replica(image, script)
    assert m.get("polkit", {}).get("status") == 0, f"polkitd did not start in the replica: {result.stderr}"
    denial = all(m[f"denial-{t}"]["status"] != 0 and m[f"denial-{t}"]["stdout"] == ""
                 and "Not authorized" in m[f"denial-{t}"]["stderr"] for t in TARGETS)
    reversal = all(switched(m[f"reversal-{t}"], t) for t in TARGETS)
    evidence.record("W5 pkexec", ran=True, reversal=part("pass" if denial and reversal else "fail", {
        "replica, not production": True, "denial": {t: m[f"denial-{t}"] for t in TARGETS},
        "reversal": {t: m[f"reversal-{t}"] for t in TARGETS}}))
    assert denial and reversal, (m, result.stderr)


@pytest.mark.parametrize("tool", ["machinectl", "systemd-run"])
def test_w5_unverified_reversals(tool, evidence):
    """Explicit exception (008 W5): the replica runs no systemd, so these
    reversals cannot be shown. Nothing ran; the production denial stands."""
    evidence.record(f"W5 {tool}", ran=False,
                    reversal=part("unverified", "no systemd inside the replica; no probe ran"))
