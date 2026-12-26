"""008 §1, §5, INV-13: the install manifest binds what is installed to the
approved revision. Image checks use a recorded `podman image inspect` reply;
the real image is checked in tests/integration."""

import json
import os
import subprocess

import pytest
from assurance import install, materialise
from helpers import blob, git
from world import FIXTURE_BASE, assurance_repo, installed_runner

IMAGE = "a" * 64


@pytest.fixture
def setup(tmp_path):
    repo, rev = assurance_repo(tmp_path)
    runner = installed_runner(tmp_path, repo, rev)
    manifest = install.describe(repo, rev, IMAGE, FIXTURE_BASE, str(runner))
    return repo, rev, runner, manifest


def inspect_reply(manifest, **labels_override):
    labels = {label: getattr(manifest, key) for label, key in install.LABELS.items()}
    labels.update(labels_override)
    body = json.dumps([{"Id": manifest.image_id, "Config": {"Labels": labels}}]).encode()

    def podman_run(*args):
        assert args == ("image", "inspect", manifest.image_id), args
        return subprocess.CompletedProcess(args, 0, body, b"")
    return podman_run


def test_matching_installation_verifies(setup):
    repo, _, _, manifest = setup
    install.verify(manifest, repo, inspect_reply(manifest))


def test_describe_records_the_revision_objects(setup):
    repo, rev, _, manifest = setup
    assert manifest.runner_tree == git(repo, "rev-parse", f"{rev}:runner")
    assert manifest.policy_tree == git(repo, "rev-parse", f"{rev}:policy/public")
    assert manifest.lock_blob == git(repo, "rev-parse", f"{rev}:image/requirements.lock")
    assert manifest.containerfile_blob == git(repo, "rev-parse", f"{rev}:image/Containerfile")


@pytest.mark.parametrize("field", ["runner_tree", "policy_tree", "containerfile_blob", "lock_blob"])
def test_manifest_disagreeing_with_the_revision_is_refused(setup, field):
    repo, _, _, manifest = setup
    other = install.Install(**{**{k: getattr(manifest, k) for k in install.FIELDS},
                               field: blob(repo, b"something else\n")})
    with pytest.raises(install.InstallRefused, match=f"{field}: manifest"):
        install.verify(other, repo, inspect_reply(other))


def test_changed_runner_byte_is_refused(setup):
    repo, _, runner, manifest = setup
    with open(os.path.join(runner, "assurance", "verdict.py"), "ab") as handle:
        handle.write(b"#")
    with pytest.raises(install.InstallRefused, match="installed runner differs"):
        install.verify(manifest, repo, inspect_reply(manifest))


def test_extra_runner_file_is_refused(setup):
    repo, _, runner, manifest = setup
    (runner / "assurance" / "extra.py").write_text("")
    with pytest.raises(install.InstallRefused, match="installed runner differs"):
        install.verify(manifest, repo, inspect_reply(manifest))


@pytest.mark.parametrize("label", sorted(install.LABELS))
def test_image_label_mismatch_is_refused(setup, label):
    repo, _, _, manifest = setup
    with pytest.raises(install.InstallRefused, match=f"image label {label}"):
        install.verify(manifest, repo, inspect_reply(manifest, **{label: "stale"}))


def test_absent_image_is_refused(setup):
    repo, _, _, manifest = setup
    with pytest.raises(install.InstallRefused, match="not present"):
        install.verify(manifest, repo, lambda *a: subprocess.CompletedProcess(a, 125, b"", b"no image"))


@pytest.mark.parametrize("change", [
    lambda d: d.pop("lock_blob"),
    lambda d: d.update(extra=1),
    lambda d: d.update(version=2),
    lambda d: d.update(image_id="sha256:" + "a" * 64),
    lambda d: d.update(base_image="docker.io/library/python:3.12"),
    lambda d: d.update(runner_path="relative/path"),
    lambda d: d.update(assurance_revision="main"),
])
def test_malformed_manifests_are_refused(setup, change):
    manifest = setup[3]
    data = {k: getattr(manifest, k) for k in install.FIELDS}
    change(data)
    with pytest.raises(install.InstallRefused):
        install.parse(data)


def test_manifest_not_owned_by_root_is_refused(setup, tmp_path):
    """Run as an ordinary user, a 0444 file of ours must be refused. The
    root-owned positive control is Z0's installation check (README)."""
    manifest = setup[3]
    path = tmp_path / "install.json"
    path.write_text(json.dumps({k: getattr(manifest, k) for k in install.FIELDS}))
    os.chmod(path, 0o444)
    with pytest.raises(install.InstallRefused, match="owned by root"):
        install.load(path)
    assert install.load(path, require_root=False) == manifest  # the same file parses


def test_digest_changes_with_every_field(setup):
    manifest = setup[3]
    for key in install.FIELDS:
        if key == "version":
            continue
        value = getattr(manifest, key)
        changed = install.Install(**{**{k: getattr(manifest, k) for k in install.FIELDS},
                                     key: value[:-1] + ("b" if value[-1] != "b" else "c")})
        assert changed.digest() != manifest.digest(), key


def test_runner_tree_listing_matches_materialise(setup):
    repo, _, runner, manifest = setup
    assert install.runner_files_problems(repo, manifest.runner_tree, str(runner)) == []
    materialise.thaw_and_remove(runner)
    assert install.runner_files_problems(repo, manifest.runner_tree, str(runner))
