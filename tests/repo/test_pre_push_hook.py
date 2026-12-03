"""``.githooks/pre-push`` refuses pushes to the protected branches before running any check.

A branch created with ``git switch -c <branch> origin/main`` tracks ``origin/main``, so a plain
``git push`` (or an editor's Sync button) lands on ``main`` without a PR. The hook is the last
local stop. Git feeds it ``<local ref> <local sha> <remote ref> <remote sha>`` lines on stdin.

``make`` is replaced by a stub on ``PATH`` that records it ran: the real ``check-fast`` runs
pytest, which would run this test again.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
HOOK = REPO_ROOT / ".githooks" / "pre-push"
SHA = "1" * 40
ZERO = "0" * 40


def _push(
    tmp_path: Path, remote_ref: str, local_ref: str = "refs/heads/feat/x"
) -> tuple[subprocess.CompletedProcess[str], bool]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    ran = tmp_path / "make-ran"
    make = bin_dir / "make"
    make.write_text(f"#!/usr/bin/env bash\ntouch {ran}\n", encoding="utf-8")
    make.chmod(0o755)
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}"}
    stdin = f"{local_ref} {SHA} {remote_ref} {ZERO}\n"
    result = subprocess.run(
        ["bash", str(HOOK), "origin", "git@example.com:o/r.git"],
        input=stdin,
        capture_output=True,
        text=True,
        env=env,
        cwd=REPO_ROOT,
        check=False,
    )
    return result, ran.exists()


@pytest.mark.parametrize("branch", ["main", "master", "dev"])
def test_a_push_to_a_protected_branch_is_refused_before_the_checks(tmp_path: Path, branch: str) -> None:
    result, make_ran = _push(tmp_path, f"refs/heads/{branch}")
    assert result.returncode != 0, result.stdout + result.stderr
    assert "pull request" in result.stderr
    assert not make_ran


def test_deleting_a_protected_branch_is_refused(tmp_path: Path) -> None:
    result, _ = _push(tmp_path, "refs/heads/main", local_ref="(delete)")
    assert result.returncode != 0


def test_a_push_to_a_feature_branch_runs_the_checks(tmp_path: Path) -> None:
    result, make_ran = _push(tmp_path, "refs/heads/feat/x")
    assert result.returncode == 0, result.stdout + result.stderr
    assert make_ran
