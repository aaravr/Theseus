"""008 §5: the policy snapshot and the strict gate list."""

import copy
import json
import os
from pathlib import Path

import pytest
from assurance import config, policy
from helpers import bare, commit

REAL_PUBLIC = Path(__file__).resolve().parents[2] / "policy" / "public"


def public_spec():
    return {path.name: path.read_bytes() for path in REAL_PUBLIC.iterdir() if path.is_file()}


def make_cfg(tmp_path, spec):
    repo = bare(tmp_path / "assurance.git")
    rev = commit(repo, spec)
    return config.Config(
        repo_url="file:///unused", state_dir=tmp_path, assurance_git_dir=repo,
        assurance_revision=rev, image_id="0" * 64, max_tree_bytes=1 << 26, max_tree_entries=1000,
    )


@pytest.fixture
def cfg(tmp_path):
    return make_cfg(tmp_path, {
        "policy": {"public": public_spec(), "private": {"canary.txt": b"CANARY-PRIVATE\n"}},
        "image": {"requirements.lock": b"pytest==0 --hash=sha256:00\n"},
    })


def test_snapshot_is_public_only_frozen_and_owned(cfg, tmp_path):
    dest = tmp_path / "policy"
    manifest = policy.snapshot(cfg, dest)
    names = sorted(entry.path for entry in manifest.entries)
    assert names == sorted(public_spec())
    for dirpath, dirnames, filenames in os.walk(dest):
        for full in [dirpath] + [os.path.join(dirpath, n) for n in filenames]:
            st = os.lstat(full)
            assert st.st_mode & 0o222 == 0 and st.st_uid == os.geteuid()
    assert not any(b"CANARY-PRIVATE" in (dest / n).read_bytes() for n in names)
    policy.load_gates(dest)


def test_pre_altered_snapshot_is_refused(cfg, tmp_path):
    dest = tmp_path / "policy"
    manifest = policy.snapshot(cfg, dest)
    target = dest / "gates.json"
    os.chmod(dest, 0o755)
    os.chmod(target, 0o644)
    target.write_text(target.read_text().replace('"deadline_seconds": 600', '"deadline_seconds": 3600'))
    os.chmod(target, 0o444)
    os.chmod(dest, 0o555)
    with pytest.raises(policy.PolicyRefused, match="differs"):
        policy.verify_snapshot(dest, manifest)


def test_write_bit_restored_is_refused(cfg, tmp_path):
    dest = tmp_path / "policy"
    manifest = policy.snapshot(cfg, dest)
    os.chmod(dest / "gates.json", 0o644)
    with pytest.raises(policy.PolicyRefused, match="write bit"):
        policy.verify_snapshot(dest, manifest)


def test_symlink_in_policy_is_refused(tmp_path):
    cfg = make_cfg(tmp_path, {"policy": {"public": {**public_spec(), "l": ("l", b"gates.json")}}})
    with pytest.raises(Exception, match="not allowed"):
        policy.snapshot(cfg, tmp_path / "policy")


def test_unknown_revision_is_refused(cfg, tmp_path):
    bad = config.Config(**{**cfg.__dict__, "assurance_revision": "1" * 40})
    with pytest.raises(policy.PolicyRefused):
        policy.snapshot(bad, tmp_path / "policy")


def test_missing_toolchain_lock_is_refused(tmp_path):
    cfg = make_cfg(tmp_path, {"policy": {"public": public_spec()}})
    with pytest.raises(policy.PolicyRefused):
        policy.toolchain_lock_digest(cfg)


GOOD = json.loads((REAL_PUBLIC / "gates.json").read_text())


def mutate(change):
    data = copy.deepcopy(GOOD)
    change(data)
    return data


@pytest.mark.parametrize("change", [
    lambda d: d.update(extra=1),
    lambda d: d.update(version=2),
    lambda d: d["limits"].update(deadline_seconds=0),
    lambda d: d["limits"].update(cpus=True),
    lambda d: d["limits"].pop("pids"),
    lambda d: d.update(gates=[]),
    lambda d: d["gates"].append(dict(d["gates"][0])),                 # duplicate name
    lambda d: d["gates"].append({"name": "sh", "kind": "shell"}),
    lambda d: d["gates"][0].update(test_roots=["../tests"]),
    lambda d: d["gates"][0].update(test_roots=[".git"]),
    lambda d: d["gates"][0].update(args=["--co"]),
    lambda d: d["gates"][1].update(select=["ALL; rm"]),
    lambda d: d["gates"][1].update(suffixes=["py"]),
])
def test_bad_gate_lists_are_refused(change):
    with pytest.raises(policy.GateConfigError):
        policy.parse_gates(mutate(change))


def test_real_policy_parses():
    parsed = policy.parse_gates(GOOD)
    assert [g.kind for g in parsed.gates] == ["pytest", "ruff", "secret_scan"]
