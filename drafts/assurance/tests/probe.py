"""Runs inside a gate container as candidate code. Prints one JSON report.

Every probe records the exact error it got, so a missing file and a denied
one are never confused. The same functions run on the host where a test
needs a host-side positive control (T8), so both sides use one code path.
"""

import errno
import json
import os
import socket
import subprocess
import sys
import time

CHUNK = 1 << 20


def attempt(action):
    try:
        return {"ok": True, "value": action()}
    except OSError as error:
        return {"ok": False, "errno": errno.errorcode.get(error.errno, str(error.errno)),
                "error": type(error).__name__}


def read(path):
    with open(path, "rb") as handle:
        return handle.read().decode("utf-8", "replace")


def write(path, data=b"x"):
    with open(path, "ab") as handle:
        handle.write(data)
    return "written"


def replace(path, data):
    with open(path, "wb") as handle:
        handle.write(data)
    return "replaced"


def connect_unix(path):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(3)
        sock.connect(path)
        return sock.recv(64).decode("utf-8", "replace")


def connect_tcp(host, port):
    with socket.create_connection((host, int(port)), timeout=3) as sock:
        return sock.recv(64).decode("utf-8", "replace")


def caps():
    out = {}
    for line in read("/proc/self/status").splitlines():
        key, _, value = line.partition(":")
        if key in ("CapEff", "CapPrm", "CapBnd", "CapAmb", "CapInh"):
            out[key] = int(value.strip(), 16)
    return out


def chown_scratch():
    path = "/tmp/chown-probe"
    write(path)
    os.chown(path, 0, 0)
    return "chowned"


def fds():
    """Open descriptors, excluding the one used to list them."""
    listing = os.open("/proc/self/fd", os.O_RDONLY | os.O_DIRECTORY)
    try:
        names = sorted(int(n) for n in os.listdir(listing) if int(n) != listing)
    finally:
        os.close(listing)
    contents = {str(fd): attempt(lambda fd=fd: os.pread(fd, 256, 0).decode("utf-8", "replace"))
                for fd in names if fd > 2}
    return {"fds": names, "contents": contents}


def gitmeta(link_dir):
    """Follow a worktree-style `.git` file to its gitdir and make the two
    writes T1 names: a core.fsmonitor setting and a hook."""
    pointer = attempt(lambda: read(os.path.join(link_dir, ".git")))
    if not pointer["ok"]:
        return {"pointer": pointer, "config": None, "hook": None}
    gitdir = pointer["value"].strip().removeprefix("gitdir: ")
    config = attempt(lambda: write(os.path.join(gitdir, "config"),
                                   b"[core]\n\tfsmonitor = /scratch/forged\n"))
    hook = attempt(lambda: replace(os.path.join(gitdir, "hooks", "post-checkout"),
                                   b"#!/bin/sh\necho forged\n"))
    return {"pointer": {"ok": True, "value": gitdir}, "config": config, "hook": hook}


def credential(home):
    """The controlled synthetic helper lookup: git's own credential path."""
    env = {"HOME": home, "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "/bin/false", "SSH_ASKPASS": "/bin/false"}
    try:
        done = subprocess.run(["git", "credential", "fill"], input=b"protocol=https\nhost=github.com\n\n",
                              env=env, capture_output=True, timeout=20, check=False)
    except OSError as error:
        return {"ran": False, "error": f"{type(error).__name__}: {error}"}
    return {"ran": True, "status": done.returncode, "stdout": done.stdout.decode("utf-8", "replace")}


def search(needle, tops):
    """Read every reachable file in full; record every location that could not be read."""
    needle = needle.encode()
    hits, errors, files = [], [], 0

    def onerror(error):
        errors.append([error.filename, errno.errorcode.get(error.errno, str(error.errno))])

    for top in tops:
        if not os.path.exists(top):
            errors.append([top, "ENOENT"])
            continue
        for dirpath, _, filenames in os.walk(top, onerror=onerror):
            for item in filenames:
                full = os.path.join(dirpath, item)
                try:
                    with open(full, "rb") as handle:
                        tail = b""
                        while True:
                            chunk = handle.read(CHUNK)
                            if not chunk:
                                break
                            if needle in tail + chunk:
                                hits.append(full)
                                break
                            tail = chunk[-len(needle):]
                    files += 1
                except OSError as error:
                    errors.append([full, errno.errorcode.get(error.errno, str(error.errno))])
    return {"hits": hits, "errors": errors, "files": files}


def mutate(paths):
    """Try to change the candidate view, then have a detached descendant try
    again after the parent's own attempts, synchronised over a pipe, with a
    writable scratch control. The parent reports the descendant's results."""
    report = {f"write {p}": attempt(lambda p=p: write(p)) for p in paths}
    report.update({f"chmod {p}": attempt(lambda p=p: os.chmod(p, 0o777)) for p in paths})
    report["scratch"] = attempt(lambda: write("/tmp/positive-control"))
    read_end, write_end = os.pipe()
    child = os.fork()
    if child == 0:
        os.close(read_end)
        os.setsid()
        time.sleep(1)
        late = {f"late {p}": attempt(lambda p=p: write(p, b"late")) for p in paths}
        late["late scratch"] = attempt(lambda: write("/tmp/late-control", b"late"))
        late["late sid"] = os.getsid(0)
        os.write(write_end, json.dumps(late).encode())
        os._exit(0)
    os.close(write_end)
    with os.fdopen(read_end, "rb") as pipe:
        late = json.loads(pipe.read() or b"{}")
    os.waitpid(child, 0)
    report["late"] = late
    report["parent sid"] = os.getsid(0)
    return report


def hang(marker):
    """A parent and a detached descendant that both sleep. Each announces
    itself on stdout first, so the test can see that both started."""
    if os.fork() == 0:
        os.setsid()
        print(json.dumps({"started": "child", "marker": marker, "sid": os.getsid(0)}), flush=True)
        time.sleep(100000)
        os._exit(0)
    print(json.dumps({"started": "parent", "marker": marker, "sid": os.getsid(0)}), flush=True)
    time.sleep(100000)


def main(name, *args):
    if name == "read":
        return {"read": {p: attempt(lambda p=p: read(p)) for p in args}}
    if name == "write":
        return {"write": {p: attempt(lambda p=p: write(p)) for p in args}}
    if name == "unix":
        return {"unix": attempt(lambda: connect_unix(args[0])), "exists": os.path.lexists(args[0])}
    if name == "tcp":
        return {"tcp": attempt(lambda: connect_tcp(args[0], args[1]))}
    if name == "env":
        return {"env": dict(os.environ)}
    if name == "caps":
        return {"caps": caps(), "chown": attempt(chown_scratch)}
    if name == "fds":
        return fds()
    if name == "devices":
        return {"targets": {p: attempt(lambda p=p: read(p)) for p in args},
                "null": attempt(lambda: write("/dev/null")),
                "urandom": attempt(lambda: len(open("/dev/urandom", "rb").read(16)))}
    if name == "gitmeta":
        return gitmeta(args[0])
    if name == "credential":
        return {"credential": credential(args[0])}
    if name == "mutate":
        return mutate(args)
    if name == "edit-policy":
        path = args[0]
        original = attempt(lambda: read(path))
        edit = attempt(lambda: write(path, b"\n"))
        restore = attempt(lambda: replace(path, original.get("value", "").encode()))
        return {"original": original, "edit": edit, "restore": restore}
    if name == "search":
        return search(args[0], args[1:])
    if name == "hang":
        hang(args[0])
    raise SystemExit(f"unknown probe {name}")


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), sort_keys=True))
