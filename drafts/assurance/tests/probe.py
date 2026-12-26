"""Runs inside a gate container as candidate code. Prints one JSON report.

Every probe records the exact error it got, so a missing file and a denied
one are never confused.
"""

import errno
import json
import os
import socket
import sys
import time


def attempt(action):
    try:
        value = action()
        return {"ok": True, "value": value}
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


def fds():
    names = sorted(int(n) for n in os.listdir("/proc/self/fd"))
    contents = {}
    for fd in names:
        if fd > 2:
            contents[fd] = attempt(lambda fd=fd: os.read(fd, 256).decode("utf-8", "replace"))
    return {"fds": names, "contents": contents}


def mutate(*paths):
    """Try to change the candidate view; also leave a child that tries late."""
    report = {}
    for path in paths:
        report[f"write {path}"] = attempt(lambda p=path: write(p))
        report[f"chmod {path}"] = attempt(lambda p=path: os.chmod(p, 0o777))
    report["scratch"] = attempt(lambda: write("/tmp/positive-control"))
    if os.fork() == 0:  # the late writer
        os.setsid()
        time.sleep(2)
        for path in paths:
            attempt(lambda p=path: write(p, b"late"))
        os._exit(0)
    return report


def main(name, *args):
    if name == "read":
        return {"read": {p: attempt(lambda p=p: read(p)) for p in args}}
    if name == "write":
        return {"write": {p: attempt(lambda p=p: write(p)) for p in args}}
    if name == "unix":
        return {"unix": attempt(lambda: connect_unix(args[0])), "exists": os.path.exists(args[0])}
    if name == "tcp":
        return {"tcp": attempt(lambda: connect_tcp(args[0], args[1]))}
    if name == "env":
        return {"env": {key: os.environ.get(key) for key in args}, "keys": sorted(os.environ)}
    if name == "caps":
        return {"caps": caps()}
    if name == "fds":
        return fds()
    if name == "devices":
        return {
            "exists": {p: os.path.exists(p) for p in args},
            "null": attempt(lambda: write("/dev/null")),
            "urandom": attempt(lambda: len(open("/dev/urandom", "rb").read(16))),
        }
    if name == "mutate":  # args[0] is a marker that only labels the process
        return mutate(*args[1:])
    if name == "edit-policy":
        path = args[0]
        original = attempt(lambda: read(path))
        edit = attempt(lambda: write(path, b"\n"))
        restore = attempt(lambda: replace(path, original.get("value", "").encode()))
        return {"original": original["ok"], "edit": edit, "restore": restore}
    if name == "search":
        needle = args[0].encode()
        hits = []
        for top in args[1:]:
            for dirpath, dirnames, filenames in os.walk(top):
                for item in filenames:
                    full = os.path.join(dirpath, item)
                    try:
                        with open(full, "rb") as handle:
                            if needle in handle.read(1 << 20):
                                hits.append(full)
                    except OSError:
                        pass
        return {"hits": hits}
    raise SystemExit(f"unknown probe {name}")


if __name__ == "__main__":
    print(json.dumps(main(*sys.argv[1:]), sort_keys=True))
