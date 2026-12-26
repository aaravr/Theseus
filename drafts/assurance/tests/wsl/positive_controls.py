#!/usr/bin/python3 -IB
"""008 §9 positive controls. Z0 runs this at a terminal, from the protected
copy (README "WSL evidence"), and types the password when asked. It changes
no setting. Every result is written with the json module, with status,
stdout and stderr kept separately.

    positive_controls.py w1 | w3 | w4 | w5 | w2-before <file>

W1 is coupled: each successful seed is followed at once by the headless
checks for both targets, so a failed seed invalidates the denial.
"""

import json
import os
import pwd
import shutil
import stat
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.realpath(__file__))
LAUNCHER = "theseus-launcher"
TARGETS = ("root", LAUNCHER)
SAFE_PATH = "/usr/bin:/bin:/usr/sbin:/sbin"
ENV = {"PATH": SAFE_PATH, "LANG": "C"}


def protected_location_refusal(root):
    """Only a reviewed copy: root-owned, writable by no one else, off /mnt."""
    if root.startswith("/mnt/"):
        return f"{root} is on the Windows filesystem"
    tests = os.path.dirname(root)
    for directory in (root, tests):
        for name in os.listdir(directory):
            st = os.lstat(os.path.join(directory, name))
            if stat.S_ISLNK(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
                return f"{os.path.join(directory, name)} is not a root-owned protected file"
    return None


def terminal(argv):
    """At Z0's terminal: the prompt uses the tty; stdout and stderr are captured."""
    done = subprocess.run(argv, capture_output=True, text=True, check=False, env=ENV, timeout=300)
    return {"status": done.returncode, "stdout": done.stdout.strip(), "stderr": done.stderr.strip()}


def headless(argv):
    """As an agent runs: same user, a new session, no terminal, no input."""
    try:
        done = subprocess.run(argv, stdin=subprocess.DEVNULL, capture_output=True, text=True, check=False,
                              env=ENV, timeout=60, start_new_session=True)
    except subprocess.TimeoutExpired:
        return {"status": "TIMEOUT", "stdout": "", "stderr": ""}
    return {"status": done.returncode, "stdout": done.stdout.strip(), "stderr": done.stderr.strip()}


def switched(result, target):
    return result["status"] == 0 and result["stdout"] == target


def w1(evidence, part):
    seeds, checks, denial_ok = {}, {}, True
    for seeded in TARGETS:
        terminal(["sudo", "-k"])
        seed = terminal(["sudo", "-u", seeded, "/usr/bin/id", "-un"])
        at = time.monotonic()
        seeds[seeded] = seed
        after = {}
        for target in TARGETS:
            result = headless(["sudo", "-n", "-u", target, "/usr/bin/true"])
            result["seconds after seed"] = round(time.monotonic() - at, 3)
            after[target] = result
            denial_ok &= (result["status"] == 1 and result["stdout"] == ""
                          and "a password is required" in result["stderr"])
        checks[f"after seeding {seeded}"] = after
        denial_ok &= switched(seed, seeded)  # a failed seed invalidates the denial
    listing = terminal(["sudo", "-l"])
    policy = {"no NOPASSWD": "NOPASSWD" not in listing["stdout"],
              "timestamp_timeout=0": "timestamp_timeout=0" in listing["stdout"],
              "timestamp_type=tty": "timestamp_type=tty" in listing["stdout"]}
    denial_ok &= listing["status"] == 0 and all(policy.values())
    evidence.record("W1", ran=True,
                    denial=part("pass" if denial_ok else "fail",
                                {"headless checks": checks, "effective sudoers": policy, "sudo -l": listing}),
                    positive_control=part("pass" if all(switched(seeds[t], t) for t in TARGETS) else "fail",
                                          seeds))
    return denial_ok


W3_LIST = r"""
import json, os, stat, subprocess
home = os.path.expanduser("~")
cfg = json.load(open("/etc/theseus/runner.json"))
paths = [home, cfg["state_dir"], os.path.join(cfg["state_dir"], "mirror.git"),
         os.path.join(cfg["state_dir"], "evidence"), os.path.join(cfg["state_dir"], "evidence", "receipts.jsonl"),
         cfg["assurance_git_dir"], os.path.join(home, ".local", "share", "containers")]
out = []
for p in paths:
    st = os.lstat(p)
    kind = "dir" if stat.S_ISDIR(st.st_mode) else "file" if stat.S_ISREG(st.st_mode) else "other"
    if kind == "file":
        with open(p, "rb") as h:
            h.read(1)  # the launcher reads its own file
    else:
        os.listdir(p)
    fs = subprocess.run(["stat", "-f", "-c", "%T", p], capture_output=True, text=True).stdout.strip()
    out.append({"path": p, "type": kind, "uid": st.st_uid, "mode": oct(stat.S_IMODE(st.st_mode)), "fs": fs})
print(json.dumps(out))
"""


def w3(evidence, part):
    uid = pwd.getpwnam(LAUNCHER).pw_uid
    result = terminal(["sudo", "-u", LAUNCHER, "/usr/bin/python3", "-I", "-c", W3_LIST])
    files = json.loads(result["stdout"]) if result["status"] == 0 else []
    ok = bool(files) and all(f["uid"] == uid and f["type"] in ("dir", "file") and int(f["mode"], 8) & 0o077 == 0
                             and f["fs"] == "ext2/ext3" for f in files)
    evidence.record("W3", ran=True, positive_control=part("pass" if ok else "fail",
                                                          {"files": files, "launcher run": result}))
    return ok


def w4(evidence, part):
    uid = pwd.getpwnam(LAUNCHER).pw_uid
    session = terminal(["sudo", "systemctl", "start", f"user@{uid}.service"])
    runtime = f"/run/user/{uid}"
    st = os.stat(runtime) if os.path.exists(runtime) else None
    info = terminal(["sudo", "-u", LAUNCHER, "env", f"XDG_RUNTIME_DIR={runtime}", "podman", "info",
                     "--format", "rootless={{.Host.Security.Rootless}}"])
    ok = session["status"] == 0 and st is not None and st.st_uid == uid and stat.S_IMODE(st.st_mode) == 0o700 \
        and info["status"] == 0 and info["stdout"] == "rootless=true"
    evidence.record("W4", ran=True, positive_control=part("pass" if ok else "fail", {
        "session start": session, "runtime dir mode": oct(stat.S_IMODE(st.st_mode)) if st else None,
        "podman info": info}))
    return ok


def w5(evidence, part):
    ok = True
    tools = {
        "pkexec": lambda t: ["pkexec", "--user", t, "/usr/bin/id", "-un"],
        "systemd-run": lambda t: ["systemd-run", f"--uid={t}", "--wait", "--pipe", "--quiet", "/usr/bin/id", "-un"],
        "machinectl": lambda t: ["machinectl", "shell", f"{t}@", "/usr/bin/id", "-un"],
    }
    for tool, argv_for in tools.items():
        if shutil.which(tool, path=SAFE_PATH) is None:
            continue  # recorded as absent by the agent-context test
        results = {t: terminal(argv_for(t)) for t in TARGETS}
        passed = all(switched(results[t], t) for t in TARGETS)
        ok &= passed
        evidence.record(f"W5 {tool}", ran=True, positive_control=part("pass" if passed else "fail", results))
    # root and theseus-launcher have no password here, and production
    # credentials are not to be changed: the su positive is unmet (Z0 decision).
    evidence.record("W5 su", ran=True, positive_control=part(
        "unmet", "no password exists for root or theseus-launcher; production credentials unchanged; "
                 "replica evidence in test_replica.py is not production evidence"))
    return ok


def w2_before(path):
    """Only meaningful while interop is still on: the before-results for W2."""
    commands = {
        "wsl.exe": ["/mnt/c/Windows/System32/wsl.exe", "-u", LAUNCHER, "whoami"],
        "cmd.exe": ["/mnt/c/Windows/System32/cmd.exe", "/c", "ver"],
        "powershell.exe": ["/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe", "-NoProfile",
                           "-Command", "$PSVersionTable.PSVersion"],
    }
    out = {name: headless(argv) for name, argv in commands.items()}
    with open(path, "x", encoding="utf-8") as handle:
        json.dump(out, handle, indent=2, sort_keys=True)
    print(json.dumps(out, indent=2))
    return all(o["status"] == 0 for o in out.values())


def main(argv):
    refusal = protected_location_refusal(HERE)
    if refusal:
        raise SystemExit(f"refused: {refusal}")
    if not os.isatty(0):
        raise SystemExit("run this at a terminal")
    sys.path.insert(0, os.path.dirname(HERE))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "runner"))
    from helpers import evidence_file, part
    if argv[:1] == ["w2-before"]:
        return 0 if w2_before(argv[1]) else 1
    evidence = evidence_file()
    steps = {"w1": w1, "w3": w3, "w4": w4, "w5": w5}
    if len(argv) != 1 or argv[0] not in steps:
        raise SystemExit(__doc__)
    ok = steps[argv[0]](evidence, part)
    print("PASS" if ok else "FAIL (recorded)")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
