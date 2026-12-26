#!/usr/bin/python3
"""One run inside the disposable verification VM (vm-procedure.md section 7).

Run by Z0 as root on the VM console, on a fresh child of a sealed parent:

  guest_run.py run <run-id> <input-iso-sha256>   seal check, verify input, materialise, execute, capture, export
  guest_run.py seal-export <label>               seal check, export the manifest (procedure section 4.4)

The input ISO hash is the one value Z0 types. It comes from the protected
evidence store outside the VM. Everything else the run needs is inside the
ISO, which is bound by that hash.

Every attempt produces a root-written run.json and, if the output disk can
be written, an export. A failed step stops later steps and is recorded. The
record never claims credit. Credit is decided outside the VM by Z0 and the
reviewer.

Python 3.10 standard library only. This is procedure code sealed into the
parent disk, not the runner and not code under test.
"""
import hashlib
import io
import json
import os
import pwd
import re
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import time
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

sys.dont_write_bytecode = True  # keep the sealed script directory unchanged
sys.path.insert(0, "/opt/theseus-vm")
import seal_check  # noqa: E402  (sealed alongside this file)

SYS_ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
GIT_ENV = dict(SYS_ENV, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL="/dev/null", GIT_NO_REPLACE_OBJECTS="1",
               GIT_TERMINAL_PROMPT="0", HOME="/nonexistent", GIT_ATTR_NOSYSTEM="1")
INPUT_DEV = "/dev/sr0"
MNT_IN = "/mnt/in"
WORK = "/srv/run"
OUT_BYTES = 256 * 1024 * 1024
HEADER_BYTES = 4096
MAGIC = b"THESEUS-OUT-1\n"
SUBJECT_USERS = ("tester", "theseus-launcher")
MAX_OUTPUT_FILE = 32 * 1024 * 1024
MAX_STREAM = 32 * 1024 * 1024
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
SPEC_KEYS = {"argv", "user", "timeout_s", "expected_status", "env", "outputs", "junit", "expected_nodes",
             "targets", "seeded_faults", "purpose"}


class StepFailed(Exception):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_file(path, limit=None):
    h = hashlib.sha256()
    n = 0
    with open(path, "rb") as f:
        while True:
            chunk = f.read(1 << 20)
            if not chunk:
                break
            n += len(chunk)
            if limit is not None and n > limit:
                raise StepFailed(f"{path} exceeds {limit} bytes")
            h.update(chunk)
    return h.hexdigest(), n


def run(argv, env=SYS_ENV, **kw):
    p = subprocess.run(argv, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=600, **kw)
    if p.returncode != 0:
        raise StepFailed(f"{' '.join(argv)}: status {p.returncode}: {p.stderr.decode(errors='replace')[:500]}")
    return p.stdout


def git(repo, *args):
    return run(["git", "-C", repo, *args], env=GIT_ENV)


def safe_relpath(path):
    """A tree or output path: UTF-8, relative, no empty, '.', '..' or '.git' component, no control characters."""
    if not path or path.startswith("/") or len(path.encode()) > 1024:
        return False
    if any(ord(c) < 32 or c == "\x7f" or c == "\\" for c in path):
        return False
    return all(part not in ("", ".", "..") and part.lower() != ".git" and len(part.encode()) <= 255
               for part in path.split("/"))


class Run:
    def __init__(self, run_id):
        self.record = {"run": run_id, "record_version": 1, "environment_label": "hyperv-vm-replica",
                       "started": now(), "steps": [], "credit": "none: decided outside the VM by Z0 and the reviewer"}
        self.out = os.path.join(WORK, "out")
        self.failed = False

    def step(self, name, fn):
        if self.failed:
            self.record["steps"].append({"step": name, "ok": False, "detail": "not run: an earlier step failed"})
            return None
        t0 = now()
        try:
            result = fn()
        except (StepFailed, OSError, ValueError, KeyError, subprocess.SubprocessError, ET.ParseError) as e:
            self.failed = True
            self.record["steps"].append({"step": name, "ok": False, "start": t0, "end": now(), "detail": str(e)[:2000]})
            print(f"STEP {name}: FAILED: {e}")
            return None
        self.record["steps"].append({"step": name, "ok": True, "start": t0, "end": now(), "detail": result})
        print(f"STEP {name}: ok")
        return result


def fresh_dirs():
    if os.path.lexists(WORK):
        raise StepFailed(f"{WORK} already exists: this is not a fresh child")
    os.makedirs(os.path.join(WORK, "out"), mode=0o700)
    os.makedirs(MNT_IN, mode=0o755, exist_ok=True)
    if os.listdir(MNT_IN):
        raise StepFailed(f"{MNT_IN} is not empty")
    return "fresh"


def seal(r):
    text, digest, failures = seal_check.evaluate()
    r.record["seal"] = {"manifest_sha256": digest, "failures": failures}
    if text is not None:
        with open(os.path.join(r.out, "manifest.txt"), "w") as f:
            f.write(text)
    if failures:
        raise StepFailed(f"{len(failures)} seal failure(s): {failures[:5]}")
    return {"manifest_sha256": digest}


def verify_input(r, expected_iso):
    if not re.fullmatch(r"[0-9a-f]{64}", expected_iso):
        raise StepFailed("typed input hash is not 64 lowercase hex characters")
    actual, size = sha256_file(INPUT_DEV)
    r.record["input_iso_sha256"] = actual
    if actual != expected_iso:
        raise StepFailed(f"input device hash {actual} differs from the typed value")
    run(["mount", "-t", "iso9660", "-o", "ro,nodev,nosuid,noexec", INPUT_DEV, MNT_IN])
    names = sorted(os.listdir(MNT_IN))
    if names != ["SHA256SUMS", "in.bundle", "input.json"]:
        raise StepFailed(f"input inventory {names}")
    sums = {}
    for line in open(os.path.join(MNT_IN, "SHA256SUMS")).read().splitlines():
        digest, name = line.split("  ", 1)
        sums[name] = digest
    if sorted(sums) != ["in.bundle", "input.json"]:
        raise StepFailed(f"SHA256SUMS lists {sorted(sums)}")
    for name, digest in sums.items():
        if sha256_file(os.path.join(MNT_IN, name))[0] != digest:
            raise StepFailed(f"{name} does not match SHA256SUMS")
    raw = open(os.path.join(MNT_IN, "input.json"), "rb").read()
    inp = json.loads(raw)
    r.record["input_json_sha256"] = sha256_bytes(raw)
    if inp["run"] != r.record["run"]:
        raise StepFailed(f"input is for run {inp['run']!r}")
    if inp["baseline_manifest_sha256"] != r.record["seal"]["manifest_sha256"]:
        raise StepFailed("running manifest differs from the accepted seal manifest recorded outside the VM")
    if inp["environment"] != seal_check.environment_name():
        raise StepFailed(f"input expects {inp['environment']}, VM is {seal_check.environment_name()}")
    spec = inp["spec"]
    if set(spec) - SPEC_KEYS or not {"argv", "user", "timeout_s", "expected_status", "outputs"} <= set(spec):
        raise StepFailed(f"run spec keys {sorted(spec)}")
    if spec["user"] not in SUBJECT_USERS:
        raise StepFailed(f"subject user {spec['user']!r} is not allowed; root subjects are refused")
    if spec.get("seeded_faults"):
        raise StepFailed("seeded faults are not supported by this procedure revision")
    if not (isinstance(spec["argv"], list) and spec["argv"] and all(isinstance(a, str) for a in spec["argv"])):
        raise StepFailed("argv must be a non-empty list of strings")
    for o in spec["outputs"]:
        if not safe_relpath(o):
            raise StepFailed(f"unsafe output path {o!r}")
    for key in ("commit", "tree", "spec_sha256", "parent_sha256"):
        r.record[key] = inp[key]
    if sha256_bytes(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()) != inp["spec_sha256"]:
        raise StepFailed("spec hash does not match")
    r.record["spec"] = spec
    return inp


def blob_oid(data):
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def materialise(r, inp):
    repo = os.path.join(WORK, "repo")
    run(["git", "clone", "--quiet", "--no-local", "--no-checkout", os.path.join(MNT_IN, "in.bundle"), repo], env=GIT_ENV)
    git(repo, "fsck", "--full", "--strict", "--no-dangling")
    commit, tree = inp["commit"], inp["tree"]
    git(repo, "update-ref", "--no-deref", "HEAD", commit)
    git(repo, "read-tree", commit)
    observed = {
        "HEAD": git(repo, "rev-parse", "--verify", "HEAD").decode().strip(),
        "HEAD^{tree}": git(repo, "rev-parse", "--verify", "HEAD^{tree}").decode().strip(),
        "index tree": git(repo, "write-tree").decode().strip(),
    }
    if observed != {"HEAD": commit, "HEAD^{tree}": tree, "index tree": tree}:
        raise StepFailed(f"Git identity {observed}")
    raw = git(repo, "ls-tree", "-r", "-z", "--full-tree", commit)
    entries = []
    for rec in raw.split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, kind, oid = meta.decode().split()
        entries.append([mode, oid, path.decode("utf-8")])
    if entries != inp["entries"]:
        raise StepFailed("ls-tree differs from the input's recorded entries")
    for mode, oid, path in entries:
        if mode not in ("100644", "100755") or not safe_relpath(path):
            raise StepFailed(f"unsupported entry {mode} {path!r}")
        dest = os.path.join(repo, path)
        os.makedirs(os.path.dirname(dest), mode=0o755, exist_ok=True)
        data = git(repo, "cat-file", "blob", oid)
        fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.chmod(dest, 0o755 if mode == "100755" else 0o644)
    return {"git": observed, "entries": len(entries)}


def compare(r, inp):
    """Independent of Git: walk the materialised tree and hash every file as a Git blob in Python."""
    repo = os.path.join(WORK, "repo")
    expected = {path: (mode, oid) for mode, oid, path in inp["entries"]}
    expected_dirs = {"/".join(p.split("/")[:i]) for p in expected for i in range(1, p.count("/") + 1)}
    seen, dirs, problems = {}, set(), []
    for dirpath, dirnames, filenames in os.walk(repo):
        rel = os.path.relpath(dirpath, repo)
        if rel == ".":
            dirnames[:] = [d for d in dirnames if d != ".git"]
            rel = ""
        for d in dirnames:
            p = f"{rel}/{d}" if rel else d
            if not stat.S_ISDIR(os.lstat(os.path.join(repo, p)).st_mode):
                problems.append(f"not a directory: {p}")
            dirs.add(p)
        for name in filenames:
            p = f"{rel}/{name}" if rel else name
            st = os.lstat(os.path.join(repo, p))
            if not stat.S_ISREG(st.st_mode):
                problems.append(f"not a regular file: {p}")
                continue
            data = open(os.path.join(repo, p), "rb").read()
            seen[p] = ("100755" if st.st_mode & 0o111 else "100644", blob_oid(data), stat.S_IMODE(st.st_mode))
    for p in sorted(set(expected) - set(seen)):
        problems.append(f"missing: {p}")
    for p in sorted(set(seen) - set(expected)):
        problems.append(f"extra: {p}")
    for p in sorted(dirs ^ expected_dirs):
        problems.append(f"directory set differs: {p}")
    for p in sorted(set(seen) & set(expected)):
        mode, oid = expected[p]
        smode, soid, perm = seen[p]
        if soid != oid:
            problems.append(f"bytes: {p}")
        if perm != (0o755 if mode == "100755" else 0o644):
            problems.append(f"mode: {p} {oct(perm)}")
    result = {"files": len(seen), "directories": len(dirs), "problems": problems}
    with open(os.path.join(r.out, "tree-comparison.json"), "w") as f:
        json.dump(result, f, indent=1)
    if problems:
        raise StepFailed(f"{len(problems)} tree difference(s): {problems[:5]}")
    return {"files": len(seen), "directories": len(dirs), "result": "identical"}


def chown_tree(path, uid, gid):
    for dirpath, dirnames, filenames in os.walk(path):
        for n in [dirpath] + [os.path.join(dirpath, x) for x in dirnames + filenames]:
            os.lchown(n, uid, gid)


def user_processes(uid):
    pids = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            if os.stat(f"/proc/{pid}").st_uid == uid:
                pids.append(int(pid))
        except FileNotFoundError:
            pass
    return pids


def execute(r, inp):
    spec = inp["spec"]
    user = pwd.getpwnam(spec["user"])
    home = user.pw_dir
    repo, evidence = os.path.join(home, "repo"), os.path.join(home, "evidence")
    for p in (repo, evidence):
        if os.path.lexists(p):
            raise StepFailed(f"{p} exists before the run")
    shutil.move(os.path.join(WORK, "repo"), repo)
    os.mkdir(evidence, 0o700)
    chown_tree(repo, user.pw_uid, user.pw_gid)
    os.lchown(evidence, user.pw_uid, user.pw_gid)
    env = {"HOME": home, "PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
           "XDG_RUNTIME_DIR": f"/run/user/{user.pw_uid}", "PYTHONDONTWRITEBYTECODE": "1",
           "THESEUS_EVIDENCE_DIR": evidence, "THESEUS_EVIDENCE_RUN": r.record["run"]}
    for k, v in (spec.get("env") or {}).items():
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,63}", k) or not isinstance(v, str) or k in env:
            raise StepFailed(f"spec env entry {k!r} refused")
        env[k] = v
    argv = ["setpriv", f"--reuid={user.pw_uid}", f"--regid={user.pw_gid}", "--init-groups", "--", *spec["argv"]]
    r.record["executed"] = {"argv": spec["argv"], "user": spec["user"], "uid": user.pw_uid, "env": env, "cwd": repo}
    stdout_path, stderr_path = os.path.join(r.out, "stdout.bin"), os.path.join(r.out, "stderr.bin")
    timed_out = False
    with open(stdout_path, "wb") as so, open(stderr_path, "wb") as se:
        start = time.monotonic()
        p = subprocess.Popen(argv, env=env, cwd=repo, stdin=subprocess.DEVNULL, stdout=so, stderr=se,
                             close_fds=True, start_new_session=True)
        try:
            status = p.wait(timeout=spec["timeout_s"])
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(p.pid, signal.SIGKILL)
            status = p.wait(timeout=60)
        elapsed = time.monotonic() - start
    # Completion and cleanup before any collection: no process of the subject user may survive.
    run(["systemctl", "stop", f"user@{user.pw_uid}.service"])
    for _ in range(20):
        left = user_processes(user.pw_uid)
        if not left:
            break
        for pid in left:
            try:
                os.kill(pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        time.sleep(0.5)
    left = user_processes(user.pw_uid)
    result = {"exit_status": status, "timed_out": timed_out, "elapsed_s": round(elapsed, 3),
              "expected_status": spec["expected_status"], "surviving_processes": left,
              "stdout_bytes": os.path.getsize(stdout_path), "stderr_bytes": os.path.getsize(stderr_path)}
    r.record["execution"] = result
    if left:
        raise StepFailed(f"subject processes survived cleanup: {left}")
    if max(result["stdout_bytes"], result["stderr_bytes"]) > MAX_STREAM:
        raise StepFailed("stdout or stderr exceeds its bound")
    return result


def collect(r, inp):
    """Accept exactly the expected regular files from the subject's evidence directory."""
    spec = inp["spec"]
    evidence = os.path.join(pwd.getpwnam(spec["user"]).pw_dir, "evidence")
    expected = set(spec["outputs"]) | ({spec["junit"]} if spec.get("junit") else set())
    found, problems = {}, []
    for dirpath, dirnames, filenames in os.walk(evidence):
        rel = os.path.relpath(dirpath, evidence)
        for name in dirnames + filenames:
            p = name if rel == "." else f"{rel}/{name}"
            st = os.lstat(os.path.join(evidence, p))
            if not all(NAME_RE.match(part) for part in p.split("/")):
                problems.append(f"unsafe name: {p!r}")
            elif stat.S_ISDIR(st.st_mode):
                continue
            elif not stat.S_ISREG(st.st_mode):
                problems.append(f"not a regular file: {p}")
            elif st.st_size > MAX_OUTPUT_FILE:
                problems.append(f"too large: {p}")
            else:
                found[p] = st.st_size
    for p in sorted(expected - set(found)):
        problems.append(f"missing expected output: {p}")
    for p in sorted(set(found) - expected):
        problems.append(f"unexpected output: {p}")
    dest = os.path.join(r.out, "subject")
    os.mkdir(dest, 0o700)
    for p in sorted(set(found) & expected):
        fd = os.open(os.path.join(evidence, p), os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(fd, "rb") as src:
            data = src.read(MAX_OUTPUT_FILE + 1)
        os.makedirs(os.path.dirname(os.path.join(dest, p)), exist_ok=True)
        with open(os.path.join(dest, p), "xb") as f:
            f.write(data)
    r.record["outputs"] = {"expected": sorted(expected), "found": found, "problems": problems}
    if problems:
        raise StepFailed(f"{len(problems)} output problem(s): {problems[:5]}")
    return {"files": len(found)}


def reconcile_junit(r, inp):
    """Exact reconciliation of the JUnit report against the reviewed expected inventory."""
    spec = inp["spec"]
    if not spec.get("junit"):
        return {"junit": None}
    root = ET.parse(os.path.join(r.out, "subject", spec["junit"])).getroot()
    nodes, problems = {}, []
    for case in root.iter("testcase"):
        node = f"{case.get('classname', '')}::{case.get('name', '')}"
        outcome, message = "passed", ""
        for tag in ("error", "failure", "skipped"):
            el = case.find(tag)
            if el is not None:
                outcome, message = tag, (el.get("message") or "")[:2000]
                break
        if node in nodes:
            problems.append(f"duplicate node {node}")
        nodes[node] = {"outcome": outcome, "message": message}
    expected = list(spec.get("expected_nodes") or [])
    if len(set(expected)) != len(expected):
        problems.append("expected inventory has duplicates")
    for n in sorted(set(expected) - set(nodes)):
        problems.append(f"missing node {n}")
    for n in sorted(set(nodes) - set(expected)):
        problems.append(f"unexpected node {n}")
    for n, v in sorted(nodes.items()):
        if v["outcome"] in ("error", "skipped"):
            problems.append(f"{v['outcome']}: {n}")
    targets = spec.get("targets") or {}
    r.record["junit"] = {"nodes": nodes, "targets": {n: {"tag": t, **nodes.get(n, {"outcome": "absent"})}
                                                     for n, t in targets.items()},
                         "problems": problems}
    if problems:
        raise StepFailed(f"{len(problems)} inventory problem(s): {problems[:5]}")
    return {"nodes": len(nodes)}


def check_status(r, inp):
    ex = r.record.get("execution") or {}
    if ex.get("timed_out"):
        raise StepFailed("timed out")
    if ex.get("exit_status") != inp["spec"]["expected_status"]:
        raise StepFailed(f"exit status {ex.get('exit_status')} differs from expected {inp['spec']['expected_status']}")
    return "as expected"


def find_output_device():
    """Exactly one whole disk of OUT_BYTES with no partitions, and not the root filesystem's disk."""
    root_dev = os.stat("/").st_dev
    candidates = []
    for name in sorted(os.listdir("/sys/block")):
        if not name.startswith("sd"):
            continue
        size = int(open(f"/sys/block/{name}/size").read()) * 512
        parts = [p for p in os.listdir(f"/sys/block/{name}") if p.startswith(name)]
        devno = open(f"/sys/block/{name}/dev").read().strip()
        is_root = any(os.makedev(*map(int, open(f"/sys/block/{name}/{p}/dev").read().split(":"))) == root_dev
                      for p in parts)
        if size == OUT_BYTES and not parts and not is_root:
            candidates.append((name, devno))
    if len(candidates) != 1:
        raise StepFailed(f"output disk candidates {candidates}")
    return "/dev/" + candidates[0][0]


def export(r, label):
    """Write header + tar of the out directory to the raw output disk, then read it back."""
    inventory = {}
    for dirpath, _, filenames in os.walk(r.out):
        for n in sorted(filenames):
            p = os.path.join(dirpath, n)
            inventory[os.path.relpath(p, r.out)] = sha256_file(p)[0]
    r.record["finished"] = now()
    r.record["result"] = "failed" if r.failed else "complete"
    run_json = json.dumps(r.record, indent=1, sort_keys=True).encode()
    inventory["run.json"] = sha256_bytes(run_json)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w", format=tarfile.PAX_FORMAT) as tar:
        def add(name, data):
            ti = tarfile.TarInfo(f"{label}/{name}")
            ti.size, ti.mode, ti.mtime, ti.uid, ti.gid, ti.uname, ti.gname = len(data), 0o444, 0, 0, 0, "root", "root"
            tar.addfile(ti, io.BytesIO(data))
        for rel in sorted(k for k in inventory if k != "run.json"):
            add(rel, open(os.path.join(r.out, rel), "rb").read())
        add("run.json", run_json)
        add("inventory.json", json.dumps(inventory, indent=1, sort_keys=True).encode())
    payload = buf.getvalue()
    header = MAGIC + json.dumps({"label": label, "payload_bytes": len(payload),
                                 "payload_sha256": sha256_bytes(payload)}, sort_keys=True).encode() + b"\n"
    if len(header) > HEADER_BYTES or HEADER_BYTES + len(payload) > OUT_BYTES:
        raise StepFailed("export does not fit the output disk")
    dev = find_output_device()
    fd = os.open(dev, os.O_WRONLY | os.O_SYNC)
    try:
        os.write(fd, header.ljust(HEADER_BYTES, b"\0"))
        os.write(fd, payload)
        os.fsync(fd)
    finally:
        os.close(fd)
    with open(dev, "rb") as f:
        f.seek(HEADER_BYTES)
        back = f.read(len(payload))
    if sha256_bytes(back) != sha256_bytes(payload):
        raise StepFailed("read-back of the output disk differs")
    return sha256_bytes(payload)


def main(argv):
    if os.geteuid() != 0:
        print("must run as root")
        return 2
    if len(argv) == 4 and argv[1] == "run":
        r = Run(argv[2])
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", argv[2]):
            print("bad run id")
            return 2
        r.step("fresh", fresh_dirs)
        r.step("seal", lambda: seal(r))
        inp = r.step("input", lambda: verify_input(r, argv[3]))
        r.step("materialise", lambda: materialise(r, inp))
        r.step("compare", lambda: compare(r, inp))
        r.step("execute", lambda: execute(r, inp))
        r.step("collect", lambda: collect(r, inp))
        r.step("junit", lambda: reconcile_junit(r, inp))
        r.step("status", lambda: check_status(r, inp))
        label = argv[2]
    elif len(argv) == 3 and argv[1] == "seal-export":
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", argv[2]):
            print("bad label")
            return 2
        r = Run(argv[2])
        r.record["purpose"] = "seal-export"
        r.step("fresh", fresh_dirs)
        r.step("seal", lambda: seal(r))
        label = argv[2]
    else:
        print("usage: guest_run.py run <run-id> <input-iso-sha256> | seal-export <label>")
        return 2
    try:
        digest = export(r, label)
    except (StepFailed, OSError) as e:
        print(f"EXPORT FAILED: {e}")
        print(f"RESULT {label} export-failed")
        return 1
    print(f"RESULT {label} {'failed' if r.failed else 'complete'} PAYLOAD {digest}")
    return 1 if r.failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
