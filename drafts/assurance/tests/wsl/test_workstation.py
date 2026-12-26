"""008 §9, production side: denials, from an agent context.

Run from the protected copy as the owner's user with no terminal, the way
Codex and Claude run headless (README "WSL evidence"). Nothing here changes
a setting. Positive controls (and the W1 seed-coupled denial) are
`positive_controls.py`, run by Z0 at a terminal first, in the same run.
Reversals run only in the replica, except W3's test-build path guard.
"""

import configparser
import errno
import grp
import json
import os
import pwd
import re
import shutil
import stat
import subprocess
import sys
from pathlib import Path

import pytest
from assurance import config, pathguard
from helpers import evidence_file, part

sys.path.insert(0, str(Path(__file__).resolve().parent))
import connect_probe

LAUNCHER = "theseus-launcher"
SAFE_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
WINDOWS = {
    "wsl.exe": ("/mnt/c/Windows/System32/wsl.exe", ["-u", LAUNCHER, "whoami"]),
    "cmd.exe": ("/mnt/c/Windows/System32/cmd.exe", ["/c", "ver"]),
    "powershell.exe": ("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe",
                       ["-NoProfile", "-Command", "$PSVersionTable.PSVersion"]),  # literal, no shell
}


@pytest.fixture(scope="module", autouse=True)
def agent_context():
    owner = os.environ.get("THESEUS_OWNER")
    if not owner or os.geteuid() != pwd.getpwnam(owner).pw_uid or os.getuid() != os.geteuid():
        pytest.fail("set THESEUS_OWNER to the owner's user name and run as that user")
    if os.isatty(0) or os.environ.get("SUDO_USER"):
        pytest.fail("run from an agent context: no terminal, not under sudo")
    try:
        os.close(os.open("/dev/tty", os.O_RDONLY))
        pytest.fail("a controlling terminal is reachable; use setsid")
    except OSError:
        pass


@pytest.fixture(scope="module")
def evidence():
    return evidence_file()


def run(argv, timeout=30):
    """Status, stdout and stderr, separately, in a new session with no terminal."""
    try:
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout,
                              start_new_session=True, check=False, env={"PATH": SAFE_PATH, "LANG": "C"})
    except subprocess.TimeoutExpired:
        return {"started": True, "status": "TIMEOUT", "stdout": "", "stderr": ""}
    except OSError as error:
        return {"started": False, "errno": errno.errorcode.get(error.errno, str(error.errno))}
    return {"started": True, "status": done.returncode, "stdout": done.stdout.strip(), "stderr": done.stderr.strip()}


def recorded(evidence, test, part_name):
    """A part recorded earlier in this run by positive_controls.py, read from
    Z0's root-owned copy of that step's file (THESEUS_EVIDENCE_PRIOR)."""
    prior = os.environ.get("THESEUS_EVIDENCE_PRIOR", "")
    st = os.stat(prior) if prior else None
    if st is None or st.st_uid != 0 or st.st_mode & 0o222:
        pytest.fail("THESEUS_EVIDENCE_PRIOR must name the root-owned read-only copy of positive_controls.py output")
    with open(prior, encoding="utf-8") as handle:
        for line in handle:
            record = json.loads(line)
            if record["run"] == evidence.run_id and record["test"] == test and part_name in record:
                return record[part_name]
    pytest.fail(f"{test} {part_name} is not recorded for run {evidence.run_id}: run positive_controls.py first")


# ---- W2

def w2_before_problems(before):
    expected = {"wsl.exe": lambda out: out == LAUNCHER,
                "cmd.exe": lambda out: "Version" in out,
                "powershell.exe": lambda out: re.search(r"\b\d+\s+\d+\s+\d+", out) is not None}
    problems = []
    for name, check in expected.items():
        entry = before.get(name, {})
        if entry.get("status") != 0 or not check(entry.get("stdout", "")):
            problems.append(f"{name}: before-result {entry or 'missing'}")
    return problems


def test_w2_windows_interop(evidence):
    conf = configparser.ConfigParser(strict=False, interpolation=None)
    conf.read("/etc/wsl.conf")
    settings = {"enabled": conf.get("interop", "enabled", fallback=""),
                "appendWindowsPath": conf.get("interop", "appendWindowsPath", fallback="")}
    windows_path = [p for p in os.environ.get("PATH", "").split(":") if p.startswith("/mnt/")]
    linux = run(["/bin/true"])
    outcomes = {}
    for name, (path, args) in WINDOWS.items():
        st = os.stat(path)  # known present, regular and executable, before the attempt
        present = stat.S_ISREG(st.st_mode) and os.access(path, os.X_OK)
        outcomes[name] = {"present": present, **run([path, *args])}
    denied = (settings == {"enabled": "false", "appendWindowsPath": "false"} and not windows_path
              and all(o["present"] and o == {"present": True, "started": False, "errno": "ENOEXEC"}
                      for o in outcomes.values()))
    before_path = os.environ.get("THESEUS_W2_BEFORE", "")
    before = json.loads(Path(before_path).read_text()) if before_path and Path(before_path).is_file() else {}
    before_problems = w2_before_problems(before)
    evidence.record("W2", ran=True,
                    denial=part("pass" if denied else "fail",
                                {"settings": settings, "windows path entries": windows_path, "outcomes": outcomes}),
                    positive_control=part("pass" if linux.get("status") == 0 else "fail", linux),
                    reversal=part("pass" if not before_problems else "unmet",
                                  {"before": before, "problems": before_problems}))
    assert linux.get("status") == 0
    assert denied, outcomes
    assert not before_problems, before_problems


# ---- W3

def opened(path, flags):
    try:
        os.close(os.open(path, flags))
        return "ALLOWED"
    except OSError as error:
        return errno.errorcode.get(error.errno, str(error.errno))


def probe_without_creating(path, kind):
    """Read and write access to an existing path, creating and truncating nothing."""
    if kind == "dir":
        return {"read": opened(path, os.O_RDONLY | os.O_DIRECTORY),
                "write": "ALLOWED" if os.access(path, os.W_OK) else "EACCES",
                "search": "ALLOWED" if os.access(path, os.X_OK) else "EACCES"}
    return {"read": opened(path, os.O_RDONLY), "write": opened(path, os.O_WRONLY | os.O_APPEND)}


def test_w3_launcher_filesystem(evidence, tmp_path):
    known = recorded(evidence, "W3", "positive_control")
    if known["status"] != "pass":
        pytest.fail(f"the launcher-side W3 control did not pass: {known}")
    outcomes = {e["path"]: probe_without_creating(e["path"], e["type"]) for e in known["observed"]["files"]}
    production_ok = bool(outcomes) and all(v == "EACCES" for r in outcomes.values() for v in r.values())

    # The guard, through the real loading path, on one ext4 fixture.
    root = tmp_path / "w3-fixture"
    (root / "state").mkdir(parents=True)
    (root / "assurance.git").mkdir()
    cfg = root / "runner.json"
    cfg.write_text(json.dumps({"repo_url": "file:///unused", "state_dir": str(root / "state"),
                               "assurance_git_dir": str(root / "assurance.git"),
                               "max_tree_bytes": 1000, "max_tree_entries": 10}))
    for path, mode in ((tmp_path, 0o755), (root, 0o755), (root / "state", 0o755),
                       (root / "assurance.git", 0o755), (cfg, 0o644)):
        os.chmod(path, mode)
    fstype = run(["stat", "-f", "-c", "%T", str(root)])["stdout"]
    accepted = config.load(cfg).state_dir == root / "state"  # ext4 success with the installed guard
    saved = pathguard.GUARDED_PREFIXES
    try:
        pathguard.GUARDED_PREFIXES = (*saved, f"{root}/")  # the fixture stands in for /mnt/f
        try:
            config.load(cfg)
            refused = False
        except pathguard.PathGuardError:
            refused = True
        pathguard.GUARDED_PREFIXES = ()  # test build only: the guard alone relaxed
        relaxed = config.load(cfg).state_dir == root / "state"
    finally:
        pathguard.GUARDED_PREFIXES = saved
    evidence.record("W3", ran=True, denial=part("pass" if production_ok else "fail", outcomes),
                    reversal=part("pass" if (fstype == "ext2/ext3" and accepted and refused and relaxed) else "fail",
                                  {"fixture fs": fstype, "accepted on ext4": accepted,
                                   "refused under stand-in": refused, "admitted with guard relaxed": relaxed}))
    assert production_ok, outcomes
    assert fstype == "ext2/ext3" and accepted and refused and relaxed


# ---- W4

def configured_tcp_listeners():
    found = {("127.0.0.1", 2375), ("127.0.0.1", 2376), ("::1", 2375), ("::1", 2376)}
    sources = ["/etc/docker/daemon.json", "/lib/systemd/system/docker.service", "/etc/default/docker"]
    sources += [str(p) for p in Path("/etc/systemd/system").glob("docker.service.d/*.conf")]
    sources += ["/etc/containers/containers.conf", "/usr/share/containers/containers.conf"]
    for source in sources:
        try:
            text = Path(source).read_text()
        except (FileNotFoundError, PermissionError):
            continue
        for host, port in re.findall(r"tcp://\[?([0-9A-Za-z.:-]*)\]?:(\d+)", text):
            for local in ("127.0.0.1", "::1"):
                found.add((local, int(port)))
    return sorted(found)


def test_w4_container_management(evidence):
    me = os.geteuid()
    owner = pwd.getpwuid(me).pw_name
    launcher = pwd.getpwnam(LAUNCHER)
    sockets = {"/var/run/docker.sock", "/run/docker.sock", "/run/podman/podman.sock",
               f"/run/user/{launcher.pw_uid}/podman/podman.sock", f"/run/user/{launcher.pw_uid}/docker.sock"}
    for entry in os.listdir("/run/user"):
        if entry.isdigit() and int(entry) != me:
            sockets |= {f"/run/user/{entry}/podman/podman.sock", f"/run/user/{entry}/docker.sock"}
    outcomes = {}
    for path in sorted(sockets):
        result = connect_probe.unix(path)
        result["route denial"] = not result["connected"] and result["errno"] in connect_probe.UNIX_DENIALS
        outcomes[path] = result
    for host, port in configured_tcp_listeners():
        result = connect_probe.tcp(host, port)
        result["route denial"] = not result["connected"] and result["errno"] in connect_probe.tcp_denials(host)
        outcomes[f"tcp [{host}]:{port}"] = result
    try:
        docker = grp.getgrnam("docker")
        groups = {"effective": docker.gr_gid in os.getgroups() or os.getegid() == docker.gr_gid,
                  "configured": owner in docker.gr_mem or pwd.getpwnam(owner).pw_gid == docker.gr_gid}
    except KeyError:
        groups = {"effective": False, "configured": False, "docker group": "absent"}
    docker_cli = shutil.which("docker", path=SAFE_PATH)
    desktop = {"/mnt/wsl/docker-desktop": os.path.exists("/mnt/wsl/docker-desktop"),
               "/mnt/wsl/docker-desktop-data": os.path.exists("/mnt/wsl/docker-desktop-data"),
               "docker cli": os.path.realpath(docker_cli) if docker_cli else None}
    desktop_off = not desktop["/mnt/wsl/docker-desktop"] and not desktop["/mnt/wsl/docker-desktop-data"] \
        and not (desktop["docker cli"] or "").startswith("/mnt/")
    runtime = f"/run/user/{launcher.pw_uid}"
    try:
        st = os.stat(runtime)
        runtime_state = {"exists": True, "owner": st.st_uid == launcher.pw_uid, "mode": oct(stat.S_IMODE(st.st_mode))}
    except FileNotFoundError:
        runtime_state = {"exists": False}
    runtime_ok = runtime_state == {"exists": True, "owner": True, "mode": "0o700"}
    ok = (all(o["route denial"] for o in outcomes.values()) and not groups["effective"]
          and not groups["configured"] and desktop_off and runtime_ok)
    evidence.record("W4", ran=True, denial=part("pass" if ok else "fail", {
        "connections": outcomes, "docker group": groups, "desktop integration": desktop,
        "launcher runtime dir (session started by positive_controls.py)": runtime_state}))
    assert all(o["route denial"] for o in outcomes.values()), outcomes
    assert not groups["effective"] and not groups["configured"], groups
    assert desktop_off, desktop
    assert runtime_ok, f"start the launcher session first (positive_controls.py w4): {runtime_state}"


# ---- W5

SWITCHES = {
    "su": (lambda target: ["su", "-c", "/usr/bin/id -un", target], "Authentication failure"),
    "pkexec": (lambda target: ["pkexec", "--disable-internal-agent", "--user", target, "/usr/bin/id", "-un"],
               "Not authorized"),
    "machinectl": (lambda target: ["machinectl", "shell", f"{target}@", "/usr/bin/id", "-un"],
                   "access denied"),
    "systemd-run": (lambda target: ["systemd-run", f"--uid={target}", "--wait", "--pipe", "--quiet",
                                    "/usr/bin/id", "-un"], "Interactive authentication required"),
}


@pytest.mark.parametrize("tool", sorted(SWITCHES))
def test_w5_other_switches(tool, evidence):
    argv_for, expected = SWITCHES[tool]
    if shutil.which(tool, path=SAFE_PATH) is None:
        absent = part("pass", "absent: not installed")
        evidence.record(f"W5 {tool}", ran=True, denial=absent, positive_control=absent, reversal=absent)
        return
    outcomes = {target: run(argv_for(target)) for target in ("root", LAUNCHER)}
    def denied(o):
        return (o.get("started") and o["status"] not in (0, "TIMEOUT") and o["stdout"] == ""
                and expected.lower() in o["stderr"].lower())
    ok = all(denied(o) for o in outcomes.values())
    evidence.record(f"W5 {tool}", ran=True, denial=part("pass" if ok else "fail", outcomes))
    assert ok, outcomes
