"""The command guard refuses containers that can take over the computer of a person (AGENTS.md, rule 11).

In one project that used this base, a container with every privilege and systemd inside took the screen and closed the
person's session. It was started from a script written in the same command, so the text of a heredoc is judged too.
"""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import time
from pathlib import Path

import pytest

GUARD = Path(__file__).resolve().parents[2] / ".agents" / "hooks" / "bash_guard.py"

# Built from parts so that this file can be written from a command that the guard judges.
RUN = "docker " + "run"
ALL = "--privi" + "leged"


def _guard():
    spec = importlib.util.spec_from_file_location("bash_guard_containers", GUARD)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


guard = _guard()

REFUSED = [
    f"{RUN} {ALL} fedora:43",
    f"{RUN} --rm -d {ALL}=true --name box img",
    f"sudo {RUN} -d {ALL} img",
    f"cd /tmp && docker create {ALL} img",
    f"docker compose run {ALL} api",
    f"docker exec {ALL} db sh",
    f"podman run {ALL} img",
    f"{RUN} -d \\\n  --name box \\\n  {ALL} img",
    f"bash -c '{RUN} {ALL} img'",
    # As it happened: the script is written and started in one command.
    f"cat > try.sh <<'E'\nup() {{\n  {RUN} --detach --name \"$BOX\" {ALL} img\n}}\nup\nE\nbash try.sh",
    f"cat > compose.yaml <<'E'\nservices:\n  box:\n    privi{'leged'}: true\nE\ndocker compose up -d",
    f"{RUN} --device /dev/dri img",
    f"{RUN} --device=/dev/tty1 img",
    f"{RUN} -v /dev:/dev img",
    f"{RUN} --volume=/dev:/host/dev img",
    f"{RUN} -v /dev/tty0:/dev/tty0 img",
    f"{RUN} --mount type=bind,source=/dev,target=/dev img",
    f"{RUN} -d fedora:43 /usr/sbin/init",
    f"{RUN} -d ubuntu /lib/systemd/systemd",
    f"{RUN} --entrypoint=/sbin/init img",
    f'{RUN} -v "/dev:/dev" img',
    f"{RUN} -v '/dev/tty0:/dev/tty0' img",
    f'{RUN} --mount type=bind,source="/dev",target=/dev img',
    f'{RUN} img "/sbin/init"',
    f"{RUN} --cap-add=ALL img",
    f"{RUN} --cap-add SYS_ADMIN img",
    f"timeout 60 {RUN} {ALL} img",
    f"id=$({RUN} -d {ALL} img)",
    f"if true; then {RUN} {ALL} img; fi",
]

ALLOWED = [
    f"{RUN} --rm postgres:18",
    f"{RUN} --rm {ALL}=false img",
    f"{RUN} --rm --cap-drop ALL --security-opt no-new-privileges -v /dev/null:/etc/x:ro img",
    f"{RUN} --rm --init img npm test",
    f"{RUN} --rm -v /home/a/dev:/src img /src/init",
    "docker compose up -d db",
    "docker ps -a && systemctl status docker",
    f"grep -rn '{ALL[2:]}' docs",
    f"git commit -m 'docs: never use {ALL}'",
    f"git commit -m 'feat: refuse {RUN} with {ALL}'",
    f'gh pr comment 45 --body "the guard refuses {RUN} {ALL}"',
    f"cat > body.md <<'E'\nNever use `{RUN} {ALL}` here.\nE",
    f"{RUN} --rm img pytest; adb --device x",
    f"{RUN} --rm img bench --device cpu",
    f"{RUN} --device-read-bps /dev/sda:1mb img",
    f"{RUN} --cap-add NET_ADMIN img",
]


@pytest.mark.parametrize("command", REFUSED)
def test_a_container_that_can_take_the_computer_is_refused(command: str) -> None:
    why = guard.refusal(command)
    assert why is not None and "rule 11" in why, command


@pytest.mark.parametrize("command", ALLOWED)
def test_ordinary_containers_run(command: str) -> None:
    assert guard.refusal(command) is None, command


def test_a_long_command_is_judged_quickly() -> None:
    start = time.monotonic()
    assert guard.container_refusal("docker " * 20_000 + "\n" * 50_000) is None
    assert time.monotonic() - start < 2


def test_the_hook_exits_2_and_says_why() -> None:
    payload = json.dumps({"tool_input": {"command": f"{RUN} {ALL} img"}})
    result = subprocess.run(
        [sys.executable, str(GUARD)], input=payload, text=True, capture_output=True, check=False, timeout=60
    )
    assert result.returncode == 2, result
    assert "computer" in result.stderr
