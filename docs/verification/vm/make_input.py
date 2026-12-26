#!/usr/bin/python3
"""Build the input ISO for one run (vm-procedure.md section 7.1). Run by Z0 in WSL, as root.

  make_input.py <repo> <commit> <spec-path> <environment> <run-id>

- <commit> is the full 40-hex commit named by the GO review that authorises the run. Z0 copies it from the review record.
- <spec-path> is the run spec's path inside that commit. The spec is reviewed and frozen with the commit; it is never taken from the working tree.
- The accepted seal for <environment> is read from the protected store.

The script uses a fresh, empty staging directory with absolute paths. It writes the run's input files to the store with
evidence.py (append-only), and copies the ISO to F:\\theseus-vm\\runs\\<run-id>\\input.iso for Hyper-V. It prints the
ISO hash: the one value Z0 types at the VM console.
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

EVIDENCE = "/opt/theseus-evidence/evidence.py"
WINDOWS_RUNS = "/mnt/f/theseus-vm/runs"
GIT_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null",
           "GIT_NO_REPLACE_OBJECTS": "1", "GIT_TERMINAL_PROMPT": "0", "HOME": "/nonexistent", "GIT_ATTR_NOSYSTEM": "1"}
SPEC_KEYS = {"argv", "user", "timeout_s", "expected_status", "env", "outputs", "junit", "expected_nodes",
             "targets", "seeded_faults", "purpose"}


def die(msg):
    print(f"STOP: {msg}", file=sys.stderr)
    sys.exit(1)


def run(argv, env=GIT_ENV, stdin=None):
    p = subprocess.run(argv, env=env, input=stdin, capture_output=True)
    if p.returncode != 0:
        die(f"{' '.join(argv)}: status {p.returncode}: {p.stderr.decode(errors='replace')[:500]}")
    return p.stdout


def git(repo, *args):
    return run(["git", "-c", f"safe.directory={repo}", "-C", repo, *args])


def safe_relpath(path):
    if not path or path.startswith("/") or len(path.encode()) > 1024:
        return False
    if any(ord(c) < 32 or c == "\x7f" or c == "\\" for c in path):
        return False
    return all(part not in ("", ".", "..") and part.lower() != ".git" and len(part.encode()) <= 255
               for part in path.split("/"))


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main(argv):
    if os.geteuid() != 0 or len(argv) != 6:
        die("usage (as root): make_input.py <repo> <commit> <spec-path> <environment> <run-id>")
    repo, commit, spec_path, environment, run_id = argv[1:]
    repo = os.path.realpath(repo)
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        die("commit must be the full 40-hex ID")
    if environment not in ("base", "golden") or not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", run_id):
        die("bad environment or run ID")
    if git(repo, "rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip() != commit:
        die("commit does not resolve to itself")
    seal = json.loads(run(["python3", EVIDENCE, "show-seal", environment]))
    if seal.get("state") != "accepted":
        die(f"seal {environment} is not accepted")
    tree = git(repo, "rev-parse", "--verify", f"{commit}^{{tree}}").decode().strip()
    entries = []
    for rec in git(repo, "ls-tree", "-r", "-z", "--full-tree", commit).split(b"\0"):
        if not rec:
            continue
        meta, path = rec.split(b"\t", 1)
        mode, _, oid = meta.decode().split()
        try:
            path = path.decode("utf-8")
        except UnicodeDecodeError:
            die(f"non-UTF-8 path {path!r}: Z0 decides")
        if mode not in ("100644", "100755") or not safe_relpath(path):
            die(f"unsupported entry {mode} {path!r}: Z0 decides")
        entries.append([mode, oid, path])
    spec = json.loads(git(repo, "show", f"{commit}:{spec_path}"))
    if set(spec) - SPEC_KEYS:
        die(f"unknown spec keys {sorted(set(spec) - SPEC_KEYS)}")
    spec_sha = hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    stage = tempfile.mkdtemp(prefix=f"theseus-in-{run_id}-")
    try:
        os.mkdir(os.path.join(stage, "in"))
        ref = f"refs/theseus-run/{run_id}"
        git(repo, "update-ref", ref, commit)
        try:
            git(repo, "bundle", "create", os.path.join(stage, "in", "in.bundle"), ref)
        finally:
            git(repo, "update-ref", "-d", ref)
        git(repo, "bundle", "verify", os.path.join(stage, "in", "in.bundle"))
        inp = {"run": run_id, "environment": environment, "commit": commit, "tree": tree, "spec_path": spec_path,
               "spec": spec, "spec_sha256": spec_sha, "entries": entries,
               "baseline_manifest_sha256": seal["manifest_sha256"], "parent_sha256": seal["parent_sha256"]}
        with open(os.path.join(stage, "in", "input.json"), "w") as f:
            json.dump(inp, f, indent=1, sort_keys=True)
        with open(os.path.join(stage, "in", "SHA256SUMS"), "w") as f:
            for name in ("in.bundle", "input.json"):
                f.write(f"{sha256_file(os.path.join(stage, 'in', name))}  {name}\n")
        if sorted(os.listdir(os.path.join(stage, "in"))) != ["SHA256SUMS", "in.bundle", "input.json"]:
            die("staging inventory differs")
        iso = os.path.join(stage, "input.iso")
        run(["xorriso", "-as", "mkisofs", "-V", "THESEUS_IN", "-R", "-J", "-o", iso, os.path.join(stage, "in")], env=GIT_ENV)
        iso_sha = sha256_file(iso)
        run(["python3", EVIDENCE, "open-run", run_id])
        for name, path in (("input.json", os.path.join(stage, "in", "input.json")), ("input.iso", iso)):
            with open(path, "rb") as f:
                run(["python3", EVIDENCE, "put", run_id, name], stdin=f.read())
        run(["python3", EVIDENCE, "log", run_id, "input-iso-sha256", iso_sha])
        run(["python3", EVIDENCE, "log", run_id, "authorised-commit", commit])
        dest = os.path.join(WINDOWS_RUNS, run_id)
        os.makedirs(dest, exist_ok=False)
        shutil.copyfile(iso, os.path.join(dest, "input.iso"))
        if sha256_file(os.path.join(dest, "input.iso")) != iso_sha:
            die("Windows copy of the ISO differs")
    finally:
        shutil.rmtree(stage)
    print(f"RUN {run_id} COMMIT {commit} TREE {tree} SPEC {spec_sha}")
    print(f"INPUT-ISO-SHA256 {iso_sha}")


if __name__ == "__main__":
    main(sys.argv)
