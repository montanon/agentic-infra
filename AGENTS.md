# Working in this repository

Python backend (`app/`, FastAPI + SQLAlchemy + Alembic, managed with uv) and TypeScript
frontend (`web/`, React + Vite). Work is tracked in Linear; decisions in `docs/adr/`.

This file is the one set of instructions for every coding agent (Claude Code, Codex, Cursor,
Copilot, Gemini and others that read `AGENTS.md`). Skills, rules, hooks and the PR helper live
once, in `.agents/`; each tool reaches them through a thin adapter (see "Agent platforms" below).

## The loop

1. **Shape** an idea into a Linear project → skill `shape-epic`.
2. **Split** it into one-PR issues → skill `split-issues`.
3. **Implement** one issue on its own branch, test-first → skill `implement-issue`
   (bugs: `red-test-fix`).
4. **Decide** anything expensive to reverse in an ADR → skill `adr`.
5. **Review** → skill `review-pr`. **Ship** to READY → skill `ship`. A human merges.
6. **Hand off** at the end of a session → skill `handoff`.

Flows with retries, duplicates or concurrency on money or state get a TLA+ model → skill `tla-spec`.

## Reference corpus

Facts about the hackathon, the sponsor APIs and the stack live in one skill, `corpus`, built for
progressive disclosure: `SKILL.md` is the index, each topic folder (`hackathon/`, `sponsors/`, `stack/`)
has a `README.md` saying which file answers what, and `shared/live-sources.md` lists the official URLs.
Read it before answering about the event or calling a sponsor API; never from memory. Each fact file
states its sources, last-verified date and confidence (`official`, `second-hand`, `unverified`).
When you learn something newer, or the corpus cannot answer a question, use the `corpus-ingest` skill to
pull the source and consolidate it (it scaffolds files with `scripts/corpus_tool.py`).

## Commands

| Command | What |
|---|---|
| `make setup` | Install everything and the pre-push hook |
| `make dev-api` / `make dev-web` | Run the API (:8000) and the web app (:5173) |
| `make check-fast` | The quick loop (lint, types, tests that stop at the first failure) |
| `make check` | Every gate CI runs: lint, types, tests, contracts |
| `make gen-api` | Regenerate the frontend API types after a backend API change |
| `make migration m="..."` | New Alembic migration after a model change |
| `make red-first` | Prove a fix's new tests fail on the code before the fix |
| `make tla` | Model-check the TLA+ specs |
| `make fmt` | Format and auto-fix |

Run the tests for what you changed first (`uv run pytest tests/test_items.py -q`,
`cd web && npx vitest run src/components`), then `make check` before pushing.

## Hard rules

1. **Never merge, never push to `main`**, never force-push a shared branch. A human merges.
   `.agents/hooks/bash_guard.py` blocks it.
2. **"Ready" means `bash .agents/scripts/pr.sh ready N` printed `READY #N` this turn.**
   `.agents/hooks/ready_claim_gate.py` sends a "ready" claim without it back.
3. **Red first** for every bug fix: the failing test comes before the fix (ADR 0005).
4. **No secrets in the repo**: it is public under MIT (ADR 0008). Config comes from the
   environment (`.env`, git-ignored; template `.env.sample`). Never read or print `.env`.
5. **Generated files are generated**: `web/openapi.json` and `web/src/api/schema.gen.ts`
   change only through `make gen-api`.
6. **Do not weaken a gate to pass it.** No new `noqa`, `type: ignore`, `eslint-disable` or
   rule ignore without a one-line reason; changing a rule takes an ADR.
7. **Stay in scope**: one issue per branch and PR. Note unrelated problems as Linear issues.

## Where things are

| Path | What |
|---|---|
| `app/api`, `app/services`, `app/db` | Backend layers (ADR 0003; `lint-imports` enforces the order) |
| `alembic/` | Migrations (one head; CI checks it) |
| `web/src/api/client.ts` | The only place the frontend does HTTP (typed from OpenAPI) |
| `tests/` | Backend tests; `tests/checks/` and `tests/repo/` test the tooling itself |
| `scripts/checks/` | Mechanical checks CI runs (ADR index, skills, migration heads, red-first, TLA+) |
| `specs/` | TLA+ models with a passing and a planted-bug config each |
| `docs/adr/` | Decisions; `docs/handoffs/` session hand-offs |
| `.agents/skills/` | The workflow skills and the `corpus` reference skill |
| `.agents/rules/` | Path-scoped rules, loaded when you touch matching files |
| `.agents/hooks/`, `.agents/scripts/` | Hook scripts and the PR helper, shared by every tool |
| `.mcp.json` | Linear MCP (each person signs in with their own account) |

## Agent platforms

| Tool | Instructions | Skills | Hooks |
|---|---|---|---|
| Claude Code | `CLAUDE.md` imports this file | `.claude/skills` → `.agents/skills` (symlink) | `.claude/settings.json` → `.agents/hooks/` |
| Codex | `AGENTS.md` | `.agents/skills` (read natively) | `.codex/hooks.json` → `.agents/hooks/` |
| Cursor, Copilot, Gemini, others | `AGENTS.md` | Point the tool at `.agents/skills` if it supports skills | CI enforces the same gates |

Edit skills and rules only under `.agents/`. `tests/repo/test_agent_platforms.py` fails if an adapter
stops pointing there.

- **Windows**: `make setup` runs `make link-agents`, which replaces the two `.claude/` links with
  directory junctions when symlinks are unavailable (no admin rights needed).
- **Codex**: `.codex/config.toml` and `.codex/hooks.json` load only once you trust the project, and
  project hooks run only after you approve them with `/hooks` in the Codex CLI. Run `/skills` to
  check that the skills in `.agents/skills` are listed.
- **Claude Code**: run `/skills` to check the skills are listed.

## Time-boxed work (hackathons, spikes)

Speed comes from small PRs and the walking skeleton, not from skipping gates. When time is
short: cut scope in Linear, keep `make check` green, and leave the demo path tested end to end.
