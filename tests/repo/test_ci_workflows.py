"""TLA+ runs only when its files change; every other CI job always runs."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"
TLA_PATHS = ["specs/**", "scripts/checks/tla_check.sh", ".github/workflows/tla.yml"]


def _workflow(name: str) -> tuple[str, str]:
    """(triggers, jobs) of a workflow, as text."""
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    triggers, jobs = text.split("\njobs:\n")
    return triggers, jobs


def _jobs(jobs: str) -> set[str]:
    return set(re.findall(r"^  ([a-z][a-z-]*):$", jobs, re.MULTILINE))


def test_the_other_jobs_run_on_every_change() -> None:
    """They can be required checks of `main` and `dev`: filtered by path, they would block a PR forever."""
    triggers, jobs = _workflow("ci.yml")
    assert _jobs(jobs) == {"python", "web", "contracts", "red-first", "gitleaks"}
    assert "paths" not in triggers


def test_the_slow_job_runs_only_when_its_files_change() -> None:
    triggers, jobs = _workflow("tla.yml")
    assert _jobs(jobs) == {"tla"}
    push, pull_request = triggers.split("  pull_request:\n")
    assert "branches: [main]" in push
    for event in (push, pull_request):
        assert re.findall(r'^      - "(.+)"$', event, re.MULTILINE) == TLA_PATHS
