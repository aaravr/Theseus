"""A disposable runner world for Podman tests: candidate, assurance revision,
install manifest and a gate image labelled for that revision.

A missing image or Podman fails the test; it never skips (008 §6: a skip
counts as nothing).
"""

import json
import os
import secrets
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import pytest
from assurance import config, container, install, materialise, mirror, pipeline, policy
from helpers import bare, commit, set_ref

DRAFT = Path(__file__).resolve().parents[1]
REAL_PUBLIC = DRAFT / "policy" / "public"
FAKE_LOCK = b"# fixture lock\n"
FIXTURE_BASE = "docker.io/library/python@sha256:" + "0" * 64
BRIEF = "brief.md"
LABELLED = {}  # (approved image, labels) -> fixture image ID; removed at session end


def image_id():
    image = os.environ.get("THESEUS_TEST_IMAGE_ID", "")
    if len(image) != 64:
        pytest.fail("THESEUS_TEST_IMAGE_ID must be the 64-hex ID of the approved gate image")
    found = container.podman_run("image", "inspect", "--format", "{{.Id}}", image)
    if found.returncode != 0 or found.stdout.decode().strip() != image:
        pytest.fail(f"image {image} is not present for this user")
    return image


def files_spec(root, skip=("__pycache__",)):
    """A directory as a helpers.tree spec. Modes follow the reviewed tree
    (gate.py and scripts 100755), not the checkout, whose bits /mnt cannot keep."""
    spec = {}
    for item in sorted(root.iterdir()):
        if item.name in skip:
            continue
        if item.is_dir():
            spec[item.name] = files_spec(item, skip)
        else:
            data = item.read_bytes()
            spec[item.name] = ("x", data) if item.suffix == ".sh" or item.name == "gate.py" else data
    return spec


def public_spec(extra=None):
    spec = files_spec(REAL_PUBLIC)
    spec.update(extra or {})
    return spec


def assurance_repo(root, public=None, private=None, lock=FAKE_LOCK):
    repo = bare(root / "assurance.git")
    rev = commit(repo, {
        "policy": {"public": public or public_spec(), "private": private or {"canary.txt": b"x\n"}},
        "image": {"Containerfile": (DRAFT / "image" / "Containerfile").read_bytes(), "requirements.lock": lock},
        "runner": files_spec(DRAFT / "runner"),
    })
    set_ref(repo, "refs/heads/main", rev)
    return repo, rev


def labelled_image(approved, labels):
    """The approved image with only the install labels added: same content,
    a new ID bound to the fixture revision. Built offline from the local image."""
    key = (approved, tuple(sorted(labels.items())))
    if key not in LABELLED:
        with tempfile.TemporaryDirectory() as context:
            Path(context, "Containerfile").write_text(f"FROM {approved}\n")
            args = ["build", "--pull-never", "--network=none", "--quiet", "-f",
                    f"{context}/Containerfile"]
            for label, value in sorted(labels.items()):
                args += ["--label", f"{label}={value}"]
            built = container.podman_run(*args, context, timeout=300)
        if built.returncode != 0:
            pytest.fail(f"labelling the gate image failed: {built.stderr.decode()}")
        LABELLED[key] = built.stdout.decode().strip().splitlines()[-1].removeprefix("sha256:")
    return LABELLED[key]


def remove_labelled_images():
    for image in LABELLED.values():
        container.podman_run("image", "rm", "--force", image)
    LABELLED.clear()


def installed_runner(root, repo, rev):
    """The runner copy that the manifest's runner_path names, from the revision."""
    dest = root / "runner-installed"
    materialise.materialise(repo, f"{rev}:runner", dest, 1 << 26, 10_000, allow_symlinks=False)
    return dest


def make_install(root, repo, rev, image=None, labels_from=None):
    """An install manifest for the fixture revision, and its labelled image.
    `labels_from` builds the labels from another manifest (a mismatch test)."""
    runner = installed_runner(root, repo, rev)
    draft = install.describe(repo, rev, "0" * 64, FIXTURE_BASE, str(runner))
    source = labels_from or draft
    labels = {label: getattr(source, key) for label, key in install.LABELS.items()}
    built = image or labelled_image(image_id(), labels)
    return install.Install(**{**{k: getattr(draft, k) for k in install.FIELDS}, "image_id": built})


@dataclass
class World:
    root: Path
    cfg: config.Config
    install: install.Install
    candidate_repo: Path
    head: str
    base: str
    revision: str

    def request(self, brief=BRIEF, head=None):
        return pipeline.Request("refs/heads/feature/x", head or self.head, "refs/heads/develop",
                                self.base, brief, no_brief=brief is None)

    def run(self, brief=BRIEF, **kw):
        return pipeline.run(self.cfg, self.install, self.request(brief), **kw)


def make_world(root, candidate_spec, public=None, private=None, image=None):
    """Upstream candidate repo + assurance repo + install + state dir, as the runner sees them."""
    root.mkdir(parents=True, exist_ok=True)
    upstream = bare(root / "upstream.git")
    base = commit(upstream, {"README.md": b"base\n"})
    head = commit(upstream, {BRIEF: b"fixture brief\n", **candidate_spec}, parents=[base])
    set_ref(upstream, "refs/heads/develop", base)
    set_ref(upstream, "refs/heads/feature/x", head)
    repo, rev = assurance_repo(root, public, private)
    state = root / "state"
    state.mkdir(mode=0o700)
    cfg = config.Config(repo_url=f"file://{upstream}", state_dir=state, assurance_git_dir=repo,
                        max_tree_bytes=1 << 26, max_tree_entries=10_000)
    return World(root, cfg, make_install(root, repo, rev, image), upstream, head, base, rev)


@dataclass
class Prepared:
    world: World
    mounts: container.Mounts
    source_manifest: materialise.Manifest
    policy_manifest: materialise.Manifest
    limits: policy.Limits
    image: str


def prepare(root, candidate_spec, public=None, private=None):
    """The production preparation path up to the first gate: fetch into the
    runner's mirror, materialise from it, freeze, and snapshot the policy."""
    world = make_world(root, candidate_spec, public, private)
    git_dir = mirror.ensure(world.cfg.state_dir / "mirror.git")
    mirror.fetch_exact(git_dir, world.cfg.repo_url, "refs/heads/feature/x", world.head,
                       "refs/heads/develop", world.base)
    source = root / "src"
    manifest = materialise.materialise(git_dir, f"{world.head}^{{tree}}", source, 1 << 26, 10_000)
    materialise.freeze(source)
    manifest_dir = root / "manifest"
    manifest_dir.mkdir(mode=0o700)
    (manifest_dir / "source.json").write_text(manifest.as_json())
    materialise.freeze(manifest_dir)
    policy_dir = root / "policy"
    policy_manifest = policy.snapshot(world.cfg, world.install, policy_dir)
    limits = policy.load_gates(policy_dir).limits
    mounts = container.Mounts(str(source), str(policy_dir), str(manifest_dir))
    return Prepared(world, mounts, manifest, policy_manifest, limits, world.install.image_id)


def gate_argv(prepared, command, limits=None, extra=(), replace=None, mounts=None):
    """A production gate argv. For a reversal only, `extra` inserts flags before
    the image, or `replace` swaps one flag: exactly one control is removed."""
    limits = limits or prepared.limits
    name = f"theseus-test-{secrets.token_hex(6)}"
    argv = container.run_argv(name, prepared.image, limits, mounts or prepared.mounts, command)
    if replace:
        (old, new), = replace.items()
        assert argv.count(old) == 1, old
        argv[argv.index(old)] = new
    at = argv.index(prepared.image)
    return name, argv[:at] + list(extra) + argv[at:]


def gate(prepared, command, limits=None, extra=(), replace=None, name="probe", mounts=None):
    limits = limits or prepared.limits
    _, argv = gate_argv(prepared, command, limits, extra, replace, mounts)
    return container.run_gate(name, argv, limits, prepared.image)


def gone(container_name):
    return container.podman_run("container", "exists", container_name).returncode == 1


def host_processes_with(marker):
    """Host PIDs whose command line contains `marker`. A process that exits
    while being read is skipped; any other read failure fails the test."""
    found = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == os.getpid():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as handle:
                cmdline = handle.read()
            with open(f"/proc/{pid}/stat", "rb") as handle:
                stat = handle.read()
        except (FileNotFoundError, ProcessLookupError):
            continue
        if marker.encode() in cmdline:
            fields = stat[stat.rindex(b")") + 2:].split()
            found.append({"pid": int(pid), "ppid": int(fields[1]), "sid": int(fields[3])})
    return found


def require_clean(result):
    """A probe counts only if it completed: launched, exit 0, on time, within
    the output bound, read to EOF, and its container removed."""
    problems = []
    if not result.launched:
        problems.append("not launched")
    if result.exit_code != 0:
        problems.append(f"exit {result.exit_code}")
    if result.timed_out or result.overflow or result.error or not result.removed:
        problems.append(f"timed_out={result.timed_out} overflow={result.overflow} "
                        f"removed={result.removed} error={result.error}")
    if problems:
        pytest.fail(f"probe did not complete cleanly: {problems}; output {result.output[-500:]!r}")


def probe_output(result, keys):
    """The JSON report of a cleanly completed probe, with exactly `keys`."""
    require_clean(result)
    return probe_json(result.output, keys)


def probe_json(data, keys):
    lines = [line for line in data.decode("utf-8", "replace").splitlines() if line.strip()]
    if len(lines) != 1:
        pytest.fail(f"probe must print exactly one report line: {data[-500:]!r}")
    report = json.loads(lines[0])
    if set(report) != set(keys):
        pytest.fail(f"probe report keys {sorted(report)}, expected {sorted(keys)}")
    return report


def podman(*args, check=True, timeout=120):
    result = container.podman_run(*args, timeout=timeout)
    if check and result.returncode != 0:
        raise AssertionError(f"podman {' '.join(args)}: {result.stderr.decode()}")
    return result.stdout.decode().strip()


def run_plain(argv, **kw):
    return subprocess.run(argv, env=container.client_env(), cwd="/", capture_output=True, check=False, **kw)
