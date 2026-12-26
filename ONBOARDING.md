# Onboarding

From nothing to your first merged pull request, in about 30 minutes. Agents: read
[AGENTS.md](AGENTS.md) instead.

**This is for real development of a product that will be kept, and it is slow on purpose**
(ADR 0013): every change has an issue, tests first, an independent review, all the checks and one
merge at a time. In one project that grew from this base, each push took some 10 minutes of checks on
the computer and another 12 in CI, and each merge into `dev` 20 to 25 minutes; on the fresh base it is
a few minutes at most. For a hackathon, read
[If you have two days](docs/hackathon-mode.md) first: this base does not fit one as it is.

## 1. Accounts

| Account | Why | How |
|---|---|---|
| GitHub | Push branches, open PRs | Ask to be added as a collaborator on the repository (or work from a fork) |
| Linear | Issues and projects | Ask for an invite to the team's workspace |
| Claude Code, Codex, Devin and/or Kiro | The agents | Your own subscription; the planner role wants Opus access |

## 2. Tools

| Tool | Version | Check |
|---|---|---|
| git | any recent | `git --version` |
| uv | recent | `uv --version` ([install](https://docs.astral.sh/uv/getting-started/installation/)) |
| Node.js | 22 (see `web/.node-version`) | `node --version` |
| GitHub CLI | 2.90+, signed in (Ubuntu's package is older: use GitHub's apt repository) | `gh --version`, `gh auth status` |
| jq | any | `jq --version` (used by `.agents/scripts/pr.sh`) |
| gh-stack | latest; needs `gh` 2.90+ and Git 2.36+ | `gh extension install github/gh-stack`, then `gh stack --help` (the swarm ships stacks) |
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
make check        # almost all that CI runs; it must pass on a fresh clone
```

Confirm the pre-push hook: `git config core.hooksPath` prints `.githooks`.

Run the app:

```bash
make dev-api      # http://localhost:8000/docs
make dev-web      # http://localhost:5173 (in a second terminal)
```

## 4. Connect your agent

What each tool reads. The source is always `.agents/`:

| Tool | Instructions | Skills | Hooks |
|---|---|---|---|
| Claude Code | `CLAUDE.md` imports `AGENTS.md` | `.claude/skills` → `.agents/skills` | `.claude/settings.json` runs `.agents/hooks/` |
| Codex | `AGENTS.md` | `.agents/skills` (native) | `.codex/hooks.json` runs `.agents/hooks/` |
| Devin (CLI, cloud) | `AGENTS.md` (first 16 KiB injected); rules via generated `.devin/rules/` globs | `.agents/skills`; subagents in `.agents/agents` | CLI: `.devin/hooks.v1.json` (guard on `exec`, ruff on `edit`/`write`, ready-gate on `Stop`); field-guide via `.claude` import; permissions in `.devin/config.json` |
| Kiro | `AGENTS.md`; `.kiro/steering/` | `.kiro/skills` → `.agents/skills`; `.kiro/agents` generated | none yet; CI enforces the gates |
| Others | `AGENTS.md` | point the tool at `.agents/skills` if it supports skills | CI enforces the same gates |

**Claude Code.** Open the repository folder, then:
1. `/skills`: you should see `shape-epic`, `split-issues`, `implement-issue`, `red-test-fix`,
   `review-pr`, `hand-over`, `adr`, `design`, `tla-spec`, `handoff`, `corpus`, `corpus-ingest`, `swarm`,
   `research-first`.
2. `/mcp`: sign in to Linear (the server is declared in `.mcp.json`; your own account, no token
   in the repository).
3. `/agents`: you should see `swarm-planner` (opus), `swarm-worker` (sonnet),
   `swarm-reconciler`, `review-diff`, `review-codebase` and `review-design`. A new session also
   shows the field guide (`docs/field-guide/index.md`) in its context.

**Codex.** Open the repository and trust the project when asked (the project config only loads
for trusted projects). Then `/hooks` to approve the project hooks (the push and merge guard and
the Python formatter), and `/skills` to check the skills are listed. Sign in to the Linear MCP
server declared in `.codex/config.toml`.

**Devin.** It reads `AGENTS.md`, the skills in `.agents/skills/` and, in the CLI, the
subagents in `.agents/agents/`, the hooks in `.claude/settings.json` and `.devin/hooks.v1.json`,
and the MCP server in `.mcp.json` (`devin mcp login linear` to sign in). Devin keeps Claude's
matchers (`Bash`, `Edit|Write`), which never match its tools `exec`, `edit` and `write`, so the
push and merge guard and the ruff formatter are wired again in `.devin/hooks.v1.json`. Check with `devin doctor` and `/hooks`. Its subagents share your
checkout: the `swarm` skill gives each worker its own worktree. In the cloud, run the `swarm`
workers as managed Devins on the Lite tier. Devin Review follows `REVIEW.md`.

**Kiro.** It reads `AGENTS.md` and `.kiro/` in the repository: the skills (a link to
`.agents/skills/`), the subagents generated by `make sync-agents`, the field guide through
`.kiro/steering/`, and the Linear MCP server in `.kiro/settings/mcp.json`. Check with `/model`
that the ids in `scripts/sync_agents.py` exist on your plan.

**Other tools** (Cursor, Copilot, Gemini): they read `AGENTS.md`. Point them at
`.agents/skills/` if they support skills. CI enforces the same gates whatever tool you use.

## 5. How we work

```
idea ──shape-epic──▶ Linear project ──split-issues──▶ issues
new screen or flow ──design──▶ every state, and DESIGN.md if it changes, before the code
new look ──design──▶ a person chooses on a render ──▶ DESIGN.md + ADR
issue ──implement-issue──▶ branch + tests + code + review ──hand-over──▶ PR READY ──▶ a human merges
issue L ────swarm──▶ planner (Opus) + 2-3 workers (Sonnet) + review lenses ──hand-over──▶ stack READY (one PR per task)
bug  ──red-test-fix──▶ failing test first, then the fix (fix/<issue-id>-slug)
```

- **One issue, one branch, one PR**, except what is approved at the same time, which enters in one
  push (ADR 0015). Branch names carry the Linear id: `feat/asi-42-short-slug`,
  `fix/asi-43-short-slug`. Linear links the PR automatically. Do not use Linear's suggested
  `user/asi-42-...` name as is: the `fix/` prefix is what makes CI run the red-first check.
- **PR body** starts with `Fixes ASI-42` and follows the template.
- **Ready** means `bash .agents/scripts/pr.sh ready <PR>` prints `READY #<PR>`: open, current with
  its base, every check green, every review thread resolved.
- **Branches** (ADR 0011): every branch starts from `origin/dev` and its PR targets `dev`.
  `main` only changes through a `dev → main` PR that a person opens and merges when `dev` is
  green and the demo works.
- **Push once**, when it is finished and reviewed: each push starts CI (ADR 0015). In this public
  repository CI is free and it costs time; in a private project it also costs money.
- **Merging** is done by a person. ADR 0014 offers, off by default, that agents merge their own
  ready PRs into `dev`, and says how to turn it on and off. The author may merge their own PR once
  `pr.sh ready` prints `READY` (CI green, review lens done); ask someone for a look when the
  change touches shared files.
- **Stacks** (L issues, ADR 0010): the swarm opens one PR per task, each based on the one
  below; review them layer by layer. `bash .agents/scripts/pr.sh ready-stack <top PR>` must
  print `READY` for every layer. Then a person merges the top PR (web or
  `gh stack merge <top PR>`): one merge lands the whole stack. Merging a lower layer first is
  optional; it lands that layer and the ones below, and the layers above are rebased and
  retargeted. Only people merge stacks; the hooks block agents from it.
- **Size decides the tool**: S and M issues with one agent (`implement-issue`), L with `swarm`.
- **Decisions** that are expensive to reverse get an ADR (`docs/adr/`, skill `adr`).
- **Design** is decided the same way (ADR 0016): `DESIGN.md` says what the product looks like and why, and
  `web/src/styles/tokens.css` has the values. Yours starts as an example: replace it with the skill `design`
  before the first real screen.
- **Facts** about the event, sponsors or the SEIA come from the `corpus` skill; add new ones with
  `corpus-ingest`.

A complete worked example, from Linear project to ready PR: Linear project "agentic-infra dry
run: robust item names", issue ASI-23 and its pull request (#4 on GitHub). It shows the
red-first check rejecting a weak test, then passing on a test that reproduces the bug.

## 6. Your first PR

1. In Linear, pick an issue assigned to you (or ask for one) and move it to In Progress.
2. Ask your agent: "Implement ASI-NN" (it loads `implement-issue`), or do it yourself:
   ```bash
   git fetch origin && git switch -c feat/asi-nn-short-slug origin/dev
   # write the test, see it fail, make it pass
   make check
   # ask your agent for the review (`review-diff`) and fix what it finds; then push once
   git push -u origin HEAD
   gh pr create --base dev --fill
   ```
3. Run `bash .agents/scripts/pr.sh ready <PR>` until it prints `READY`, and ask a person to merge it.

## 7. Troubleshooting

| Symptom | Fix |
|---|---|
| A formatting or lint error reached CI | The pre-push hook is not installed: `make setup` (check `git config core.hooksPath`) |
| `.claude/skills` is a small text file, or the agent sees no skills | `make link-agents` |
| The `red-first` job did not run on a bug fix | The branch must start with `fix/`, or label the PR `bug` |
| `red-first` says the tests pass on the base | Your test does not reproduce the bug; change the test, not the code (skill `red-test-fix`) |
| `contracts` fails on API drift | `make gen-api` and commit both generated files |
| `design: … use a token` or `is not explained` | Put the colour in `web/src/styles/tokens.css` and its meaning in `DESIGN.md` |
| `alembic: expected 1 head` | `uv run alembic merge heads -m "merge heads"` |
| `ModuleNotFoundError: No module named 'app'` running a script | Run it as a module: `uv run python -m scripts.<name>` |
| npm `ERESOLVE` on install | Do not force it; see `.agents/skills/corpus/stack/versions.md` (TypeScript is pinned for a reason) |
| `make tla` cannot find Java | Start Docker, or install Java 11+ and run `TLA_DOCKER=0 make tla` |
| `pr.sh` fails | `gh auth status` and `jq --version` |

More known issues: `.agents/skills/corpus/stack/pitfalls.md`.
