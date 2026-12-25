"""Settings and files that follow Claude Code's current guidance.

https://code.claude.com/docs/en/best-practices, /hooks, /memory and /skills, read 2026-12-23.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_agent_instructions_stay_short() -> None:
    """Every session loads both files; past 200 lines agents follow them less."""
    lines = [len((ROOT / f).read_text(encoding="utf-8").splitlines()) for f in ("AGENTS.md", "CLAUDE.md")]
    assert sum(lines) < 200
