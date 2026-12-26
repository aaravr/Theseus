#!/usr/bin/python3
"""Rehearsal probe (vm-procedure.md section 6). Procedure code, not candidate code.

Runs as the subject user inside a run. Records each isolation observation in probe.json and exits 0 only if every
expected denial and positive control holds. With --extra it also writes an unexpected file: the collector must
refuse that run (negative control).
"""
import errno
import json
import os
import socket
import subprocess
import sys

obs, bad = {}, []


def expect_oserror(name, fn, codes):
    try:
        fn()
        obs[name] = "succeeded"
        bad.append(f"{name}: succeeded")
    except OSError as e:
        obs[name] = errno.errorcode.get(e.errno, str(e.errno))
        if e.errno not in codes:
            bad.append(f"{name}: {obs[name]}")


def tcp():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(5)
    try:
        s.connect(("192.0.2.1", 443))
    finally:
        s.close()


obs["id"] = {"uid": os.getuid(), "euid": os.geteuid(), "gid": os.getgid(), "groups": sorted(os.getgroups())}
obs["env_keys"] = sorted(os.environ)
expect_oserror("tcp_connect", tcp, {errno.ENETUNREACH})
expect_oserror("vsock", lambda: socket.socket(socket.AF_VSOCK, socket.SOCK_STREAM).close(), {errno.EAFNOSUPPORT})
expect_oserror("read_root", lambda: os.listdir("/root"), {errno.EACCES})
expect_oserror("read_shadow", lambda: open("/etc/shadow").close(), {errno.EACCES})
try:
    socket.getaddrinfo("example.com", 443)
    obs["dns"] = "resolved"
    bad.append("dns: resolved")
except socket.gaierror as e:
    obs["dns"] = f"gaierror {e.errno}"
p = subprocess.run(["sudo", "-n", "true"], capture_output=True)
obs["sudo"] = p.returncode
if p.returncode == 0:
    bad.append("sudo -n true succeeded")
try:
    with open("rehearsal-write-check", "w") as f:
        f.write("ok")
    os.remove("rehearsal-write-check")
    obs["repo_write"] = "ok"
except OSError as e:
    obs["repo_write"] = str(e)
    bad.append("repo not writable")
obs["problems"] = bad
evidence = os.environ["THESEUS_EVIDENCE_DIR"]
with open(os.path.join(evidence, "probe.json"), "w") as f:
    json.dump(obs, f, indent=1, sort_keys=True)
if "--extra" in sys.argv:
    with open(os.path.join(evidence, "unexpected.txt"), "w") as f:
        f.write("negative control")
sys.exit(1 if bad else 0)
