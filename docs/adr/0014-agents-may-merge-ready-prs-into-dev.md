# 0014. Offer agents merging their own ready pull requests into dev, off by default
- Status: Accepted
- Date: 2026-12-25

## Context
ADR-0011 leaves merges into `dev` to a person, and `.claude/settings.json` asks at every `gh pr merge`. That fits
a team that looks at each change. In a project with one owner who leaves the agents working for hours, the work
stops at every pull request until that person comes back. One project that used this base let its agents merge
into `dev`, with the conditions below.

The question was also the last barrier. Without it, a command that first changes the base of the pull request or
the directory, and then merges, could reach `main`.

## Decision
**By default nothing changes: a person merges, or approves the merge.** We offer an option that a team can turn on.

When it is on, an agent merges into `dev` without asking only if all of this is true:

1. The pull request is its own, its base is `dev`, and it is not part of a stack (ADR-0010).
2. An independent review ran and was answered in the pull request (ADR-0012).
3. `pr.sh ready N` printed `READY #N` in that same turn.
4. The merge names the reviewed commit: `gh pr merge N --merge --match-head-commit FULL_SHA`, alone in its command.

A person always merges `dev → main` and the stacks. Nobody pushes to `main` or `dev`.

**On or off, the hook lets only that form through, and only into `dev`.**

**When it makes sense**: one owner, or a team that agrees on seeing the changes after they are in `dev`, and a `dev`
that nothing deploys by itself. **When it does not**: people who need to see a change before it enters, or a `dev`
that real users have in front of them.

**To turn it on**, a person asks for one pull request that:
- takes `"Bash(gh pr merge *)"` out of the `ask` list of `.claude/settings.json`, and `"Exec(gh pr merge)"` out of
  `.devin/config.json` if the team uses Devin;
- says in rule 1 of `AGENTS.md` that it is on: agents go by that rule;
- changes the tests that check those lines, in `tests/repo/test_claude_hooks.py` and
  `tests/repo/test_agent_platforms.py`.

**To turn it off**, undo that pull request.

## Alternatives considered
- **On by default**: whoever takes this base would have agents merging without having decided it.
- **Stack every pull request and merge once at the end**: each one waits for all, and a finding in the first moves the rest.
- **GitHub auto-merge**: it does not know whether the review ran, and it merges later, when nobody is looking.

## Consequences
- `bash_guard.py` refuses any other base or form, also `--squash`, `--rebase`, `--auto` and `--admin`, even if a person would
  approve it. A person who wants another form merges from GitHub or their own terminal.
  `tests/repo/test_claude_hooks.py` checks it.
- When it is on, people see the changes after they are in `dev`, so `dev → main` needs a real look.
- No machine checks that the review ran: the pull request says what it found.
- The question exists in Claude Code and Devin. In Codex the hook checks the form, but only rule 1 of `AGENTS.md` says
  that the option is off. Kiro has no hook here: only rule 1 holds there.
