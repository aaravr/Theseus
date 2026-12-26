"""008 §2.1-2.2: exact-SHA fetch from the configured URL only."""

import pytest
from assurance import gitenv, mirror
from helpers import bare, commit, git, set_ref


@pytest.fixture
def upstream(tmp_path):
    repo = bare(tmp_path / "upstream.git")
    base = commit(repo, {"a.txt": b"base\n"})
    head = commit(repo, {"a.txt": b"head\n"}, parents=[base])
    set_ref(repo, "refs/heads/develop", base)
    set_ref(repo, "refs/heads/feature/x", head)
    set_ref(repo, "refs/pull/7/head", head)
    return repo, base, head


def fetch(tmp_path, upstream, head_ref="refs/heads/feature/x", head=None, base=None):
    repo, base_sha, head_sha = upstream
    local = mirror.ensure(tmp_path / "mirror.git")
    return local, mirror.fetch_exact(local, f"file://{repo}", head_ref, head or head_sha,
                                     "refs/heads/develop", base or base_sha)


def test_exact_fetch_succeeds(tmp_path, upstream):
    _, base, head = upstream
    local, got = fetch(tmp_path, upstream)
    assert got == {"head": head, "base": base}
    assert git(local, "rev-parse", "refs/theseus/head") == head


def test_pull_request_refs_are_allowed(tmp_path, upstream):
    _, got = fetch(tmp_path, upstream, head_ref="refs/pull/7/head")
    assert got["head"] == upstream[2]


def test_stale_remote_is_refused(tmp_path, upstream):
    repo, _, head = upstream
    newer = commit(repo, {"a.txt": b"newer\n"}, parents=[head])  # intended, not yet pushed
    with pytest.raises(mirror.FetchRefused, match="stale or moved"):
        fetch(tmp_path, upstream, head=newer)


def test_moved_remote_is_refused(tmp_path, upstream):
    repo, _, head = upstream
    moved = commit(repo, {"a.txt": b"moved\n"}, parents=[head])
    set_ref(repo, "refs/heads/feature/x", moved)
    with pytest.raises(mirror.FetchRefused, match="stale or moved"):
        fetch(tmp_path, upstream, head=head)


def test_wrong_base_is_refused(tmp_path, upstream):
    with pytest.raises(mirror.FetchRefused):
        fetch(tmp_path, upstream, base=upstream[2])


def test_previous_fetch_does_not_satisfy_a_failed_one(tmp_path, upstream):
    repo = upstream[0]
    fetch(tmp_path, upstream)
    git(repo, "update-ref", "-d", "refs/heads/feature/x")
    with pytest.raises((mirror.FetchRefused, gitenv.GitError)):
        fetch(tmp_path, upstream)
    assert git(tmp_path / "mirror.git", "for-each-ref", "refs/theseus/head") == ""


def test_replacement_refs_are_not_fetched(tmp_path, upstream):
    repo, base, head = upstream
    git(repo, "replace", head, base)
    local, _ = fetch(tmp_path, upstream)
    assert git(local, "for-each-ref", "refs/replace/") == ""


@pytest.mark.parametrize("ref", [
    "HEAD", "refs/tags/v1", "refs/heads/../x", "refs/heads/a..b", "refs/heads/.hidden",
    "refs/heads/x.lock", "refs/heads/x/", "--upload-pack=touch", "refs/heads/a@{1}",
    "refs/pull/x/head", "refs/heads/a b",
])
def test_bad_refs_are_refused(ref):
    with pytest.raises(mirror.FetchRefused):
        mirror.check_ref(ref)


@pytest.mark.parametrize("sha", ["abc", "A" * 40, "g" * 40, "a" * 64, None])
def test_bad_shas_are_refused(sha):
    with pytest.raises(mirror.FetchRefused):
        mirror.check_sha(sha)
