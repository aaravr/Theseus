"""008 W3: the path guard refuses /mnt/*; its reversal runs in a test build only."""

import json
import os

import pytest
from assurance import config, pathguard


def test_installed_guard_refuses_windows_paths():
    assert pathguard.GUARDED_PREFIXES == ("/mnt/",)
    for path in ("/mnt/f/workspace/policy/gates.json", "/mnt/c/Windows/System32/cmd.exe", "/mnt"):
        with pytest.raises(pathguard.PathGuardError):
            pathguard.refuse_guarded(path)




@pytest.fixture
def fake_mnt(tmp_path):
    root = tmp_path / "mnt-f"
    root.mkdir(mode=0o755)
    fixture = root / "gates.json"
    fixture.write_text('{"harmless": true}\n')
    fixture.chmod(0o644)
    return root, fixture


def test_denial_with_a_stand_in_for_mnt(monkeypatch, fake_mnt):
    root, fixture = fake_mnt
    monkeypatch.setattr(pathguard, "GUARDED_PREFIXES", ("/mnt/", f"{root}/"))
    with pytest.raises(pathguard.PathGuardError):
        pathguard.require_trusted_file(fixture)


def test_reversal_with_only_the_guard_relaxed(monkeypatch, fake_mnt):
    """Test build only: removing the guard is the one change that admits the fixture."""
    _, fixture = fake_mnt
    monkeypatch.setattr(pathguard, "GUARDED_PREFIXES", ())
    assert pathguard.require_trusted_file(fixture) == os.path.realpath(fixture)


def test_symlink_into_guarded_area_is_refused(tmp_path):
    link = tmp_path / "policy.json"
    os.symlink("/mnt/f/policy.json", link)
    with pytest.raises(pathguard.PathGuardError):
        pathguard.refuse_guarded(link)


def test_group_writable_file_is_refused(tmp_path):
    target = tmp_path / "runner.json"
    target.write_text("{}")
    target.chmod(0o664)
    with pytest.raises(pathguard.PathGuardError, match="writable"):
        pathguard.require_trusted_file(target)


@pytest.fixture
def fake_mnt_tree(tmp_path):
    """A harmless policy, configuration and executable under a stand-in for /mnt/f."""
    root = tmp_path / "mnt-f"
    (root / "state").mkdir(parents=True)
    (root / "assurance.git").mkdir()
    tool = root / "harmless-tool"
    tool.write_text("#!/bin/sh\nexit 0\n")
    tool.chmod(0o755)
    cfg = root / "runner.json"
    cfg.write_text(json.dumps({"repo_url": "file:///unused", "state_dir": str(root / "state"),
                               "assurance_git_dir": str(root / "assurance.git"),
                               "max_tree_bytes": 1000, "max_tree_entries": 10}))
    cfg.chmod(0o644)
    for d in (tmp_path, root, root / "state", root / "assurance.git"):
        d.chmod(0o755)
    return root, cfg


def test_config_and_executable_under_guarded_prefix_are_refused_and_admitted_when_relaxed(
        monkeypatch, fake_mnt_tree):
    """The real loading path (config.load, require_trusted_executable) on one
    fixture: refused with the stand-in guarded, admitted with only the guard
    relaxed (test build only)."""
    root, cfg = fake_mnt_tree
    monkeypatch.setattr(pathguard, "SAFE_PATH", str(root))
    monkeypatch.setattr(pathguard, "GUARDED_PREFIXES", ("/mnt/", f"{root}/"))
    with pytest.raises(pathguard.PathGuardError, match="is under"):
        config.load(cfg)
    with pytest.raises(pathguard.PathGuardError, match="is under"):
        pathguard.require_trusted_executable("harmless-tool")
    monkeypatch.setattr(pathguard, "GUARDED_PREFIXES", ())
    loaded = config.load(cfg)
    assert loaded.state_dir == root / "state"
    assert pathguard.require_trusted_executable("harmless-tool") == str(root / "harmless-tool")


def test_config_keeps_canonical_paths(tmp_path, fake_mnt_tree, monkeypatch):
    root, cfg = fake_mnt_tree
    monkeypatch.setattr(pathguard, "GUARDED_PREFIXES", ())
    alias = tmp_path / "alias"
    alias.symlink_to(root / "state")
    data = json.loads(cfg.read_text())
    data["state_dir"] = str(alias)
    cfg.write_text(json.dumps(data))
    assert config.load(cfg).state_dir == root / "state"
