"""008 §2.3-2.5: raw-tree materialisation, refusals and manifest checks."""

import os
import subprocess
import unicodedata

import pytest
from assurance import materialise as m
from helpers import bare, blob, commit, flatten, git, read_tree

BIG = 1 << 30


@pytest.fixture
def repo(tmp_path):
    return bare(tmp_path / "repo.git")


def write(repo, spec, dest, **kw):
    sha = commit(repo, spec)
    return m.materialise(repo, f"{sha}^{{tree}}", dest, kw.pop("max_bytes", BIG),
                         kw.pop("max_entries", 10_000), **kw)


ORDINARY = {
    ".gitignore": b"ignored.txt\n",
    ".env.example": b"NAME=value\n",
    ".github": {"workflows": {"ci.yml": b"on: push\n"}},
    "ignored.txt": b"present anyway\n",
    "run.sh": ("x", b"#!/bin/sh\necho hi\n"),
    "pkg": {"__init__.py": b"", "mod.py": b"VALUE = 1\n", "link.py": ("l", b"mod.py")},
    "up": ("l", b"pkg/../run.sh"),
}


def test_ordinary_tree_round_trips_exactly(repo, tmp_path):
    dest = tmp_path / "out"
    manifest = write(repo, ORDINARY, dest)
    assert read_tree(dest) == flatten(ORDINARY)
    assert len(manifest.entries) == len(flatten(ORDINARY))
    m.verify(dest, manifest)


def test_export_attributes_have_no_effect(repo, tmp_path):
    spec = {
        ".gitattributes": b"secret.txt export-ignore\nversion.txt export-subst\n* text eol=crlf\n",
        "secret.txt": b"still here\n",
        "version.txt": b"$Format:%H$\n",
    }
    dest = tmp_path / "out"
    write(repo, spec, dest)
    assert read_tree(dest) == flatten(spec)


def test_replacement_objects_are_ignored(repo, tmp_path):
    sha = commit(repo, {"file.txt": b"original\n"})
    original = git(repo, "rev-parse", f"{sha}:file.txt")
    forged = blob(repo, b"forged\n")
    git(repo, "replace", original, forged)
    assert git(repo, "for-each-ref", "refs/replace/")  # the replacement exists
    dest = tmp_path / "out"
    m.materialise(repo, f"{sha}^{{tree}}", dest, BIG, 100)
    assert (dest / "file.txt").read_bytes() == b"original\n"


REFUSED_TREES = {
    "gitlink": {"sub": ("g", "1" * 40)},
    "absolute symlink": {"abs": ("l", b"/etc/passwd")},
    "escaping symlink": {"esc": ("l", b"../outside")},
    "nested escaping symlink": {"a": {"esc": ("l", b"../../outside")}},
    "chain escape through a dir link": {"d": ("l", b"sub"), "sub": {"x": b""},
                                        "e": ("l", b"d/../..")},
    "symlink loop": {"a": ("l", b"b"), "b": ("l", b"a/x")},
    "case collision": {"README": b"1", "readme": b"2"},
    "case collision on a directory": {"Docs": {"a": b""}, "docs": {"b": b""}},
    "normalisation collision": {unicodedata.normalize("NFC", "caf\u00e9"): b"1",
                                unicodedata.normalize("NFD", "caf\u00e9"): b"2"},
    ".git directory": {".git": {"config": b"[core]\n"}},
    ".GIT directory": {".GIT": {"hooks": {"post-checkout": ("x", b"#!/bin/sh\n")}}},
    "dot-dot component": {"..": {"x": b""}},
    "non-UTF-8 name": {b"bad\xff": b""},
}


@pytest.mark.parametrize("case", sorted(REFUSED_TREES))
def test_unsafe_trees_are_refused_before_writing(repo, tmp_path, case):
    dest = tmp_path / "out"
    try:
        sha = commit(repo, REFUSED_TREES[case])
    except subprocess.CalledProcessError as error:  # git refused to build it: a fixture bug
        pytest.fail(f"fixture for {case!r} could not be built: {error.stderr!r}")
    with pytest.raises(m.TreeRefused):
        m.materialise(repo, f"{sha}^{{tree}}", dest, BIG, 100)
    assert not dest.exists()


def test_size_bound(repo, tmp_path):
    with pytest.raises(m.TreeRefused, match="bytes exceed"):
        write(repo, {"a": b"x" * 100}, tmp_path / "out", max_bytes=99)
    assert not (tmp_path / "out").exists()


def test_entry_bound(repo, tmp_path):
    with pytest.raises(m.TreeRefused, match="entries exceed"):
        write(repo, {"a": b"", "b": b"", "c": b""}, tmp_path / "out", max_entries=2)


def test_symlinks_refused_where_not_allowed(repo, tmp_path):
    with pytest.raises(m.TreeRefused, match="not allowed"):
        write(repo, {"a": b"", "l": ("l", b"a")}, tmp_path / "out", allow_symlinks=False)


def test_existing_destination_is_refused(repo, tmp_path):
    dest = tmp_path / "out"
    dest.mkdir()
    with pytest.raises(FileExistsError):
        write(repo, {"a": b""}, dest)


@pytest.mark.parametrize("raw", [b"a//b", b"./a", b"a/./b", b"", b"..", b"a/../b", b"x/.git", b".Git/x", b".git."])
def test_path_check_unit(raw):
    with pytest.raises(m.TreeRefused):
        m.check_path(raw)


def test_parse_refuses_truncated_and_odd_modes():
    with pytest.raises(m.TreeRefused):
        m.parse_ls_tree(b"100644 blob " + b"a" * 40 + b" 1\tx")  # no terminator
    with pytest.raises(m.TreeRefused):
        m.parse_ls_tree(b"100664 blob " + b"a" * 40 + b" 1\tx\0")


def test_file_and_directory_conflict_unit():
    with pytest.raises(m.TreeRefused):
        m.check_collisions(["a", "a/b"])


@pytest.fixture
def tree_and_manifest(repo, tmp_path):
    dest = tmp_path / "out"
    manifest = write(repo, ORDINARY, dest)
    return dest, manifest


def test_verify_detects_a_changed_byte(tree_and_manifest):
    dest, manifest = tree_and_manifest
    (dest / "pkg" / "mod.py").write_bytes(b"VALUE = 2\n")
    with pytest.raises(m.ManifestMismatch):
        m.verify(dest, manifest)


def test_verify_detects_an_added_file(tree_and_manifest):
    dest, manifest = tree_and_manifest
    (dest / "new.txt").write_bytes(b"")
    with pytest.raises(m.ManifestMismatch):
        m.verify(dest, manifest)


def test_verify_detects_a_removed_file(tree_and_manifest):
    dest, manifest = tree_and_manifest
    (dest / ".env.example").unlink()
    with pytest.raises(m.ManifestMismatch):
        m.verify(dest, manifest)


def test_verify_detects_a_mode_change(tree_and_manifest):
    dest, manifest = tree_and_manifest
    os.chmod(dest / "run.sh", 0o644)
    with pytest.raises(m.ManifestMismatch):
        m.verify(dest, manifest)


def test_verify_detects_a_retargeted_link(tree_and_manifest):
    dest, manifest = tree_and_manifest
    (dest / "pkg" / "link.py").unlink()
    os.symlink("__init__.py", dest / "pkg" / "link.py")
    with pytest.raises(m.ManifestMismatch):
        m.verify(dest, manifest)


def test_verify_detects_an_empty_directory(tree_and_manifest):
    dest, manifest = tree_and_manifest
    (dest / "extra").mkdir()
    with pytest.raises(m.ManifestMismatch):
        m.verify(dest, manifest)


def test_freeze_removes_write_bits_and_thaw_removes(tree_and_manifest):
    dest, manifest = tree_and_manifest
    m.freeze(dest)
    for dirpath, dirnames, filenames in os.walk(dest):
        for name in [dirpath] + [os.path.join(dirpath, n) for n in dirnames + filenames]:
            if not os.path.islink(name):
                assert os.lstat(name).st_mode & 0o222 == 0, name
    m.verify(dest, manifest)
    m.thaw_and_remove(dest)
    assert not dest.exists()
