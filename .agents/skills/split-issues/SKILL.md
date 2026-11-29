---
name: split-issues
description: Split a shaped Linear project (epic) into small, independently shippable Linear issues with acceptance criteria, order and dependencies. Use after shape-epic, or when asked to "break this down", "create the tickets" or "plan the work".
---

# Split an epic into Linear issues

## Steps

1. Read the project: Linear MCP `get_project` (or `list_projects` to find it). Read the
   ADRs it references in `docs/adr/`.
2. **Find the walking skeleton first**: the thinnest end-to-end slice (UI → API → DB) that
   demos something real. It is issue #1. Everything else thickens it.
3. Split into issues that each fit **one PR, a few hours of work, one reviewer**. Prefer
   vertical slices (a thin feature through every layer) over horizontal ones ("all models").
4. Each issue description:

   ```markdown
   ## Why
   One line linking to the project goal.
   ## Acceptance
   - [ ] Checkable statements. For a bug: the reproduction steps and the expected result.
   ## Notes
   Files likely touched, ADRs that apply, open questions.
   ```

5. Mark order with `blocks`/`blocked by` relations and dependencies in the description
   only when there is a real one. Parallel work is the point when several agents build at once.
6. Show the list (title, one-line why, size S/M/L, dependencies) and get a yes.
7. Before creating, `list_issues` with each title's keywords to avoid duplicates. Then
   `save_issue` for each (team, project, title, description, labels such as `bug`/`feature`).
8. Reply with the issue identifiers in build order.

## Rules

- An issue nobody can verify is not ready: rewrite its acceptance criteria.
- Spikes (research with a time box) are issues too, with the question they answer.
- L-sized issues get split again.
