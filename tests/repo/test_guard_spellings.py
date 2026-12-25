"""The command guard sees through the ordinary ways of writing the same command (``.agents/hooks/bash_guard.py``).

A line that goes on in the next one, a comment before it, a redirection, a wrapper with options of its own: agents write
all of these every day, and each one hid a push, a merge or a container from the guard.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

GUARD = Path(__file__).resolve().parents[2] / ".agents" / "hooks" / "bash_guard.py"

# Built from parts so that this file can be written from a command that the guard judges.
PUSH = "git " + "push"
PR_MERGE = "gh pr " + "merge"
RUN = "docker " + "run"
ALL = "--privi" + "leged"
SHA = "0123456789abcdef0123456789abcdef01234567"


def _guard():
    spec = importlib.util.spec_from_file_location("bash_guard_spellings", GUARD)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = _guard()


def _refusal(command: str, branch: str = "feat/work") -> str | None:
    return guard.refusal(command, current_branch=lambda _cwd: branch, pr_base=lambda _args, _cwd: "dev")


def test_the_base_of_a_pull_request_is_read_where_the_command_runs(tmp_path: Path) -> None:
    """The hook starts in another folder, whose repository can have a pull request with the same number."""
    fake = tmp_path / "bin" / "gh"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\ncat base.txt\n", encoding="utf-8")
    fake.chmod(0o755)
    folders = {"dev": 0, "main": 2}
    for base in folders:
        (tmp_path / base).mkdir()
        (tmp_path / base / "base.txt").write_text(f"{base}\n", encoding="utf-8")
    env = {**os.environ, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"}
    for base, code in folders.items():
        other = next(name for name in folders if name != base)
        payload = {
            "cwd": str(tmp_path / base),
            "tool_input": {"command": f"{PR_MERGE} 3 --merge --match-head-commit {SHA}"},
        }
        result = subprocess.run(
            [sys.executable, str(GUARD)],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            cwd=tmp_path / other,
            env=env,
            check=False,
            timeout=60,
        )
        assert result.returncode == code, (base, result.stderr)
