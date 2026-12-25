"""Repository-wide contracts that are cheap enough to run on every test run."""

from pathlib import Path

from scripts.checks import alembic_single_head, skills_check


def test_alembic_has_one_head() -> None:
    assert len(alembic_single_head.heads()) == 1


def test_every_skill_is_loadable() -> None:
    assert skills_check.main() == 0


def test_skill_name_must_match_folder(tmp_path: Path) -> None:
    skill = tmp_path / "good-name" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("---\nname: other\ndescription: x\n---\n[gone](missing.md)\n")
    errors = skills_check.check_skill(skill)
    assert any("must equal the folder name" in e for e in errors)
    assert any("missing file" in e for e in errors)


def test_a_skill_cannot_take_a_name_claude_code_reserves(tmp_path: Path) -> None:
    """Claude Code runs its own `/ship` and never loads a project skill with that name."""
    skill = tmp_path / "ship" / "SKILL.md"
    skill.parent.mkdir()
    skill.write_text("---\nname: ship\ndescription: d\n---\n", encoding="utf-8")
    assert skills_check.check_skill(skill) == [
        "ship/SKILL.md: 'ship' is reserved by Claude Code, which would not load it"
    ]
