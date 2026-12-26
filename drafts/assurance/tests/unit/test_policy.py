"""008 §5: the policy snapshot and the strict gate list."""

import copy
import json
import os

import pytest
from assurance import config, gitenv, install, policy
from world import FIXTURE_BASE, REAL_PUBLIC, assurance_repo, public_spec


def make(tmp_path, public=None, private=None):
    repo, rev = assurance_repo(tmp_path, public, private)
    cfg = config.Config(repo_url="file:///unused", state_dir=tmp_path, assurance_git_dir=repo,
                        max_tree_bytes=1 << 26, max_tree_entries=1000)
    return cfg, install.describe(repo, rev, "0" * 64, FIXTURE_BASE, "/opt/theseus/runner")


@pytest.fixture
def world(tmp_path):
    return make(tmp_path, private={"canary.txt": b"CANARY-PRIVATE\n"})


def test_snapshot_is_public_only_frozen_and_owned(world, tmp_path):
    cfg, inst = world
    dest = tmp_path / "policy"
    manifest = policy.snapshot(cfg, inst, dest)
    names = sorted(entry.path for entry in manifest.entries)
    assert names == sorted(public_spec())
    for dirpath, dirnames, filenames in os.walk(dest):
        for full in [dirpath] + [os.path.join(dirpath, n) for n in filenames]:
            st = os.lstat(full)
            assert st.st_mode & 0o222 == 0 and st.st_uid == os.geteuid()
    assert not any(b"CANARY-PRIVATE" in (dest / n).read_bytes() for n in names)
    policy.load_gates(dest)


def test_pre_altered_snapshot_is_refused(world, tmp_path):
    cfg, inst = world
    dest = tmp_path / "policy"
    manifest = policy.snapshot(cfg, inst, dest)
    target = dest / "gates.json"
    os.chmod(dest, 0o755)
    os.chmod(target, 0o644)
    target.write_text(target.read_text().replace('"deadline_seconds": 600', '"deadline_seconds": 3600'))
    os.chmod(target, 0o444)
    os.chmod(dest, 0o555)
    with pytest.raises(policy.PolicyRefused, match="differs"):
        policy.verify_snapshot(dest, manifest)


def test_write_bit_restored_is_refused(world, tmp_path):
    cfg, inst = world
    dest = tmp_path / "policy"
    manifest = policy.snapshot(cfg, inst, dest)
    os.chmod(dest / "gates.json", 0o644)
    with pytest.raises(policy.PolicyRefused, match="write bit"):
        policy.verify_snapshot(dest, manifest)


def test_symlink_in_policy_is_refused(tmp_path):
    cfg, inst = make(tmp_path, public={**public_spec(), "l": ("l", b"gates.json")})
    with pytest.raises(Exception, match="not allowed"):
        policy.snapshot(cfg, inst, tmp_path / "policy")


def test_snapshot_uses_the_manifest_tree_not_a_default(world, tmp_path):
    cfg, inst = world
    other = install.Install(**{**{k: getattr(inst, k) for k in install.FIELDS}, "policy_tree": "1" * 40})
    with pytest.raises(gitenv.GitError):
        policy.snapshot(cfg, other, tmp_path / "policy")
    assert not (tmp_path / "policy").exists()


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
