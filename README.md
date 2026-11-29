# agentic-infra

A starter for teams that build with AI agents: a Python backend and a TypeScript frontend,
plus the guardrails that let several agents and people commit to one repo quickly without
breaking it.

- **Backend**: FastAPI, SQLAlchemy 2, Alembic, managed with [uv](https://docs.astral.sh/uv/).
- **Frontend**: React, Vite, strict TypeScript, typed API client generated from the backend's OpenAPI.
- **Lint and types**: ruff (broad rule set), `mypy --strict`, import-linter layer contract,
  type-aware ESLint, Prettier.
- **Mechanical checks in CI**: one migration head with a round-trip, API types in step with
  the backend, ADR index, valid skill files, secret scan, red-first proof for bug fixes,
  TLA+ model checking.
- **Agent workflow** (Claude Code, Codex, and any tool that reads `AGENTS.md`): skills that run the development loop against Linear,
  hooks that block merges into `main` and unproven "ready" claims, and path-scoped rules.

## Quick start

```bash
make setup        # uv sync, npm ci, git hooks, a local .env from .env.sample
make dev-api      # http://localhost:8000/docs
make dev-web      # http://localhost:5173
make check        # every gate CI runs
```

Requires uv, Node 22, git and, for `make tla`, Docker (or Java 11+ with `TLA_DOCKER=0`).

## The workflow

| Step | Skill | Linear |
|---|---|---|
| Shape an idea | `shape-epic` | a project |
| Split into one-PR tasks | `split-issues` | issues |
| Build one task, test-first | `implement-issue` | in progress → in review |
| Fix a bug, red-first | `red-test-fix` | |
| Record a decision | `adr` | linked |
| Review | `review-pr` | |
| Bring a PR to READY | `ship` | |
| Model a risky protocol | `tla-spec` | |
| Hand off a session | `handoff` | commented |
| Add knowledge to the corpus | `corpus-ingest` | |

The Linear MCP server is declared in `.mcp.json`; each person signs in with their own
Linear account the first time Claude Code uses it. No token lives in the repo.

## Reference corpus

One knowledge skill, `corpus`, laid out like Anthropic's `claude-api` skill for progressive disclosure:

```
.agents/skills/corpus/
  SKILL.md              index, trust levels, stale-prior warnings, subcommands
  hackathon/README.md   topic index → event, schedule, tracks, rules-and-judging
  sponsors/README.md    topic index → payku, flyra, croma, others
  stack/README.md       topic index → versions, pitfalls
  shared/live-sources.md  the official URL behind every topic
```

Only the skill's description sits in context; an agent opens the index, then the topic index, then
the one file it needs. Every fact file states its sources, last-verified date and confidence.
`scripts/checks/corpus_check.py` (in `make contracts`) fails on a missing header, a bad date, a dead
link or a file that no index reaches. Subcommands: `/corpus kickoff`, `/corpus verify <topic>`, `/corpus stale`, `/corpus ingest <source>`.

The `corpus-ingest` skill adds to it: find what exists, gather sources (official first), extract exact values
and documented gaps, write in its own words with sources and confidence, consolidate conflicts, then check
and open a PR. `scripts/corpus_tool.py` scaffolds topics and files and keeps the index tables in step:

```bash
uv run python -m scripts.corpus_tool new-topic judging "Judging" "Criteria and weights"
uv run python -m scripts.corpus_tool new-file sponsors buk "Buk" "HR platform API" --source https://... --confidence official
uv run python -m scripts.corpus_tool touch sponsors/payku.md --source https://...
```

## How the guardrails work

**Red-first** (`scripts/checks/red_first.py`): on a `fix/*` branch or a PR labelled `bug`, CI
checks out the merge base, copies in only the branch's test files and runs them. They must
fail there and pass on the branch. A test that passes on the old code does not reproduce the bug.

**API drift**: `make gen-api` writes `web/openapi.json` from FastAPI and generates
`web/src/api/schema.gen.ts`. CI regenerates both and fails on any diff, so a backend change
cannot land without matching frontend types. ESLint rejects `fetch()` outside `web/src/api/`.

**TLA+** (`specs/`): every spec has a config that must pass and a `_buggy` config with a
planted bug that must produce a counterexample, so each model is shown to catch the failure
it guards against. The example models an agent handling a payment webhook that the provider
may deliver more than once.

**Hooks** (`.agents/hooks/`, tested in `tests/repo/`):
- `bash_guard.py` blocks destructive pushes to `main`/`dev`/`master` and merges into `main`.
- `ruff_on_edit.py` formats each Python file an agent edits and reports what lint remains.
- `ready_claim_gate.py` sends back a final message that calls a PR ready unless
  `.agents/scripts/pr.sh ready N` printed `READY #N` in that turn.

## Layout

```
app/            api → services → db (ADR 0003)
alembic/        migrations
web/            React + Vite; src/api/ is the only HTTP boundary
tests/          backend tests; tests/checks and tests/repo test the tooling
scripts/checks/ the mechanical checks
specs/          TLA+ models
docs/adr/       decisions; docs/handoffs/ session hand-offs
.agents/        skills, rules, hooks, PR helper (shared by every agent)
.claude/        Claude Code adapter: settings.json, symlinks into .agents/
.codex/         Codex adapter: config.toml, hooks.json
```

## License

[MIT](LICENSE).
