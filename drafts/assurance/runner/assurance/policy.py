"""The policy snapshot every gate sees, and the gate list it defines (008 §5).

The snapshot is `policy/public/` of the approved assurance revision,
materialised by the same raw-tree method as the candidate, with no symlinks,
verified against that revision's manifest, owned by the runner's user and
left with no write bits. It is bind-mounted read-only into every gate.
"""

import json
import os
import re
import stat
from dataclasses import dataclass

from . import gitenv, materialise

PUBLIC = "policy/public"
GATES_FILE = "gates.json"
TOOLCHAIN_LOCK = "image/requirements.lock"
KINDS = {"pytest", "ruff", "secret_scan"}
NAME = re.compile(r"^[a-z][a-z0-9-]{0,31}$")
RULE = re.compile(r"^[A-Z]{1,4}[0-9]{0,4}$")
SUFFIX = re.compile(r"^\.[a-z0-9]{1,8}$")


class PolicyRefused(Exception):
    pass


class GateConfigError(Exception):
    pass


@dataclass(frozen=True)
class Limits:
    deadline_seconds: int
    output_bytes: int
    pids: int
    memory_mb: int
    cpus: float
    tmpfs_mb: int


@dataclass(frozen=True)
class Gate:
    name: str
    kind: str
    test_roots: tuple = ()
    select: tuple = ()
    suffixes: tuple = ()


@dataclass(frozen=True)
class Policy:
    gates: tuple
    limits: Limits


def approved_tree(cfg):
    rev = cfg.assurance_revision
    try:
        commit = gitenv.rev_parse(cfg.assurance_git_dir, f"{rev}^{{commit}}")
    except gitenv.GitError as error:
        raise PolicyRefused(f"approved revision {rev} is not in the assurance repository") from error
    if commit != rev:
        raise PolicyRefused(f"approved revision resolves to {commit}, not {rev}")
    try:
        tree = gitenv.rev_parse(cfg.assurance_git_dir, f"{rev}:{PUBLIC}")
    except gitenv.GitError as error:
        raise PolicyRefused(f"{PUBLIC} is missing from {rev}") from error
    if gitenv.object_type(cfg.assurance_git_dir, tree) != "tree":
        raise PolicyRefused(f"{PUBLIC} is not a directory in {rev}")
    return tree


def toolchain_lock_digest(cfg):
    spec = f"{cfg.assurance_revision}:{TOOLCHAIN_LOCK}"
    try:
        oid = gitenv.rev_parse(cfg.assurance_git_dir, spec)
    except gitenv.GitError as error:
        raise PolicyRefused(f"{TOOLCHAIN_LOCK} is missing from the approved revision") from error
    if gitenv.object_type(cfg.assurance_git_dir, oid) != "blob":
        raise PolicyRefused(f"{TOOLCHAIN_LOCK} is not a file")
    return oid


def _mount_points():
    points = set()
    with open("/proc/self/mountinfo", encoding="utf-8", errors="replace") as handle:
        for line in handle:
            fields = line.split()
            if len(fields) > 4:
                points.add(fields[4].replace("\\040", " "))
    return points


def _check_state(dest):
    real = os.path.realpath(dest)
    for point in _mount_points():
        if point == real or point.startswith(real + "/"):
            raise PolicyRefused(f"a mount exists at {point}")
    uid = os.geteuid()
    for dirpath, dirnames, filenames in os.walk(real, followlinks=False):
        for full in [dirpath] + [os.path.join(dirpath, n) for n in dirnames + filenames]:
            st = os.lstat(full)
            if stat.S_ISLNK(st.st_mode):
                raise PolicyRefused(f"symlink in policy snapshot: {full}")
            if st.st_uid != uid:
                raise PolicyRefused(f"{full} is not owned by the runner")
            if st.st_mode & 0o222:
                raise PolicyRefused(f"{full} has a write bit")


def snapshot(cfg, dest):
    tree = approved_tree(cfg)
    manifest = materialise.materialise(
        cfg.assurance_git_dir, tree, dest,
        cfg.max_tree_bytes, cfg.max_tree_entries, allow_symlinks=False,
    )
    materialise.freeze(dest)
    verify_snapshot(dest, manifest)
    return manifest


def verify_snapshot(dest, manifest):
    try:
        materialise.verify(dest, manifest)
    except materialise.ManifestMismatch as error:
        raise PolicyRefused(f"policy snapshot differs from the approved revision: {error}") from error
    _check_state(dest)


# ---- gates.json ----

def _exact_keys(obj, required, optional=(), where="policy"):
    if not isinstance(obj, dict):
        raise GateConfigError(f"{where} must be an object")
    keys = set(obj)
    missing = set(required) - keys
    extra = keys - set(required) - set(optional)
    if missing or extra:
        raise GateConfigError(f"{where}: missing {sorted(missing)}, unexpected {sorted(extra)}")


def _number(obj, key, low, high, integer=True):
    value = obj[key]
    ok_type = isinstance(value, int) if integer else isinstance(value, (int, float))
    if isinstance(value, bool) or not ok_type or not low <= value <= high:
        raise GateConfigError(f"limits.{key} must be in [{low}, {high}]")
    return value


def _strings(value, pattern, where):
    if not isinstance(value, list) or not value:
        raise GateConfigError(f"{where} must be a non-empty list")
    for item in value:
        if not isinstance(item, str) or (pattern and not pattern.match(item)):
            raise GateConfigError(f"{where}: {item!r} not allowed")
    return tuple(value)


def parse_gates(data):
    _exact_keys(data, ("version", "limits", "gates"))
    if data["version"] != 1:
        raise GateConfigError("unsupported policy version")
    raw = data["limits"]
    _exact_keys(raw, ("deadline_seconds", "output_bytes", "pids", "memory_mb", "cpus", "tmpfs_mb"),
                where="limits")
    limits = Limits(
        deadline_seconds=_number(raw, "deadline_seconds", 1, 3600),
        output_bytes=_number(raw, "output_bytes", 1024, 64 << 20),
        pids=_number(raw, "pids", 16, 4096),
        memory_mb=_number(raw, "memory_mb", 64, 16384),
        cpus=float(_number(raw, "cpus", 0.1, 16, integer=False)),
        tmpfs_mb=_number(raw, "tmpfs_mb", 16, 4096),
    )
    if not isinstance(data["gates"], list) or not data["gates"]:
        raise GateConfigError("gates must be a non-empty list")
    gates, names = [], set()
    for index, item in enumerate(data["gates"]):
        where = f"gates[{index}]"
        if not isinstance(item, dict) or item.get("kind") not in KINDS:
            raise GateConfigError(f"{where}: kind must be one of {sorted(KINDS)}")
        kind = item["kind"]
        if kind == "pytest":
            _exact_keys(item, ("name", "kind", "test_roots"), where=where)
            roots = _strings(item["test_roots"], None, f"{where}.test_roots")
            for root in roots:
                try:
                    materialise.check_path(root.encode("utf-8"))
                except materialise.TreeRefused as error:
                    raise GateConfigError(f"{where}.test_roots: {error}") from error
            gate = Gate(item["name"], kind, test_roots=roots)
        elif kind == "ruff":
            _exact_keys(item, ("name", "kind", "select", "suffixes"), where=where)
            gate = Gate(item["name"], kind,
                        select=_strings(item["select"], RULE, f"{where}.select"),
                        suffixes=_strings(item["suffixes"], SUFFIX, f"{where}.suffixes"))
        else:
            _exact_keys(item, ("name", "kind"), where=where)
            gate = Gate(item["name"], kind)
        if not isinstance(gate.name, str) or not NAME.match(gate.name) or gate.name in names:
            raise GateConfigError(f"{where}: name missing, invalid or duplicated")
        names.add(gate.name)
        gates.append(gate)
    return Policy(tuple(gates), limits)


def load_gates(dest):
    fd = os.open(os.path.join(dest, GATES_FILE), os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    with os.fdopen(fd, "rb") as handle:
        return parse_gates(json.load(handle))
