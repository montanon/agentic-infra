"""Every agent tool reaches the one copy of skills, rules and hooks in .agents/.

Copies drift; adapters do not. Claude Code reads .claude/ (symlinks + settings.json), Codex reads
AGENTS.md, .agents/skills and .codex/, Devin reads AGENTS.md, .agents/skills and .agents/agents,
Kiro reads AGENTS.md, .kiro/skills (a link) and .kiro/agents (generated), and other tools read
AGENTS.md. These tests fail when an adapter stops pointing at .agents/.
"""

import json
import os
import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
AGENTS = ROOT / ".agents"


@pytest.mark.parametrize(
    ("tool", "name"), [(".claude", "skills"), (".claude", "rules"), (".claude", "agents"), (".kiro", "skills")]
)
def test_tool_dirs_are_symlinks_into_agents(tool: str, name: str) -> None:
    link = ROOT / tool / name
    assert link.is_symlink() or link.is_junction(), f"{tool}/{name} must link into .agents/: run `make link-agents`"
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
        ".agents/hooks/field_guide.py",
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


# What Devin CLI sends a PreToolUse hook for a shell command, recorded from a real session
# (ICK-8). Devin loads .claude/settings.json hooks but keeps their `Bash` matcher, which never
# matches its shell tool `exec`, so the guard needs its own Devin entry.
DEVIN_EXEC_PAYLOAD = {
    "hook_event_name": "PreToolUse",
    "tool_name": "exec",
    "tool_input": {"command": "python3 -c \"print('git push --dry-run')\""},
    "session_id": "test",
}


def _devin_exec_hooks() -> list[str]:
    config = json.loads((ROOT / ".devin" / "hooks.v1.json").read_text(encoding="utf-8"))
    return [
        hook["command"]
        for entry in config["PreToolUse"]
        if re.search(entry.get("matcher", ".*"), "exec")
        for hook in entry["hooks"]
    ]


def test_devin_runs_the_guard_on_its_exec_tool() -> None:
    assert any(".agents/hooks/bash_guard.py" in command for command in _devin_exec_hooks())


def test_devin_guard_blocks_with_the_payload_devin_sends() -> None:
    env = {**os.environ, "DEVIN_PROJECT_DIR": str(ROOT), "CLAUDE_PROJECT_DIR": str(ROOT)}
    guards = [c for c in _devin_exec_hooks() if ".agents/hooks/bash_guard.py" in c]
    assert guards
    for command in guards:
        result = subprocess.run(
            ["bash", "-c", command],
            input=json.dumps(DEVIN_EXEC_PAYLOAD),
            capture_output=True,
            text=True,
            env=env,
            cwd=ROOT,
            check=False,
        )
        assert result.returncode == 2, result.stdout + result.stderr


def _devin_post_hooks(tool: str) -> list[str]:
    config = json.loads((ROOT / ".devin" / "hooks.v1.json").read_text(encoding="utf-8"))
    return [
        hook["command"]
        for entry in config.get("PostToolUse", [])
        if re.search(entry.get("matcher", ".*"), tool)
        for hook in entry["hooks"]
    ]


@pytest.mark.parametrize("tool", ["write", "edit"])
def test_devin_formats_python_after_its_file_tools(tool: str) -> None:
    assert any(".agents/hooks/ruff_on_edit.py" in c for c in _devin_post_hooks(tool))


def test_devin_does_not_run_the_formatter_after_a_read() -> None:
    assert not any(".agents/hooks/ruff_on_edit.py" in c for c in _devin_post_hooks("read"))


@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is required")
def test_devin_formatter_reports_lint_with_the_payload_devin_sends(tmp_path: Path) -> None:
    # Recorded from a real Devin CLI `edit` (ICK-10): same `file_path` field as Claude Code.
    target = ROOT / "scripts" / f"zz_devin_ruff_probe_{tmp_path.name}.py"
    target.write_text('"""Probe."""\n\nimport os\nx=1', encoding="utf-8")
    payload = {
        "hook_event_name": "PostToolUse",
        "tool_name": "edit",
        "tool_input": {"file_path": str(target), "old_string": "x=1", "new_string": "x=1"},
        "session_id": "test",
    }
    env = {**os.environ, "DEVIN_PROJECT_DIR": str(ROOT), "CLAUDE_PROJECT_DIR": str(ROOT)}
    commands = [c for c in _devin_post_hooks("edit") if ".agents/hooks/ruff_on_edit.py" in c]
    assert commands
    try:
        for command in commands:
            result = subprocess.run(
                ["bash", "-c", command],
                input=json.dumps(payload),
                capture_output=True,
                text=True,
                env=env,
                cwd=ROOT,
                check=False,
            )
            assert result.returncode == 2, result.stdout + result.stderr
            assert "F401" in result.stderr
        assert target.read_text(encoding="utf-8").endswith("x = 1\n"), "ruff format did not run"
    finally:
        target.unlink(missing_ok=True)


def test_codex_kiro_and_claude_declare_the_same_mcp_servers() -> None:
    codex = tomllib.loads((ROOT / ".codex" / "config.toml").read_text(encoding="utf-8"))
    claude = json.loads((ROOT / ".mcp.json").read_text(encoding="utf-8"))
    kiro = json.loads((ROOT / ".kiro" / "settings" / "mcp.json").read_text(encoding="utf-8"))
    # Hooks are on by default in Codex; the project must not switch them off.
    assert codex.get("features", {}).get("hooks", True) is True
    codex_urls = {name: server.get("url") for name, server in codex["mcp_servers"].items()}
    claude_urls = {name: server.get("url") for name, server in claude["mcpServers"].items()}
    kiro_urls = {name: server.get("url") for name, server in kiro["mcpServers"].items()}
    assert codex_urls == claude_urls == kiro_urls


# Local-only entries Claude Code writes under .claude/: never committed (see .gitignore).
# `worktrees` holds the subagent worktrees of `isolation: "worktree"` (ICK-12).
CLAUDE_LOCAL = {"settings.local.json", "worktrees"}


def test_no_agent_files_left_outside_agents() -> None:
    claude = ROOT / ".claude"
    stray = [
        p.name for p in claude.iterdir() if p.name not in {"settings.json", "skills", "rules", "agents"} | CLAUDE_LOCAL
    ]
    assert stray == [], f"keep agent files in .agents/, not .claude/: {stray}"


@pytest.mark.parametrize("name", sorted(CLAUDE_LOCAL))
def test_claude_local_entries_are_never_committed(name: str) -> None:
    probe = f".claude/{name}/agent-probe/file.py" if name == "worktrees" else f".claude/{name}"
    result = subprocess.run(["git", "check-ignore", "-q", probe], cwd=ROOT, check=False)
    assert result.returncode == 0, f"{probe} must be git-ignored"


def test_agents_md_fits_in_what_devin_injects() -> None:
    """Devin cloud injects only the first 16 KiB of AGENTS.md; the rest is read on demand."""
    assert (ROOT / "AGENTS.md").stat().st_size < 16 * 1024


def test_kiro_agents_are_generated_from_the_shared_ones() -> None:
    from scripts import sync_agents

    assert sync_agents.stale() == [], "run `make sync-agents`"


def test_kiro_steering_includes_the_field_guide() -> None:
    steering = (ROOT / ".kiro" / "steering" / "field-guide.md").read_text(encoding="utf-8")
    assert steering.startswith("---\ninclusion: always\n---")
    assert "#[[file:docs/field-guide/index.md]]" in steering
