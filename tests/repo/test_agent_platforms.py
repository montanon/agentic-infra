"""Every agent tool reaches the one copy of skills, rules and hooks in .agents/.

Copies drift; adapters do not. Claude Code reads .claude/ (symlinks + settings.json), Codex reads
AGENTS.md, .agents/skills and .codex/, and other tools read AGENTS.md. These tests fail when an
adapter stops pointing at .agents/.
"""

import json
import re
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / ".agents"


@pytest.mark.parametrize("name", ["skills", "rules"])
def test_claude_dirs_are_symlinks_into_agents(name: str) -> None:
    link = ROOT / ".claude" / name
    assert link.is_symlink() or link.is_junction(), f".claude/{name} must link into .agents/: run `make link-agents`"
    assert link.resolve() == (AGENTS / name).resolve()


def test_agents_md_is_the_instructions_and_claude_md_imports_it() -> None:
    agents_md = ROOT / "AGENTS.md"
    assert agents_md.is_file()
    assert not agents_md.is_symlink()
    assert re.search(r"^## (\d+\. )?Hard rules$", agents_md.read_text(encoding="utf-8"), re.MULTILINE)
    assert re.search(r"^@AGENTS\.md$", (ROOT / "CLAUDE.md").read_text(encoding="utf-8"), re.MULTILINE)


def _hook_scripts(config: dict[str, object]) -> list[str]:
    return re.findall(r"\.agents/hooks/[\w.]+\.py", json.dumps(config))


def test_claude_hooks_run_scripts_in_agents() -> None:
    settings = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    scripts = _hook_scripts(settings["hooks"])
    assert sorted(set(scripts)) == [
        ".agents/hooks/bash_guard.py",
        ".agents/hooks/ready_claim_gate.py",
        ".agents/hooks/ruff_on_edit.py",
    ]
    assert all((ROOT / s).is_file() for s in scripts)


def test_codex_hooks_run_the_same_guard_and_formatter() -> None:
    hooks = json.loads((ROOT / ".codex" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
    pre, post = json.dumps(hooks["PreToolUse"]), json.dumps(hooks["PostToolUse"])
    assert ".agents/hooks/bash_guard.py" in pre
    assert ".agents/hooks/ruff_on_edit.py" in post
    assert "--codex" in post
    assert all((ROOT / s).is_file() for s in _hook_scripts(hooks))


def test_codex_and_claude_declare_the_same_mcp_servers() -> None:
    codex = tomllib.loads((ROOT / ".codex" / "config.toml").read_text(encoding="utf-8"))
    claude = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
    # Hooks are on by default in Codex; the project must not switch them off.
    assert codex.get("features", {}).get("hooks", True) is True
    codex_urls = {name: server.get("url") for name, server in codex["mcp_servers"].items()}
    claude_urls = {name: server.get("url") for name, server in claude["mcpServers"].items()}
    assert codex_urls == claude_urls


def test_no_agent_files_left_outside_agents() -> None:
    claude = ROOT / ".claude"
    stray = [
        p.name for p in claude.iterdir() if p.name not in {"settings.json", "settings.local.json", "skills", "rules"}
    ]
    assert stray == [], f"keep agent files in .agents/, not .claude/: {stray}"
