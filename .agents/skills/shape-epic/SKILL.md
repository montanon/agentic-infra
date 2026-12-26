---
name: shape-epic
description: Shape a rough idea into a Linear project (the epic) with a problem, goal, scope, acceptance criteria and risks, before any code. Use when someone says "epic", "new feature area", "we want to build X", or hands over a vague idea that needs structure.
---

# Shape an epic in Linear

An epic is a **Linear project**. Shaping comes before splitting (`split-issues`) and before
any code. The output is a project a teammate can read in two minutes and agree or disagree with.

## Steps

1. **Ask, do not assume.** Get, in the person's words: who has the problem, what they do today,
   what changes when this ships, and the deadline. For a hackathon, also: which track or
   judging criterion it serves, and what the demo shows.
2. **Check for duplicates**: list the projects with the Linear MCP (`ListProjects` / `list_projects`) and
   search the issues by keywords (`SearchEntities` / `list_issues`). If a project already covers it,
   update that one instead.
3. **Draft the project description** in this shape:

   ```markdown
   ## Problem
   Who, what hurts, evidence (a link, a number, a quote).
   ## Goal
   One sentence: the observable outcome.
   ## Demo / acceptance
   - [ ] Concrete, checkable statements ("an agent pays a test invoice end-to-end in sandbox").
   ## In scope / out of scope
   ## Risks and unknowns
   Each risk with how we will retire it (a spike, a TLA+ model, a call to the sponsor).
   ## Decisions needed
   Each one that is expensive to reverse becomes an ADR (skill `adr`).
   ```

4. **Show the draft** and get a yes before writing to Linear.
5. **Create or update** the project (`CreateProject` or `UpdateProject` / `save_project`: name, team, description). Add the link to the
   project in your reply.
6. Offer the next step: `split-issues`. If people will see something that `DESIGN.md` does not cover (a first
   identity, a new flow), `design` goes before: issues split without it answer the same question twice.

## Rules

- No implementation detail in the epic beyond what constrains the solution.
- Acceptance criteria must be checkable by someone who did not write them.
- Unknowns are listed, not guessed away. A risky concurrency or money flow is a candidate
  for a TLA+ spec (skill `tla-spec`).
