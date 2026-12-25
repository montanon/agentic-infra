"""Settings and files that follow Claude Code's current guidance.

https://code.claude.com/docs/en/best-practices, /hooks, /memory and /skills, read 2026-12-23.
"""

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))


def test_the_guard_also_blocks_when_it_crashes_or_hangs() -> None:
    """Without `onFailure`, Claude Code runs the command when the hook fails or times out (needs 2.1.295 or later)."""
    (hook,) = [h for entry in SETTINGS["hooks"]["PreToolUse"] for h in entry["hooks"]]
    assert "bash_guard.py" in hook["command"]
    assert hook["onFailure"] == "block"
    assert 0 < hook["timeout"] <= 60


def test_secrets_are_denied() -> None:
    deny = set(SETTINGS["permissions"]["deny"])
    names = ("./.env", "./.env.*", "./**/.env", "./**/.env.*", "./secrets/**")
    assert {f"Read({name})" for name in names} <= deny


def test_subagent_worktrees_start_from_the_current_branch() -> None:
    """The default is the remote's default branch, without the acceptance tests that the planner just committed."""
    assert SETTINGS["worktree"]["baseRef"] == "head"


def test_agent_instructions_stay_short() -> None:
    """Every session loads both files; past 200 lines agents follow them less."""
    lines = [len((ROOT / f).read_text(encoding="utf-8").splitlines()) for f in ("AGENTS.md", "CLAUDE.md")]
    assert sum(lines) < 200


def test_the_design_lens_cannot_edit() -> None:
    text = (ROOT / ".agents" / "agents" / "review-design.md").read_text(encoding="utf-8")
    tools = re.search(r"^tools: (.+)$", text, re.MULTILINE)
    assert tools is not None
    assert set(tools.group(1).split(", ")) == {"Read", "Grep", "Glob"}
