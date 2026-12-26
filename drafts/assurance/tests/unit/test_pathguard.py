"""008 W3: the path guard refuses /mnt/*; its reversal runs in a test build only."""

import os

import pytest
from assurance import pathguard


def test_installed_guard_refuses_windows_paths():
    assert pathguard.GUARDED_PREFIXES == ("/mnt/",)
    for path in ("/mnt/f/workspace/policy/gates.json", "/mnt/c/Windows/System32/cmd.exe", "/mnt"):
        with pytest.raises(pathguard.PathGuardError):
            pathguard.refuse_guarded(path)


def test_executable_on_windows_path_is_refused(monkeypatch):
    monkeypatch.setattr(pathguard, "SAFE_PATH", "/mnt/c/Windows/System32")
    with pytest.raises(pathguard.PathGuardError):
        pathguard.require_trusted_executable("cmd.exe")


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
