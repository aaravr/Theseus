"""A disposable runner world for Podman tests: candidate, policy, image.

A missing image or Podman fails the test; it never skips (008 §6: a skip
counts as nothing).
"""

import json
import os
import secrets
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest
from assurance import config, container, materialise, policy
from helpers import bare, commit, set_ref

REAL_PUBLIC = Path(__file__).resolve().parents[1] / "policy" / "public"
FAKE_LOCK = b"# fixture lock\n"


def image_id():
    image = os.environ.get("THESEUS_TEST_IMAGE_ID", "")
    if len(image) != 64:
        pytest.fail("THESEUS_TEST_IMAGE_ID must be the 64-hex ID of the approved gate image")
    found = container.podman_run("image", "inspect", "--format", "{{.Id}}", image)
    if found.returncode != 0 or found.stdout.decode().strip() != image:
        pytest.fail(f"image {image} is not present for this user")
    return image


def public_spec(extra=None):
    spec = {p.name: p.read_bytes() for p in REAL_PUBLIC.iterdir() if p.is_file()}
    spec.update(extra or {})
    return spec


def assurance_repo(root, public=None, private=None):
    repo = bare(root / "assurance.git")
    rev = commit(repo, {
        "policy": {"public": public or public_spec(), "private": private or {"canary.txt": b"x\n"}},
        "image": {"requirements.lock": FAKE_LOCK},
    })
    set_ref(repo, "refs/heads/main", rev)
    return repo, rev


@dataclass
class World:
    root: Path
    cfg: config.Config
    candidate_repo: Path
    head: str
    base: str

    def run(self, **kw):
        from assurance import pipeline
        request = pipeline.Request("refs/heads/feature/x", self.head, "refs/heads/develop", self.base)
        return pipeline.run(self.cfg, request, **kw)


def make_world(root, candidate_spec, public=None, private=None):
    """Upstream candidate repo + assurance repo + state dir, as the runner sees them."""
    upstream = bare(root / "upstream.git")
    base = commit(upstream, {"README.md": b"base\n"})
    head = commit(upstream, candidate_spec, parents=[base])
    set_ref(upstream, "refs/heads/develop", base)
    set_ref(upstream, "refs/heads/feature/x", head)
    repo, rev = assurance_repo(root, public, private)
    state = root / "state"
    state.mkdir(mode=0o700)
    cfg = config.Config(
        repo_url=f"file://{upstream}", state_dir=state, assurance_git_dir=repo,
        assurance_revision=rev, image_id=image_id(), max_tree_bytes=1 << 26,
        max_tree_entries=10_000,
    )
    return World(root, cfg, upstream, head, base)


@dataclass
class Prepared:
    mounts: container.Mounts
    source_manifest: materialise.Manifest
    policy_manifest: materialise.Manifest
    limits: policy.Limits
    image: str


def prepare(root, candidate_spec, public=None, private=None):
    """Materialise a candidate and a policy snapshot, for gate-level tests."""
    world = make_world(root, candidate_spec, public, private)
    source = root / "src"
    manifest = materialise.materialise(world.candidate_repo, f"{world.head}^{{tree}}", source,
                                       1 << 26, 10_000)
    materialise.freeze(source)
    manifest_dir = root / "manifest"
    manifest_dir.mkdir(mode=0o700)
    (manifest_dir / "source.json").write_text(manifest.as_json())
    materialise.freeze(manifest_dir)
    policy_dir = root / "policy"
    policy_manifest = policy.snapshot(world.cfg, policy_dir)
    limits = policy.load_gates(policy_dir).limits
    mounts = container.Mounts(str(source), str(policy_dir), str(manifest_dir))
    return Prepared(mounts, manifest, policy_manifest, limits, world.cfg.image_id)


def gate_argv(prepared, command, limits=None, extra=(), replace=None):
    """A production gate argv. For a reversal only, `extra` inserts flags before
    the image, or `replace` swaps one flag: exactly one control is removed."""
    limits = limits or prepared.limits
    container_name = f"theseus-test-{secrets.token_hex(6)}"
    argv = container.run_argv(container_name, prepared.image, limits, prepared.mounts, command)
    if replace:
        (old, new), = replace.items()
        assert argv.count(old) == 1, old
        argv[argv.index(old)] = new
    at = argv.index(prepared.image)
    return container_name, argv[:at] + list(extra) + argv[at:]


def gate(prepared, command, limits=None, extra=(), replace=None, name="probe"):
    limits = limits or prepared.limits
    container_name, argv = gate_argv(prepared, command, limits, extra, replace)
    result = container.run_gate(name, argv, limits)
    result.container = container_name
    return result


def gone(container_name):
    return container.podman_run("container", "exists", container_name).returncode == 1


def host_processes_with(marker):
    found = []
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as handle:
                if marker.encode() in handle.read():
                    found.append(int(pid))
        except OSError:
            continue
    return [pid for pid in found if pid != os.getpid()]


def probe_output(result):
    """The last stdout line of a probe (a GateResult or raw bytes) is its JSON report."""
    data = result if isinstance(result, bytes) else result.output
    lines = [line for line in data.decode("utf-8", "replace").splitlines() if line.strip()]
    if not lines:
        pytest.fail(f"probe produced no output: {data[-500:]!r}")
    return json.loads(lines[-1])


def podman(*args, check=True, timeout=120):
    result = container.podman_run(*args, timeout=timeout)
    if check and result.returncode != 0:
        raise AssertionError(f"podman {' '.join(args)}: {result.stderr.decode()}")
    return result.stdout.decode().strip()


def run_plain(argv, **kw):
    return subprocess.run(argv, env=container.client_env(), cwd="/", capture_output=True, check=False, **kw)
