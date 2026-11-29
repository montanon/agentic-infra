#!/usr/bin/env bash
# PR lifecycle helper for the ship skill. Thin wrapper over `gh`; reads/writes GitHub only.
#
#   pr.sh behind  [PR]                       commits the branch is behind its base (0 = current)
#   pr.sh sync [PR...]                       merge the base into the given PRs (default: all my open PRs) that are behind
#   pr.sh threads PR                         unresolved review threads: id, path:line, author, first lines
#   pr.sh reply-resolve PR THREAD_ID "reply" reply on the thread, then resolve it
#   pr.sh ready PR                           the hand-over gate: open, no conflicts, behind=0, every check green, 0 unresolved
#
# Optional: PR_SH_IGNORE_CHECKS="Name A,Name B" lists checks that never gate a hand-over
# (a preview deploy, for example). Nothing is ignored by default.
set -euo pipefail

REPO="$(gh repo view --json nameWithOwner --jq .nameWithOwner)"
OWNER="${REPO%/*}"
NAME="${REPO#*/}"
IGNORE_CHECKS="${PR_SH_IGNORE_CHECKS:-}"

die() { echo "error: $*" >&2; exit 2; }

pr_field() { gh pr view "$1" --json "$2" --jq ".$2"; }

cmd_behind() {
  local pr="${1:-}" base head
  base="$(pr_field "$pr" baseRefName)"
  head="$(pr_field "$pr" headRefName)"
  gh api "repos/$REPO/compare/$base...$head" --jq '.behind_by'
}

threads_json() {
  gh api graphql -F owner="$OWNER" -F name="$NAME" -F n="$1" -f query='
    query($owner: String!, $name: String!, $n: Int!) {
      repository(owner: $owner, name: $name) { pullRequest(number: $n) {
        reviewThreads(first: 100) { nodes {
          id isResolved path line
          comments(first: 20) { nodes { author { login } body } }
        } } } } }' --jq '.data.repository.pullRequest.reviewThreads.nodes'
}

cmd_threads() {
  local pr="${1:?PR number}"
  threads_json "$pr" | jq -r '
    [.[] | select(.isResolved | not)] as $open
    | "unresolved: \($open | length)",
      ($open[] | "\n== \(.id)  \(.path):\(.line // "-")  [\(.comments.nodes[0].author.login)]"
        + "  replies=\(.comments.nodes | length - 1)\n"
        + (.comments.nodes[0].body | gsub("<[^>]+>"; "") | .[0:700]))'
}

cmd_reply_resolve() {
  local pr="${1:?PR number}" thread="${2:?thread id}" body="${3:?reply text}"
  gh api graphql -F thread="$thread" -F body="$body" -f query='
    mutation($thread: ID!, $body: String!) {
      addPullRequestReviewThreadReply(input: {pullRequestReviewThreadId: $thread, body: $body}) { comment { id } } }' >/dev/null
  gh api graphql -F thread="$thread" -f query='
    mutation($thread: ID!) { resolveReviewThread(input: {threadId: $thread}) { thread { isResolved } } }' \
    --jq '"resolved=\(.data.resolveReviewThread.thread.isResolved)"'
}

# Checks that are not passing, or exit 1 if the lookup itself failed.
# `gh pr checks` exits 8 while checks are pending and 1 when one failed; both still
# print valid JSON. Anything that is not a JSON array is a lookup failure.
failing_checks() {
  local out
  out="$(gh pr checks "$1" --json name,bucket 2>&1)" || true
  jq -e 'type == "array"' >/dev/null 2>&1 <<<"$out" || { echo "check lookup failed: $out" >&2; return 1; }
  # Every job counts, required or not: a red optional job is still a red CI.
  jq -r --arg ignore "$IGNORE_CHECKS" '
    ($ignore | split(",") | map(select(length > 0))) as $skip
    | [.[] | select(.bucket != "pass" and .bucket != "skipping" and ((.name | IN($skip[])) | not))
      | "\(.name)=\(.bucket)"] | join(", ")' <<<"$out"
}

cmd_ready() {
  local pr="${1:?PR number}" state mergeable behind open failing ok=0
  state="$(pr_field "$pr" state)"
  mergeable="$(pr_field "$pr" mergeable)"
  echo "state: $state"; [ "$state" = OPEN ] || ok=1
  echo "conflicts: $([ "$mergeable" = CONFLICTING ] && echo yes || echo no)"; [ "$mergeable" != CONFLICTING ] || ok=1
  behind="$(cmd_behind "$pr")"
  open="$(threads_json "$pr" | jq '[.[] | select(.isResolved | not)] | length')"
  failing="$(failing_checks "$pr")" || { failing="unknown (lookup failed)"; }
  echo "behind base: $behind"; [ "$behind" = 0 ] || ok=1
  echo "unresolved threads: $open"; [ "$open" = 0 ] || ok=1
  echo "checks not passing: ${failing:-none}"; [ -z "$failing" ] || ok=1
  # The Stop hook (.agents/hooks/ready_claim_gate.py) looks for this exact line.
  [ "$ok" = 0 ] && echo "READY #$pr"
  return "$ok"
}

# Merge the base into every open PR of mine that fell behind it, server-side (a merge
# commit, never a rebase; pushed with my token, so the checks re-run). A conflict cannot
# be merged server-side: it is listed for a local `git merge origin/<base>`.
cmd_sync() {
  local rows n base behind conflicts=()
  rows="$(gh pr list --author @me --state open --limit 200 --json number,baseRefName \
    --jq '.[] | "\(.number) \(.baseRefName)"')"
  if [ "$#" -gt 0 ]; then
    rows="$(grep -E "^($(IFS='|'; echo "$*")) " <<<"$rows" || true)"
  fi
  while read -r n base; do
    [ -n "$n" ] || continue
    behind="$(cmd_behind "$n")"
    if [ "$behind" = 0 ]; then echo "#$n current with $base"; continue; fi
    if gh pr update-branch "$n" >/dev/null 2>&1; then
      echo "#$n merged $base in ($behind behind)"
    else
      echo "#$n CONFLICT with $base: merge locally"; conflicts+=("$n")
    fi
  done <<<"$rows"
  [ "${#conflicts[@]}" -eq 0 ] || { echo "conflicts: ${conflicts[*]}"; return 1; }
  echo "note: local checkouts of updated branches must 'git pull' before their next push"
}

sub="${1:-}"; shift || true
case "$sub" in
  behind)        cmd_behind "$@" ;;
  threads)       cmd_threads "$@" ;;
  reply-resolve) cmd_reply_resolve "$@" ;;
  ready)         cmd_ready "$@" ;;
  sync)          cmd_sync "$@" ;;
  *) sed -n '2,11p' "$0"; die "unknown subcommand '${sub}'" ;;
esac
