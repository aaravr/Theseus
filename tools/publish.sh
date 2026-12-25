#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p runs
exec 9>runs/publish.lock
flock -n 9 || exit 0
exec >>runs/publish.log 2>&1
log() { echo "$(date -Is) $*"; }
stop() { log "$*"; exit 1; }

alert() {
    log "$1" | tee -a runs/alerts.log
    sh tools/notify.sh "$1"
}

git fetch -q --no-tags origin || stop "fetch failed"
publish_feature() (
    branch=$1
    sha=$(git rev-parse "refs/heads/$branch")
    git merge-base --is-ancestor "$sha" refs/remotes/origin/develop && exit 0
    remote_ref="refs/remotes/origin/$branch"
    if git show-ref --verify --quiet "$remote_ref"; then
        git merge-base --is-ancestor "$remote_ref" "$sha" || stop "diverged $branch"
    fi
    if [ "$(git rev-parse -q --verify "$remote_ref" || true)" != "$sha" ]; then
        git push -q origin "$sha:refs/heads/$branch"
    fi

    brief="docs/increments/${branch#feature/}.md"
    if ! git cat-file -e "$sha:$brief" 2>/dev/null; then
        number=${branch#feature/}
        brief=$(git ls-tree -r --name-only "$sha" docs/increments | grep -E "^docs/increments/${number%%-*}-[^/]+[.]md$")
    fi
    pr=$(gh pr list --head "$branch" --base develop --state open --json number --jq '.[0].number // empty')
    if [ -z "$pr" ]; then
        title=$(git show "$sha:$brief" | sed -n '/^# /{s/^# //p;q;}')
        [ -n "$title" ] || stop "missing title for $branch"
        url=$(gh repo view --json url --jq .url)
        pr=$(gh pr create --base develop --head "$branch" --title "$title" \
            --body "[Increment brief]($url/blob/$sha/$brief)")
        [ -n "$pr" ] || stop "missing PR URL for $branch"
    fi

    reviewer=$(git log -1 --format='%(trailers:key=Reviewed-By,valueonly)' "$sha")
    case "$reviewer" in
        codex|gemini|claude|qwen-local) ;;
        *) log "waiting for review of $branch"; exit 0 ;;
    esac
    parent=$(git rev-parse "$sha^")
    [ "$(git show -s --format=%P "$sha")" = "$parent" ] || stop "invalid review parents"
    commits=$(git rev-list "refs/remotes/origin/develop..$parent")
    [ -n "$commits" ] || stop "missing coder on $branch"
    for commit in $commits; do
        coder=$(git log -1 --format='%(trailers:key=Coded-By,valueonly)' "$commit")
        case "$coder" in
            "$reviewer") log "refused self-review on $branch"; exit 0 ;;
            codex|gemini|claude|qwen-local) ;;
            *) stop "missing or unknown coder on $branch" ;;
        esac
    done

    increment=${branch#feature/}
    round=$(git show "$sha:$brief" | sed -n '2,/^---$/s/^round: //p')
    [[ $round =~ ^[1-9][0-9]*$ ]] || stop "invalid review round for $branch"
    review="docs/reviews/${increment%%-*}-round$round-$reviewer.md"
    if ! verdict=$(git show "$sha:$review" | tail -n 1) || [ "$verdict" != "VERDICT: GO" ]; then
        log "waiting for GO in $review"
        exit 0
    fi

    python3 tools/review.py "$parent" "$sha" "$brief" "$review" || stop "invalid review on $branch"

    # Creation returns a URL, while subsequent listings return the PR number.
    failed="runs/failed-${pr##*/}-$sha"
    [ ! -f "$failed" ] || exit 0

    tmp=$(mktemp -d)
    trap 'git worktree remove --force "$tmp/check" || true; rmdir "$tmp"' EXIT
    git worktree add -q --detach "$tmp/check" "$sha"
    result=failed
    if python3 tools/gate.py "$tmp/check"; then result=passed; fi
    log "check $result $sha"
    gh pr comment "$pr" --body "make check $result for $sha"
    if [ "$result" = failed ]; then
        touch "$failed"
        exit 0
    fi
    head=$(gh pr view "$pr" --json headRefOid --jq .headRefOid)
    if [ "$head" != "$sha" ]; then
        alert "PR head changed for $branch"
        exit 1
    fi
    log "ready for owner review: $pr at $sha"
)

branches=$(git for-each-ref --format='%(refname:strip=2)' refs/heads/feature/)
if [ -n "$branches" ]; then
    unset GH_TOKEN GITHUB_TOKEN GH_ENTERPRISE_TOKEN GITHUB_ENTERPRISE_TOKEN
    if gh auth status; then
        while IFS= read -r branch; do
            # Keep failures isolated without disabling errexit inside the worker.
            set +e
            (set -e; publish_feature "$branch")
            rc=$?
            set -e
            if [ "$rc" != 0 ]; then log "publish failed for $branch"; fi
        done <<<"$branches"
    else
        message="gh authentication unavailable, run gh auth login"
        alert "$message"
    fi
fi
