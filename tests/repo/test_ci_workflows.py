"""TLA+ runs only when its files change, every other CI job always runs, and none of them on `dev` (ADR-0015)."""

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


def test_what_enters_dev_is_not_checked_twice() -> None:
    """Its pull request was already up to date and green (ADR-0015)."""
    workflows = sorted(WORKFLOWS.glob("*.yml"))
    assert workflows
    for workflow in workflows:
        triggers, _ = _workflow(workflow.name)
        assert re.findall(r"^ +branches.*$", triggers, re.MULTILINE) == ["    branches: [main]"], workflow.name
        assert "\n  push:\n    branches: [main]\n" in triggers, workflow.name
        assert re.search(r"^  pull_request:$", triggers, re.MULTILINE), workflow.name
