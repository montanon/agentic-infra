# If you have two days

**A proposal. It is not built, not active and not tried.** The rules in force are the ones in
[AGENTS.md](../AGENTS.md). Agents: do not apply anything of this page unless an accepted ADR turns it on.

This base is for a product that will be kept (ADR-0013), and it is slow on purpose. In a hackathon the
code lives two days and the risk is another one: having nothing to show. This is what we would change.

## What to loosen

| Today | For two days | Where |
|---|---|---|
| An independent review of every change (ADR-0012) | One review, and only for what is risky: money, sign-in, deleting data, the contracts that others use | `AGENTS.md` section 5, skill `implement-issue` |
| The push hook runs lint, types and tests | Lint only | `.githooks/pre-push`, a new target in the `Makefile` |
| CI runs every job | The secret scan, the build and one test of the demo path from end to end | `.github/workflows/ci.yml` |
| A pull request is up to date with `dev` before merging | It has no conflicts and the demo path passes. Whoever breaks `dev` fixes it first | `cmd_ready` in `.agents/scripts/pr.sh` |
| Red first, proven in CI, for each fix | Only for a fault that came back | job `red-first` |
| ADRs, TLA+ models, and swarms with stacks of pull requests | None. One agent for each issue, and decisions in one shared note | skills `adr`, `tla-spec`, `swarm` |
| Epics split into issues with criteria | One shared Linear list, one line for each thing, with who has it | skills `shape-epic`, `split-issues` |

## What never to drop

- The scan for secrets, and no secret in the repository.
- The guard on `main`: no pushes and no merges by agents. `main` is the version that you show.
- No real credentials and no real personal data: sandboxes and invented data.
- The guard against containers that can take over the computer.

## How to work

1. Before the event, everybody runs `make setup` and `make check`, and merges one practice pull request.
2. One person builds the thinnest path from end to end, and the shared contracts. The others start on top of it.
3. One feature for each person, in different files. One person looks after the demo path.
4. Stop adding features some three hours before the deadline: from there on, only fixes and rehearsing.
5. When time is short, cut features and not the list above.

## How to turn it on

With an ADR that says which rows are taken, until what date, and who puts the rules back. Then one pull request
changes the files of the table and their tests. Afterwards, a second one undoes it: what was built in this mode has
not passed the normal gates, so review it as new code before keeping it.
