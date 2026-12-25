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

import pytest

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


HIDDEN = [
    # The line goes on in the next one.
    "gh pr \\\nmerge 3 --squash",
    "gh pr mer\\\nge 3 --squash",
    f"{PR_MERGE} 3 \\\n  --merge \\\n  --match-head-commit {SHA}",
    f"{PUSH} -f origin \\\nmain",
    f"{PUSH} \\\n  --force \\\n  origin main",
    f"bash -c '{PUSH} -f origin \\\nmain'",
    # The first line of a heredoc goes on too: what follows is not its body.
    f"cat <<E > notes.txt \\\n&& {PUSH} -f origin main\nnotes\nE",
    # Code that a shell reads from a heredoc.
    "bash <<E\ngh pr \\\nmerge 3\nE",
    # A comment ends with its line.
    f"# bring it up to date\n{PUSH} -f origin main",
    f"git fetch  # first\n{PUSH} -f origin main",
    f"# it ends in a backslash \\\n{PUSH} -f origin main",
    f"# don't\n{PUSH} -f origin main",
    # What looks like a heredoc and is not one.
    f"echo '<<E'\n{PUSH} -f origin main",
    f"cat <<<E\n{PUSH} -f origin main\nE",
    f"echo $((1<<N))\n{PUSH} -f origin main",
]


@pytest.mark.parametrize("command", HIDDEN)
def test_another_spelling_does_not_hide_a_push_or_a_merge(command: str) -> None:
    assert _refusal(command), command


@pytest.mark.parametrize("tail", ["2>&1", "2>&1 | tail -3", "2>/dev/null", "> log 2>&1"])
def test_a_redirection_is_not_taken_for_the_branch(tail: str) -> None:
    command = f"{PUSH} --force origin {tail}"
    assert _refusal(command, branch="main"), command
    assert _refusal(command, branch="feat/work") is None, command


HARMLESS = [
    f"{PUSH} -u origin \\\n  feat/work",
    f"# never {PUSH} -f origin main\ngit status",
    f"git status  # and not {PUSH} -f origin main",
    f"cat <<'E' > notes.md\nnever {PUSH} -f origin main \\\nnor {PR_MERGE} 3\nE",
    f"cat <<A; cat <<B\n{PUSH} -f origin main\nA\n{PUSH} -f origin main\nB\ngit status",
    f"echo 'a \\\n {PUSH} -f origin main'",
    "echo a#b $# ${#x}; git status",
]


@pytest.mark.parametrize("command", HARMLESS)
def test_what_is_only_text_or_an_ordinary_push_passes(command: str) -> None:
    assert _refusal(command) is None, command


BEHIND_A_WRAPPER = [
    # The value of an option of the wrapper has the name of a program.
    f"sudo -u node {PUSH} -f origin main",
    f"sudo -u git {PUSH} -f origin main",
    f"sudo -u node {PR_MERGE} 3 --squash",
    f"doas -u node {PUSH} -f origin main",
    f"flock /tmp/lock {PUSH} -f origin main",
]


@pytest.mark.parametrize("command", BEHIND_A_WRAPPER)
def test_the_options_of_a_wrapper_do_not_hide_a_push_or_a_merge(command: str) -> None:
    assert _refusal(command), command


@pytest.mark.parametrize(
    "command",
    [
        f"sudo -u node {PUSH} origin feat/work",
        "timeout 60 node build.js && git log",
    ],
)
def test_an_ordinary_command_behind_a_wrapper_passes(command: str) -> None:
    assert _refusal(command) is None, command


@pytest.mark.parametrize(
    "command",
    ["grep -rn pr merge docs", "rg stack merge docs", "git log --grep pr merge", "git grep -n pr merge"],
)
def test_looking_for_the_words_of_a_merge_passes(command: str) -> None:
    assert _refusal(command) is None, command


@pytest.mark.parametrize(
    "command",
    [
        f"grep -q x notes.md && {PR_MERGE} 3",
        f"git grep x | xargs -I X {PR_MERGE} X",
        f"git bisect run {PR_MERGE} 3",
        f"git submodule foreach {PR_MERGE} 3",
        f"echo {PR_MERGE} 3 | xargs -I X sh -c X",
    ],
)
def test_a_merge_next_to_a_search_is_still_judged(command: str) -> None:
    assert _refusal(command), command


TAKES_OVER = [
    f"sudo -u root {RUN} {ALL} img",
    f"timeout -s KILL 60 {RUN} {ALL} img",
    f"env -u FOO {RUN} {ALL} img",
    f"echo x | xargs -I X {RUN} {ALL} X",
    f"doas -u root {RUN} {ALL} img",
    f"nsenter -t 1 -m {RUN} {ALL} img",
    f"docker-compose run {ALL} api",
    f"podman-compose run {ALL} api",
    f"docker --context x run {ALL} img",
    f"docker container run {ALL} img",
    "docker run --privi\\\nleged img",
    f"{RUN} -itv /dev:/dev img",
    f"{RUN} -itv/dev:/dev img",
    f"{RUN} -v=/dev:/dev img",
    "docker create --mount=type=bind,source=/dev,target=/dev img",
    f"{RUN} --cap-add=NET_ADMIN,ALL img",
    f"{RUN} --device-cgroup-rule 'c *:* rwm' img",
    "podman run --systemd=always img",
    "podman run --systemd always img",
]


@pytest.mark.parametrize("command", TAKES_OVER)
def test_another_spelling_does_not_hide_a_container_that_takes_over(command: str) -> None:
    why = _refusal(command)
    assert why is not None and "whole system" in why, command


@pytest.mark.parametrize(
    "command",
    [
        f"sudo -u root {RUN} --rm img",
        f"{RUN} -itv /home/a/dev:/src img",
        f"{RUN} -it --env v /dev img",
        "docker-compose up -d db",
        "podman run --systemd=false img",
    ],
)
def test_ordinary_containers_still_run(command: str) -> None:
    assert _refusal(command) is None, command


@pytest.mark.parametrize(
    "command",
    [
        f'bash .agents/scripts/pr.sh reply-resolve 5 T_1 "Fixed: {RUN} {ALL} is refused now"',
        f"timeout 60 gh pr comment 5 --body 'the guard refuses {RUN} {ALL}'",
        f"env GIT_EDITOR=true git commit -m 'never {RUN} {ALL}'",
        f"timeout 30 grep -rn '{RUN} {ALL}' docs",
        f"sh scripts/note.sh 'no docker {ALL}'",
        f"bash -c \"grep -rn '{RUN} {ALL}' docs\"",
    ],
)
def test_a_text_that_names_such_a_container_passes(command: str) -> None:
    assert _refusal(command) is None, command


@pytest.mark.parametrize("command", [f"sudo -u git {RUN} {ALL} img", f"timeout 9 bash -c '{RUN} {ALL} img'"])
def test_the_name_of_a_user_is_not_a_program_that_takes_text(command: str) -> None:
    assert _refusal(command), command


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
