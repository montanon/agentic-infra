# Onboarding

From nothing to your first merged pull request, in about 30 minutes. Agents: read
[AGENTS.md](AGENTS.md) instead.

## 1. Accounts

| Account | Why | How |
|---|---|---|
| GitHub | Push branches, open PRs | Ask to be added as a collaborator on the repository (or work from a fork) |
| Linear | Issues and projects | Ask for an invite to the team's workspace |
| Claude Code and/or Codex | The agents | Your own subscription |

## 2. Tools

| Tool | Version | Check |
|---|---|---|
| git | any recent | `git --version` |
| uv | recent | `uv --version` ([install](https://docs.astral.sh/uv/getting-started/installation/)) |
| Node.js | 22 (see `web/.node-version`) | `node --version` |
| GitHub CLI | recent, signed in | `gh auth status` |
| jq | any | `jq --version` (used by `.agents/scripts/pr.sh`) |
| make, bash | any | `make --version` |
| Docker | optional, for `make tla` | `docker info` |

### Per operating system

- **macOS**: everything installs with Homebrew (`brew install uv node@22 gh jq`).
- **Linux**: use your package manager for git, make, jq and gh; uv and Node from their installers.
- **Windows**: use **WSL2** (Ubuntu) and clone inside the WSL file system; the Makefile and
  scripts expect bash. Working natively instead? Enable symlinks
  (`git config --global core.symlinks true` with Developer Mode on) before cloning; if they
  still fail, `make link-agents` replaces them with directory junctions.

## 3. Clone and set up

```bash
gh repo clone montanon/agentic-infra
cd agentic-infra
make setup        # Python + web deps, the pre-push hook, the .claude/ links, a local .env
make check        # every gate CI runs; it must pass on a fresh clone
```

Confirm the pre-push hook: `git config core.hooksPath` prints `.githooks`.

Run the app:

```bash
make dev-api      # http://localhost:8000/docs
make dev-web      # http://localhost:5173 (in a second terminal)
```

## 4. Connect your agent

**Claude Code.** Open the repository folder, then:
1. `/skills`: you should see `shape-epic`, `split-issues`, `implement-issue`, `red-test-fix`,
   `review-pr`, `ship`, `adr`, `tla-spec`, `handoff`, `corpus`, `corpus-ingest`, `research-first`.
2. `/mcp`: sign in to Linear (the server is declared in `.mcp.json`; your own account, no token
   in the repository).

**Codex.** Open the repository and trust the project when asked (the project config only loads
for trusted projects). Then `/hooks` to approve the project hooks (the push and merge guard and
the Python formatter), and `/skills` to check the skills are listed. Sign in to the Linear MCP
server declared in `.codex/config.toml`.

**Other tools** (Cursor, Copilot, Gemini): they read `AGENTS.md`. Point them at
`.agents/skills/` if they support skills. CI enforces the same gates whatever tool you use.

## 5. How we work

```
idea ──shape-epic──▶ Linear project ──split-issues──▶ issues
issue ──implement-issue──▶ branch + tests + code ──ship──▶ PR READY ──▶ a human merges
bug  ──red-test-fix──▶ failing test first, then the fix (fix/<issue-id>-slug)
```

- **One issue, one branch, one PR.** Branch names carry the Linear id: `feat/asi-42-short-slug`,
  `fix/asi-43-short-slug`. Linear links the PR automatically. Do not use Linear's suggested
  `user/asi-42-...` name as is: the `fix/` prefix is what makes CI run the red-first check.
- **PR body** starts with `Fixes ASI-42` and follows the template.
- **Ready** means `bash .agents/scripts/pr.sh ready <PR>` prints `READY #<PR>`: open, current with
  `main`, every check green, every review thread resolved.
- **Merging** is done by a person, never by an agent.
- **Decisions** that are expensive to reverse get an ADR (`docs/adr/`, skill `adr`).
- **Facts** about the event, sponsors or the SEIA come from the `corpus` skill; add new ones with
  `corpus-ingest`.

A complete worked example, from Linear project to ready PR: Linear project "agentic-infra dry
run: robust item names", issue ASI-23 and its pull request (#4 on GitHub). It shows the
red-first check rejecting a weak test, then passing on a test that reproduces the bug.

## 6. Your first PR

1. In Linear, pick an issue assigned to you (or ask for one) and move it to In Progress.
2. Ask your agent: "Implement ASI-NN" (it loads `implement-issue`), or do it yourself:
   ```bash
   git fetch origin && git switch -c feat/asi-nn-short-slug origin/main
   # write the test, see it fail, make it pass
   make check
   git push -u origin HEAD
   gh pr create --fill
   ```
3. Run `bash .agents/scripts/pr.sh ready <PR>` until it prints `READY`, and ask for a review.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| A formatting or lint error reached CI | The pre-push hook is not installed: `make setup` (check `git config core.hooksPath`) |
| `.claude/skills` is a small text file, or the agent sees no skills | `make link-agents` |
| The `red-first` job did not run on a bug fix | The branch must start with `fix/`, or label the PR `bug` |
| `red-first` says the tests pass on the base | Your test does not reproduce the bug; change the test, not the code (skill `red-test-fix`) |
| `contracts` fails on API drift | `make gen-api` and commit both generated files |
| `alembic: expected 1 head` | `uv run alembic merge heads -m "merge heads"` |
| `ModuleNotFoundError: No module named 'app'` running a script | Run it as a module: `uv run python -m scripts.<name>` |
| npm `ERESOLVE` on install | Do not force it; see `.agents/skills/corpus/stack/versions.md` (TypeScript is pinned for a reason) |
| `make tla` cannot find Java | Start Docker, or install Java 11+ and run `TLA_DOCKER=0 make tla` |
| `pr.sh` fails | `gh auth status` and `jq --version` |

More known issues: `.agents/skills/corpus/stack/pitfalls.md`.

## 8. Hackathon weekend (5-6 December)

Full schedule: `.agents/skills/corpus/hackathon/schedule.md`. Building runs from Saturday 17:30
to **Sunday 13:00** (submission deadline).

| When | Do |
|---|---|
| Before Saturday | Everyone completes sections 1-6; one practice PR each |
| Saturday 16:00-17:30 | Kickoff and track presentation: run `/corpus kickoff` to record the rules; shape the epic in Linear (`shape-epic`) |
| Saturday 17:30-19:30 | Split into issues (`split-issues`); build the walking skeleton end to end first |
| Saturday night | Parallel issues, one agent and one branch each; small PRs; review each other's |
| Sunday 10:00 | Feature freeze: only fixes and the demo path |
| Sunday 12:30 | Submission ready; 13:00 deadline |
| Sunday 13:45 | Live demo at the table: rehearse it once before |

Suggested roles: one **driver** per issue (person plus agent), one **reviewer** who merges, one
**demo owner** who keeps the demo path working from Saturday night on.
