# agentic-infra

[![CI](https://github.com/montanon/agentic-infra/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/montanon/agentic-infra/actions/workflows/ci.yml?query=branch%3Amain)

A starter for teams that build with AI agents: a Python backend, a TypeScript frontend, and the
guardrails that let several agents and people commit to one repository without breaking it.

## What this is for

**Real development of a product that you will keep. It is slow on purpose**
([ADR 0013](docs/adr/0013-this-base-is-for-real-development.md)): every change has an issue, tests
first, an independent review, all the checks, and one merge at a time. One project that used it
spent, for each push, some 10 minutes of checks on the computer and another 12 in CI, and 20 to 25
minutes for each merge into `dev`, one after the other.

**It is not for a hackathon as it is**, although it was first written for one (Hack Infra Futuro
2026). [If you have two days](docs/hackathon-mode.md) proposes what would have to change; it is not
built or tried.

- **New to the team?** Start with [ONBOARDING.md](ONBOARDING.md).
- **An agent?** Read [AGENTS.md](AGENTS.md).

## Quick start

```bash
make setup        # deps, pre-push hook, .claude/ links, local .env
make dev-api      # http://localhost:8000/docs
make dev-web      # http://localhost:5173
make check        # lint, types, tests, contracts: almost all that CI runs
```

Requires git, uv, Node 22, the GitHub CLI 2.90+, jq and the `gh-stack` extension
(`gh extension install github/gh-stack`); Docker or Java 11+ for `make tla`.

## Swarm stacks

L issues are built by the `swarm` skill and delivered as a stack of PRs, one per worker task
([ADR 0010](docs/adr/0010-swarm-delivers-a-stack.md),
[how stacks behave](.agents/skills/corpus/stack/gh-stack.md)).

**Setup:** nothing to enable on GitHub. On each machine: `gh` 2.90+, the `gh-stack` extension,
Node 22 (also in non-interactive shells, which agents use), and Linear signed in with `/mcp`.

**Each L issue:**
1. Ask your agent to build it with the swarm, and approve the planner's plan.
2. Review the layers once `bash .agents/scripts/pr.sh ready-stack <top PR>` prints `READY` for each.
3. A person merges the top PR (web or `gh stack merge`): one merge lands the whole stack.
   Agents never merge; the hooks block it.

**Still to do:** a dry run on a small L issue. Record what breaks in `docs/field-guide/index.md`.

## Guardrails

| Guard | What it does |
|---|---|
| Red-first | On `fix/*` branches, CI runs the new tests on the old code: they must fail there |
| API drift | CI regenerates the frontend's API types and fails on any difference |
| Migrations | One Alembic head; upgrade, downgrade, upgrade; models match migrations |
| Design | No colour written in a style or a component outside the tokens file; every token explained in `DESIGN.md`; contrast of 4.5:1; reduced motion ([ADR 0016](docs/adr/0016-design-is-decided-like-architecture.md)) |
| TLA+ | Each spec passes, and a planted-bug variant must fail (`specs/`) |
| Hooks | Block rewrites of `main`, merges into it, `gh stack merge`, and containers that can take over the computer; format Python; send back unproven "ready" claims |

## Layout

```
app/          api → services → db          web/       React + Vite; src/api/ is the HTTP boundary
alembic/      migrations                   tests/     backend and tooling tests
scripts/      checks and generators        specs/     TLA+ models
docs/adr/     decisions                    .agents/   skills, rules, hooks, corpus (every agent)
DESIGN.md     how it looks, and why (an example: replace it with the skill `design`)
```

The `corpus` skill (`.agents/skills/corpus/`) holds the sourced facts about this stack
and about the event the base was first written for: the hackathon, its sponsors and the SEIA.

## License

[MIT](LICENSE).
