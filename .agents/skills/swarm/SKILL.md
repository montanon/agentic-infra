---
name: swarm
description: Build one Linear issue with a small agent swarm, with an Opus planner that decides and writes the acceptance tests, Sonnet workers in separate worktrees, two read-only review lenses and a neutral reconciler for merge conflicts, then hand over with `ship`. Use for L issues, or when asked to "use the swarm", "parallelise this issue" or "run workers". S and M issues use `implement-issue` instead.
---

# Build an issue with a swarm

The idea comes from Cursor's "Agent swarms and the new economics of models" (2026): a capable
model plans and decides, cheaper models carry out explicit instructions, and the harness
around them matters more than the model mix. Here it is scaled down to three people, each
running their own small swarm on one issue. ADR 0009 records the decision.

| Role | Definition | Model | Edits code |
|---|---|---|---|
| Planner | your main session + `.agents/agents/swarm-planner.md` | opus | no (writes acceptance tests only) |
| Worker | `.agents/agents/swarm-worker.md` | sonnet | yes, only its task's files |
| Reconciler | `.agents/agents/swarm-reconciler.md` | sonnet | only to resolve a conflict |
| Review lens: diff | `.agents/agents/review-diff.md` | sonnet | no |
| Review lens: codebase | `.agents/agents/review-codebase.md` | opus | no |

## Rules

1. One issue, one integration branch, one PR. Workers use their own branches
   `swarm/<issue>-<task>` and the planner merges them into the issue's branch.
2. One file, one writer: no file is in two workers' tasks.
3. The acceptance tests come first, written by the planner and failing, before any worker
   starts. They are how "done" is decided.
4. The planner decides; workers carry out. A worker that finds an ambiguity stops and reports.
5. Size decides the swarm, measured in agent time (one Sonnet agent working alone). Only L
   issues use it:
   - **S**: under ~20 minutes, at most ~3 files in one layer. One agent (`implement-issue`).
   - **M**: ~20-60 minutes, possibly across layers (UI, API, DB). One agent
     (`implement-issue`).
   - **L**: over ~60 minutes, with 2 or 3 disjoint sets of files. The swarm, 2-3 workers;
     if it does not split into disjoint sets, split the issue instead.
6. No central integrator: you integrate your own workers' branches; the reconciler only runs
   when a merge conflicts.
7. Three attempts: a worker that hits the same error three times stops; you reassign or ask
   the human.
8. Reviewers do not edit. Fixes go to a worker, at most two rounds; what is left goes in
   the PR body for the human.
9. Memory is approved by humans: workers propose field-guide notes in their handoff; you add
   the ones worth keeping to `docs/field-guide/index.md` in the PR. No agent edits
   `AGENTS.md` on its own initiative.
10. Generated files are regenerated, never merged by hand (`make gen-api`, `make migration`).

## Steps

1. **Load the issue** as in `implement-issue` (Linear `get_issue`, move to In Progress, assign).
   Create the integration branch `feat/<issue-id>-slug` from `origin/main`.
2. **Plan.** Run `swarm-planner` with the issue text. Show the plan to the human (size,
   decisions, tasks, shared files) and get a yes. If it is S or M, switch to `implement-issue`.
3. **Write the acceptance tests** from the plan, see them fail, commit them on the
   integration branch. Workers branch from this commit.
4. **Run the workers** in parallel, one per task, each with: the task block from the plan,
   the decisions section, the base commit, and the handoff format below. See "Per platform".
5. **Read every handoff.** `blocked` or `partial` → answer the question or re-plan that task.
   Out-of-scope findings → new Linear issues (rule 9 of `AGENTS.md`), not fixes here.
6. **Integrate**: merge each worker branch into the integration branch in dependency order.
   On a conflict, run `swarm-reconciler` with both tasks and handoffs.
7. **Verify yourself**: re-run the acceptance tests and `make check` after integrating. Do
   not rely on the handoffs' reported results.
8. **Review**: run `review-diff` and `review-codebase` in parallel on the integration
   branch. Keep findings that have a real failure scenario; send them to a worker; repeat
   at most twice.
9. **Hand over** with `ship`: push, open the PR (`Fixes <issue-id>`), list decisions,
   remaining review findings and field-guide additions in the body, run
   `bash .agents/scripts/pr.sh ready N`, move the issue to In Review. A person merges once it
   prints `READY`; agents never merge.

## Per platform

- **Claude Code.** Put the main session on Opus (`/model opus`) and run `swarm-planner` with
  the Agent tool. Start the workers with the Agent tool, `subagent_type: swarm-worker`,
  `isolation: "worktree"`, several in one message so they run in parallel. Subagents cannot
  start subagents, so your session dispatches everyone. `.worktreeinclude` copies the
  git-ignored files a worktree needs.
- **Devin CLI.** The same files are read from `.agents/agents/`. Start the workers as
  background subagents so they run in parallel; each still uses its own branch.
- **Kiro.** Use the generated agents in `.kiro/agents/` (`make sync-agents`) with the
  `subagent` tool; they run in parallel. Kiro's model ids are mapped in
  `scripts/sync_agents.py`.
- **Devin cloud.** The coordinator session starts one managed Devin per task, on the Lite
  tier, with the task block as its prompt and `handoff.schema.json` as structured output.
  Each child runs in its own VM and pushes its branch; integrate the branches as in step 6.

## Worker handoff

Every worker ends with this report. Every section stays, with "None" when empty, so a skipped
section is visible. The JSON form is [handoff.schema.json](handoff.schema.json).

```markdown
## Handoff: <task-id>: <done | partial | blocked | failed>
**Branch/commit:** `swarm/<issue>-<task>` @ `<sha>` (base: `<sha>`)
**Summary:** one sentence.
### Changes
- `path/file.py`: what and why, one line per file
### Verification
- `uv run pytest tests/test_x.py -q`: 12 passed
- Not run: <what>, because <why>
### Assumptions and implicit decisions
### Deviations from the instructions
### Out-of-scope findings
### Risks (including shared files touched)
### Next actions for the planner
### Proposed field-guide note
```

The format draws on Cursor's worker handoffs (notes, concerns, deviations), Devin's
structured output (a small flat schema with a status), Codex's verifiable evidence (commands
and results), and the I-PASS clinical handoff, where the receiver re-checks rather than
trusting the report (step 7).
