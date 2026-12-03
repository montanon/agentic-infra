# agentic-infra

[![CI](https://github.com/montanon/agentic-infra/actions/workflows/ci.yml/badge.svg)](https://github.com/montanon/agentic-infra/actions/workflows/ci.yml)

A starter for teams that build with AI agents: a Python backend, a TypeScript frontend, and the
guardrails that let several agents and people commit to one repository quickly without breaking
it. Built for the Hack Infra Futuro 2026 hackathon (Santiago, 5-6 December), usable for any project.

- **New to the team?** Start with [ONBOARDING.md](ONBOARDING.md).
- **An agent?** Read [AGENTS.md](AGENTS.md).

## What's inside

| Area | What |
|---|---|
| Backend | FastAPI, SQLAlchemy 2, Alembic, managed with [uv](https://docs.astral.sh/uv/); layers `api → services → db` |
| Frontend | React, Vite, strict TypeScript; typed API client generated from the backend's OpenAPI schema |
| Lint and types | ruff (broad rule set), `mypy --strict`, import-linter, type-aware ESLint, Prettier |
| CI gates | Lint, types, tests; one migration head with an upgrade/downgrade round-trip and models matching migrations; frontend types in step with the API; ADR index; valid skills, corpus and docs; secret scan; **red-first** proof for bug fixes; **TLA+** model checking |
| Agent workflow | Skills that run the loop against Linear: `shape-epic`, `split-issues`, `implement-issue`, `red-test-fix`, `review-pr`, `ship`, `adr`, `tla-spec`, `handoff`, and `research-first` to look up how others solve a task before starting |
| Guard hooks | Block pushes that rewrite `main` and merges into it; format Python on every edit; send back unproven "ready" claims |
| Knowledge | The `corpus` skill (hackathon, sponsors, SEIA, stack) and `corpus-ingest` to extend it |
| Cross-platform agents | One copy of skills, rules and hooks in `.agents/`; adapters for Claude Code (`.claude/`) and Codex (`.codex/`); `AGENTS.md` for everything else |

## Quick start

```bash
make setup        # uv sync, npm ci, pre-push hook, .claude/ links, local .env from .env.sample
make dev-api      # http://localhost:8000/docs
make dev-web      # http://localhost:5173
make check        # every gate CI runs
make help         # all targets
```

Requires git, uv, Node 22, the GitHub CLI and jq; Docker (or Java 11+) for `make tla`. Details
and per-OS notes in [ONBOARDING.md](ONBOARDING.md).

## How the guardrails work

**Red-first** (`scripts/checks/red_first.py`). On a `fix/*` branch or a PR labelled `bug`, CI
checks out the merge base, copies in only the branch's test files and runs them there. They must
fail on the old code and pass on the branch; a test that passes before the fix does not
reproduce the bug. Proven on a real PR: a weak test was rejected, the reproducing one accepted.

**API drift.** `make gen-api` writes `web/openapi.json` from FastAPI and generates
`web/src/api/schema.gen.ts`. CI regenerates both and fails on any difference, so a backend change
cannot land without matching frontend types. ESLint rejects `fetch()` outside `web/src/api/`.

**Migrations.** CI checks there is one Alembic head, that migrations upgrade, downgrade and
upgrade again, and that the models match the migrations (`alembic check`).

**TLA+** (`specs/`). Each spec has a configuration that must pass and a `_buggy` one with a
planted bug that must produce a counterexample, so the model is shown to catch what it guards
against. The example: an agent fulfilling an order from a payment webhook the provider may
deliver more than once.

**Hooks** (`.agents/hooks/`, tested in `tests/repo/`):
- `bash_guard.py` blocks force-pushes and deletions of `main`, `dev` and `master`, and merges into `main`.
- `ruff_on_edit.py` formats each Python file an agent edits and reports the remaining lint.
- `ready_claim_gate.py` sends back a final message calling a PR ready unless
  `.agents/scripts/pr.sh ready N` printed `READY #N` in that turn.

## Reference corpus

`.agents/skills/corpus/` is a knowledge skill laid out for progressive disclosure, like
Anthropic's `claude-api` skill: only its description sits in the agent's context; the agent
opens the index, then a topic's `README.md`, then one file.

```
SKILL.md               index, trust levels, stale-prior warnings, subcommands
hackathon/             event, schedule, tracks, rules and judging, prizes
sponsors/              organiser and sponsor profiles, Payku API, Croma, perks
seia/                  Chile's environmental assessment: entry, DIA vs EIA, procedure and
                       deadlines (with SEA's diagrams), participation, appeals, SMA, data, reforms
stack/                 version pins and known pitfalls
shared/live-sources.md the official URL behind every topic
```

Every fact file states its sources, the date it was last verified and its confidence
(`official`, `second-hand`, `unverified`); `scripts/checks/corpus_check.py` enforces it.
Subcommands: `/corpus kickoff`, `/corpus verify <topic>`, `/corpus stale`, `/corpus ingest <source>`.
The `corpus-ingest` skill and `scripts/corpus_tool.py` add and update entries.

## Layout

```
app/              api → services → db
alembic/          migrations
web/              React + Vite; src/api/ is the only HTTP boundary
tests/            backend tests; tests/checks and tests/repo test the tooling
scripts/          checks, corpus scaffolder, OpenAPI export, .claude/ link maker
specs/            TLA+ models
docs/adr/         decisions; docs/handoffs/ session hand-offs
.agents/          skills, rules, hooks, PR helper (shared by every agent)
.claude/          Claude Code adapter: settings.json, links into .agents/
.codex/           Codex adapter: config.toml, hooks.json
```

## License

[MIT](LICENSE).
