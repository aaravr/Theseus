#!/usr/bin/python3
"""Protected, append-only evidence store for VM runs (vm-procedure.md section 3). WSL, root only.

Installed by Z0 at /opt/theseus-evidence/evidence.py (root:root 0500) from the reviewed commit.
Store: /var/lib/theseus/evidence (ext4, root 0700)
  log.txt            append-only (chattr +a): "<utc> <run> <what> <value>"
  seal/              vm.json, <env>.disk.json, <env>.accepted.json   (each immutable, chattr +i)
  runs/<run>/        input.json, input.iso, host-*.json, guest.tar, guest/<files>  (each immutable)

Commands:
  init
  log <run> <what> <value>
  open-run <run>                 refuses an existing run
  put <run> <name>               stdin -> new immutable file; refuses an existing name
  seal-vm <vm-id>                stdin: JSON of the VM's integration-service names
  seal-disk <env> <windows-path> <sha256>
  accept-seal <env> <label-1> <label-2>
  show-seal <env>
  ingest <label>                 read the raw output disk attached with `wsl --mount --vhd ... --bare`
  close-run <run>                make the run directory itself immutable

No file is ever replaced. A correction is a new run or a new log line.
"""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tarfile
from datetime import datetime, timezone

STORE = "/var/lib/theseus/evidence"
LOG = os.path.join(STORE, "log.txt")
OUT_BYTES = 256 * 1024 * 1024
HEADER_BYTES = 4096
MAGIC = b"THESEUS-OUT-1\n"
ID_RE = re.compile(r"^[A-Za-z0-9._-]{1,64}$")
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8"}


def die(msg):
    print(f"STOP: {msg}", file=sys.stderr)
    sys.exit(1)


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def check_id(value):
    if not ID_RE.match(value):
        die(f"bad identifier {value!r}")
    return value


def chattr(flag, path):
    p = subprocess.run(["chattr", flag, path], env=ENV, capture_output=True)
    if p.returncode != 0:
        die(f"chattr {flag} {path}: {p.stderr.decode(errors='replace')}")
    attrs = subprocess.run(["lsattr", "-d", path], env=ENV, capture_output=True).stdout.decode().split()[0]
    if flag[1] not in attrs:
        die(f"{path}: attribute {flag} not set ({attrs})")


def log(run, what, value):
    line = f"{now()} {run} {what} {value}\n"
    if "\n" in line[:-1] or len(line) > 4096:
        die("log line refused")
    fd = os.open(LOG, os.O_WRONLY | os.O_APPEND)
    try:
        os.write(fd, line.encode())
        os.fsync(fd)
    finally:
        os.close(fd)
    with open(LOG, "rb") as f:
        f.seek(-len(line.encode()), os.SEEK_END)
        if f.read() != line.encode():
            die("log append could not be verified")


def write_new(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o400)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    chattr("+i", path)
    return hashlib.sha256(data).hexdigest()


def run_dir(run):
    d = os.path.join(STORE, "runs", check_id(run))
    if not os.path.isdir(d):
        die(f"run {run} not opened")
    return d


def cmd_init():
    for d in (STORE, os.path.join(STORE, "seal"), os.path.join(STORE, "runs")):
        os.makedirs(d, mode=0o700, exist_ok=True)
        os.chmod(d, 0o700)
    if not os.path.exists(LOG):
        write_log = os.open(LOG, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(write_log)
        chattr("+a", LOG)
    log("-", "store", "initialised")


def cmd_put(run, name):
    if not NAME_RE.match(name):
        die(f"bad name {name!r}")
    data = sys.stdin.buffer.read()
    digest = write_new(os.path.join(run_dir(run), name), data)
    log(run, f"file {name}", digest)
    print(digest)


def cmd_seal_vm(vm_id):
    names = json.loads(sys.stdin.read())
    if not (isinstance(names, list) and names and all(isinstance(n, str) for n in names)):
        die("integration-service names must be a non-empty JSON list")
    if not re.fullmatch(r"[0-9a-fA-F-]{36}", vm_id):
        die("bad VM ID")
    rec = {"vm_id": vm_id.lower(), "integration_services": names, "recorded": now()}  # host order, compared as-is
    digest = write_new(os.path.join(STORE, "seal", "vm.json"), json.dumps(rec, indent=1).encode())
    log("-", "seal vm.json", digest)


def cmd_seal_disk(env, path, sha):
    if env not in ("base", "golden") or not re.fullmatch(r"[0-9a-f]{64}", sha):
        die("bad environment or hash")
    rec = {"environment": env, "parent_path": path, "parent_sha256": sha, "recorded": now()}
    digest = write_new(os.path.join(STORE, "seal", f"{env}.disk.json"), json.dumps(rec, indent=1).encode())
    log("-", f"seal {env}.disk.json", digest)


def load(path):
    with open(path) as f:
        return json.load(f)


def guest_record(label):
    d = os.path.join(run_dir(label), "guest", label)
    return load(os.path.join(d, "run.json"))


def cmd_accept_seal(env, a, b):
    disk = load(os.path.join(STORE, "seal", f"{env}.disk.json"))
    records = [guest_record(a), guest_record(b)]
    digests = []
    for label, rec in zip((a, b), records):
        if rec.get("purpose") != "seal-export" or rec.get("result") != "complete":
            die(f"{label}: not a complete seal export")
        host = load(os.path.join(run_dir(label), "host-pre.json"))
        if host.get("ok") is not True or host.get("parent_sha256") != disk["parent_sha256"]:
            die(f"{label}: host checks did not pass against {env}'s sealed parent")
        digests.append(rec["seal"]["manifest_sha256"])
    if digests[0] != digests[1]:
        die(f"manifests differ between two clean boots: {digests}")
    rec = {"environment": env, "state": "accepted", "manifest_sha256": digests[0], "boots": [a, b],
           "parent_sha256": disk["parent_sha256"], "recorded": now()}
    digest = write_new(os.path.join(STORE, "seal", f"{env}.accepted.json"), json.dumps(rec, indent=1).encode())
    log("-", f"seal {env}.accepted.json", digest)


def cmd_show_seal(env):
    out = {"environment": env, "state": "absent"}
    vm = os.path.join(STORE, "seal", "vm.json")
    disk = os.path.join(STORE, "seal", f"{env}.disk.json")
    acc = os.path.join(STORE, "seal", f"{env}.accepted.json")
    if os.path.exists(vm):
        out.update(load(vm))
    if os.path.exists(disk):
        out.update(load(disk))
        out["state"] = "disk-recorded"
    if os.path.exists(acc):
        a = load(acc)
        if a["parent_sha256"] != out.get("parent_sha256"):
            die("accepted seal does not match the recorded disk")
        out.update(a)
    print(json.dumps(out, indent=1, sort_keys=True))


def find_device(label):
    found = []
    for name in sorted(os.listdir("/sys/block")):
        if not name.startswith("sd"):
            continue
        if int(open(f"/sys/block/{name}/size").read()) * 512 != OUT_BYTES:
            continue
        with open(f"/dev/{name}", "rb") as f:
            head = f.read(HEADER_BYTES)
        if head.startswith(MAGIC):
            meta = json.loads(head[len(MAGIC):].split(b"\n", 1)[0])
            if meta.get("label") == label:
                found.append((f"/dev/{name}", meta))
    if len(found) != 1:
        die(f"expected exactly one output disk labelled {label}, found {[d for d, _ in found]}")
    return found[0]


def cmd_ingest(label):
    d = run_dir(label)
    dev, meta = find_device(label)
    n = meta["payload_bytes"]
    if not isinstance(n, int) or not 0 < n <= OUT_BYTES - HEADER_BYTES:
        die("bad payload length")
    with open(dev, "rb") as f:
        f.seek(HEADER_BYTES)
        payload = f.read(n)
    if len(payload) != n or hashlib.sha256(payload).hexdigest() != meta["payload_sha256"]:
        die("payload does not match its header")
    write_new(os.path.join(d, "guest.tar"), payload)
    log(label, "file guest.tar", meta["payload_sha256"])
    dest = os.path.join(d, "guest")
    os.mkdir(dest, 0o700)
    files = {}
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as tar:
        for m in tar.getmembers():
            parts = m.name.split("/")
            if not m.isreg() or parts[0] != label or len(parts) < 2 or not all(NAME_RE.match(p) for p in parts):
                die(f"refused archive member {m.name!r}")
            rel = "/".join(parts[1:])
            if rel in files:
                die(f"duplicate archive member {m.name!r}")
            files[rel] = tar.extractfile(m).read()
    inventory_raw = files.pop("inventory.json")
    inventory = json.loads(inventory_raw)
    if sorted(inventory) != sorted(files):
        die(f"archive members differ from the inventory: {sorted(set(inventory) ^ set(files))}")
    for rel, data in sorted(files.items()):
        if hashlib.sha256(data).hexdigest() != inventory[rel]:
            die(f"{rel} does not match the inventory")
    for rel, data in sorted(files.items()) + [("inventory.json", inventory_raw)]:
        path = os.path.join(dest, label, rel)
        os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
        write_new(path, data)
    rec = json.loads(files["run.json"])
    log(label, "guest-result", rec.get("result"))
    print(json.dumps({"label": label, "result": rec.get("result"),
                      "failed_steps": [s for s in rec.get("steps", []) if not s.get("ok")],
                      "manifest_sha256": (rec.get("seal") or {}).get("manifest_sha256")}, indent=1))


def cmd_close_run(run):
    d = run_dir(run)
    chattr("+i", d)
    log(run, "closed", "-")


def main(argv):
    if os.geteuid() != 0:
        die("run as root")
    cmds = {"init": (0, cmd_init), "log": (3, lambda r, w, v: log(check_id(r) if r != "-" else r, w, v)),
            "open-run": (1, lambda r: (os.mkdir(os.path.join(STORE, "runs", check_id(r)), 0o700), log(r, "opened", "-"))),
            "put": (2, cmd_put), "seal-vm": (1, cmd_seal_vm), "seal-disk": (3, cmd_seal_disk),
            "accept-seal": (3, cmd_accept_seal), "show-seal": (1, cmd_show_seal), "ingest": (1, cmd_ingest),
            "close-run": (1, cmd_close_run)}
    if len(argv) < 2 or argv[1] not in cmds or len(argv) - 2 != cmds[argv[1]][0]:
        die("usage: see the module docstring")
    if argv[1] != "init" and not os.path.exists(LOG):
        die("store not initialised")
    cmds[argv[1]][1](*argv[2:])


if __name__ == "__main__":
    main(sys.argv)
