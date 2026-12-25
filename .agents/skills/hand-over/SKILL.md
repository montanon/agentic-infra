---
name: hand-over
description: Bring a pull request to the hand-over gate (current with its base, all checks green, every review thread resolved) and report READY, without merging. Use after opening a PR, when CI fails, when review comments arrive, or when asked "is it ready?".
---

# Hand over a PR at READY

A person merges; your job ends at a passing gate. The hooks enforce both: merges into `main` are
blocked (`bash_guard.py`), the others need approval (`.claude/settings.json`), and a message that
calls a PR "ready" without a passing gate this turn is sent back (`ready_claim_gate.py`).

Each push starts CI (ADR-0015). Before pushing: the lens has read the branch, `make check` passes
here, and it is this PR's turn to enter, so that it does not fall behind again. One push takes all
that this PR has pending, and other issues only if they are approved: their review is answered and
they are not pushed yet. The PR body has one `Fixes` line for each issue.

## Loop

1. `bash .agents/scripts/pr.sh ready N` prints the state: conflicts, commits behind, failing
   checks, unresolved threads.
2. **Behind its base or conflicting**: `bash .agents/scripts/pr.sh sync N`; for a conflict,
   `git fetch origin && git merge origin/<base>` (`dev` for a feature PR), resolve, run `make check`, push.
   Migrations after a merge: `make check-migrations` (one head).
   **A layer of a stack** (its base is not `dev` or `main`, or another PR is based on it): never
   `pr.sh sync` or `git merge`, which break the stack's linear history. Use `gh stack sync`,
   or `gh stack rebase` for a conflict, then `gh stack push`; regenerate `make gen-api` and
   check migrations on every layer the rebase touched. The gate for a stack is
   `bash .agents/scripts/pr.sh ready-stack <top PR>`.
3. **Failing check**: read the log (`gh run view --log-failed`), reproduce locally, fix,
   push once with all the fixes. Never re-run a red job hoping it turns green without a reason.
4. **Review threads**: `bash .agents/scripts/pr.sh threads N`. For each: fix it (red-first
   if it reports a bug) or answer why not, then
   `bash .agents/scripts/pr.sh reply-resolve N THREAD_ID "Fixed in <sha>: ..."`.
5. Repeat until `pr.sh ready N` prints `READY #N`.
6. Report: `READY #N`, the PR link, and one line per thing that changed since the last
   report. Move the Linear issue to in-review if it is not there yet.

## Rules

- Do not merge on your own initiative. If the person asks you to, or rule 1 of `AGENTS.md` says that
  the option of ADR-0014 is on, first meet the four conditions of that ADR. The hook lets only one
  form through: `gh pr merge N --merge --match-head-commit FULL_SHA`, alone in its command, into `dev`.
- Never merge into `main`, never `gh stack merge`, never push to `main` or `dev`, never force-push a
  shared branch.
- "Ready" means `pr.sh ready` printed READY in this turn. Anything else is "not ready yet",
  with the list of what is open.
