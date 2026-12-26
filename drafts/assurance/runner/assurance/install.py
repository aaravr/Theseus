"""The protected installation manifest (008 §1, §5; INV-13).

Z0 creates /etc/theseus/install.json during the human-approved installation
(README, "Install"), root-owned and mode 0444. It binds the approved
assurance revision to what is actually installed: the runner's files, the
policy tree, the Containerfile and lock, the base image and the built image.

`describe()` only computes values for Z0 to compare against independently
known ones (the reviewed revision, the build's image ID). It is not proof of
trust by itself. `verify()` refuses any mismatch before a gate launches.
"""

import hashlib
import json
import os
import re
import stat
from dataclasses import dataclass

from . import gitenv, materialise, pathguard

MANIFEST_PATH = "/etc/theseus/install.json"
SHA1 = re.compile(r"^[0-9a-f]{40}$")
IMAGE_ID = re.compile(r"^[0-9a-f]{64}$")
BASE = re.compile(r"^[a-z0-9][a-z0-9./_-]*@sha256:[0-9a-f]{64}$")
FIELDS = ("version", "assurance_revision", "runner_tree", "policy_tree", "containerfile_blob",
          "lock_blob", "base_image", "image_id", "runner_path")
LABELS = {
    "theseus.revision": "assurance_revision",
    "theseus.containerfile": "containerfile_blob",
    "theseus.lock": "lock_blob",
    "theseus.base": "base_image",
}


class InstallRefused(Exception):
    pass


@dataclass(frozen=True)
class Install:
    version: int
    assurance_revision: str
    runner_tree: str
    policy_tree: str
    containerfile_blob: str
    lock_blob: str
    base_image: str
    image_id: str
    runner_path: str

    def digest(self):
        body = json.dumps({k: getattr(self, k) for k in FIELDS}, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(body.encode()).hexdigest()


def parse(data):
    if not isinstance(data, dict) or set(data) != set(FIELDS) or data["version"] != 1:
        raise InstallRefused(f"install manifest must have exactly {list(FIELDS)}, version 1")
    for key in ("assurance_revision", "runner_tree", "policy_tree", "containerfile_blob", "lock_blob"):
        if not isinstance(data[key], str) or not SHA1.match(data[key]):
            raise InstallRefused(f"{key} must be a full object ID")
    if not isinstance(data["image_id"], str) or not IMAGE_ID.match(data["image_id"]):
        raise InstallRefused("image_id must be 64 hex")
    if not isinstance(data["base_image"], str) or not BASE.match(data["base_image"]):
        raise InstallRefused("base_image must be pinned by @sha256 digest")
    if not isinstance(data["runner_path"], str) or not data["runner_path"].startswith("/"):
        raise InstallRefused("runner_path must be absolute")
    return Install(**data)


def load(path=MANIFEST_PATH, require_root=True):
    real = pathguard.require_trusted_file(path)
    st = os.stat(real)
    if require_root and (st.st_uid != 0 or stat.S_IMODE(st.st_mode) != 0o444):
        raise InstallRefused(f"{real} must be owned by root with mode 0444")
    with open(real, "rb") as handle:
        return parse(json.load(handle))


def _object(git_dir, spec, kind):
    try:
        oid = gitenv.rev_parse(git_dir, spec)
    except gitenv.GitError as error:
        raise InstallRefused(f"{spec} is missing from the assurance repository") from error
    if gitenv.object_type(git_dir, oid) != kind:
        raise InstallRefused(f"{spec} is not a {kind}")
    return oid


def recorded_objects(git_dir, revision):
    """The object IDs the approved revision itself defines."""
    commit = _object(git_dir, f"{revision}^{{commit}}", "commit")
    if commit != revision:
        raise InstallRefused(f"{revision} resolves to {commit}")
    return {
        "runner_tree": _object(git_dir, f"{revision}:runner", "tree"),
        "policy_tree": _object(git_dir, f"{revision}:policy/public", "tree"),
        "containerfile_blob": _object(git_dir, f"{revision}:image/Containerfile", "blob"),
        "lock_blob": _object(git_dir, f"{revision}:image/requirements.lock", "blob"),
    }


def runner_files_problems(git_dir, runner_tree, runner_path):
    """Compare the installed runner's bytes with the approved runner tree."""
    listing = gitenv.run(git_dir, "ls-tree", "-r", "-z", "-l", "--full-tree", runner_tree,
                         limit=10_000 * materialise.LISTING_BYTES_PER_ENTRY)
    expected = materialise.Manifest(tuple(sorted(materialise.parse_ls_tree(listing, 10_000),
                                                 key=lambda e: e.path)))
    try:
        materialise.verify(runner_path, expected)
    except (materialise.ManifestMismatch, OSError) as error:
        return [f"installed runner differs from the approved revision: {error}"]
    return []


def image_problems(podman_run, install):
    result = podman_run("image", "inspect", install.image_id)
    if result.returncode != 0:
        return [f"image {install.image_id} is not present"]
    data = json.loads(result.stdout)
    info = data[0] if isinstance(data, list) and data else {}
    problems = []
    if info.get("Id") != install.image_id:
        problems.append(f"image ID is {info.get('Id')!r}")
    labels = (info.get("Config") or {}).get("Labels") or info.get("Labels") or {}
    for label, key in LABELS.items():
        if labels.get(label) != getattr(install, key):
            problems.append(f"image label {label} is {labels.get(label)!r}, expected {getattr(install, key)!r}")
    return problems


def verify(install, git_dir, podman_run, runner_path=None):
    """Refuse unless the revision's objects, the installed runner and the image
    all match the manifest. Returns nothing; raises InstallRefused."""
    problems = []
    for key, oid in recorded_objects(git_dir, install.assurance_revision).items():
        if getattr(install, key) != oid:
            problems.append(f"{key}: manifest {getattr(install, key)}, revision {oid}")
    problems += runner_files_problems(git_dir, install.runner_tree, runner_path or install.runner_path)
    problems += image_problems(podman_run, install)
    if problems:
        raise InstallRefused("; ".join(problems))


def describe(git_dir, revision, image_id, base_image, runner_path):
    """Values for Z0 to check, then write as the manifest. Not proof by itself."""
    data = {"version": 1, "assurance_revision": revision, "base_image": base_image,
            "image_id": image_id, "runner_path": runner_path,
            **recorded_objects(git_dir, revision)}
    return parse(data)
