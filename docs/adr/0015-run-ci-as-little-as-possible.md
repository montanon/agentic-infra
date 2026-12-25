# 0015. Run CI as little as possible
- Status: Accepted
- Date: 2026-12-25

## Context
CI ran on every push of a pull request and again on `dev` after each merge. A pull request is ready only when it is
up to date with `dev` (`pr.sh ready`), so the run after merging tried the same files again. And each pull request ran
several times: when it was opened, after its review, and each time that another one entered before it.

In a public repository, like this one, GitHub's CI is free: here the reason is **time**. Each run is some 12 minutes in
which nobody can merge (ADR-0013). In a private project that starts from this base the reason is also **money**: GitHub
charges each job rounded up to the minute once the free ones of the month run out. One such project ran out of them in
its first month, and about a fifth had gone to the runs after merging into `dev`.

## Decision
- **Nothing runs when `dev` changes.** Every workflow runs on pull requests and on `main`. This amends ADR-0011. While a
  pull request from `dev` to `main` is open, each merge into `dev` runs them on it: open it only when it is going to be
  merged.
- **A slow job has a workflow of its own, filtered by path**: today, `tla.yml`. It must never be a required check: a
  workflow that its filter skips never reports, and a required one blocks the pull request for ever.
- **Prove here, review here, push once.** The lens (ADR-0012) reads the branch before it is pushed, not after.
  `make check` and the commands that `implement-issue` names have almost all that CI has. A branch catches up with
  `dev` when it is its turn to enter.
- **What is approved at the same time enters in one push.** The last branch merges the others in. Its pull request names
  each issue and what its review found, and each keeps its own commits. It is an exception to one issue for each pull
  request, only for issues that were built and reviewed apart.
  - A bug fix enters alone: together with others, `red-first` would be skipped, or would be red because of their tests
    (ADR-0005).
  - If joining them needed more than a clean merge, a lens reads what was changed.
  - If CI finds a fault in one, the branch is made again without it. The merge is not reverted: git would take that work
    as already in, and lose it later.
- **`pr.sh sync` asks which pull requests.** It used to update them all, and start CI in each one.

**The gate does not move**: up to date with `dev`, every check green, and reviewed.

## Alternatives considered
- **Keep the run on `dev`**: it finds a mix that nobody tried, but only if something entered while it was behind.
- **Fewer checks, or merging without being up to date**: it saves the most and removes what the checks are for.
- **A runner on a person's computer**: free, but the jobs change that machine, and code from a pull request runs on it.
- **Skip every job by the files that changed**: the ones that a ruleset requires would never report.

## Consequences
Easier: about one run for each issue. Nothing to wait for after merging.

Harder: if something enters while it is behind, with the button of GitHub or because two people merge at once, nobody
tries that mix until the next pull request, or the one from `dev` to `main`. That is why merges go one at a time. GitHub
can also require being up to date: that is for the owner of the repository to turn on. The caches of `dev` are no longer
renewed, so the first run of a branch may download its packages again. The badge of the README shows `main`.

`tests/repo/test_ci_workflows.py` checks that no workflow runs on `dev` and that the slow job stays apart. That each
issue is pushed once is seen in the review.
