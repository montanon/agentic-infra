"""The contract between DESIGN.md and web/src: each check fails when it should, and stays quiet when it cannot know."""

from pathlib import Path

import pytest

from scripts.checks import design_check

DESIGN = """# Design
`--color-text` `--color-page` `--duration-enter`
### Text on background
| Text | Background |
|---|---|
| `--color-text` | `--color-page` |
"""
TOKENS = """:root {
  --color-text: #222;
  --color-page: #ffffff;
  --duration-enter: 200ms;
}
@media (prefers-reduced-motion: reduce) {
  :root { --duration-enter: 0ms; }
}
"""


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    (tmp_path / "web" / "src" / "styles").mkdir(parents=True)
    (tmp_path / design_check.DESIGN).write_text(DESIGN)
    (tmp_path / design_check.TOKENS).write_text(TOKENS)
    return tmp_path


def _with(repo: Path, name: str, text: str) -> list[str]:
    (repo / "web" / "src" / name).write_text(text)
    return design_check.check(repo)


def test_this_repository_agrees_with_its_design() -> None:
    assert design_check.main() == 0


def test_a_minimal_design_passes(repo: Path) -> None:
    assert design_check.check(repo) == []


@pytest.mark.parametrize("name", [design_check.DESIGN, design_check.TOKENS])
def test_the_design_and_its_tokens_must_exist(repo: Path, name: str) -> None:
    (repo / name).unlink()
    assert design_check.check(repo) == [f"{name} is missing"]


# --- colours outside the tokens file -----------------------------------------------------


@pytest.mark.parametrize(
    ("css", "colour"),
    [
        (".a {\n  color: #1a2b3c;\n}", "#1a2b3c"),
        (".a {\n  box-shadow: 0 1px 2px rgb(0 0 0 / 20%);\n}", "rgb("),
        (".a {\n  border: 1px solid Red;\n}", "Red"),
        (".a {\n  background: var(--color-page, white);\n}", "white"),
        (".a {\n  --local: #fff;\n}", "#fff"),
        ("@media print {\n  a:hover { fill: oklch(50% 0.1 20); }\n}", "oklch("),
    ],
)
def test_a_colour_in_a_stylesheet_fails(repo: Path, css: str, colour: str) -> None:
    assert _with(repo, "a.css", css) == [
        f"web/src/a.css:2: colour '{colour}' outside {design_check.TOKENS}; use a token"
    ]


@pytest.mark.parametrize(
    ("code", "colour"),
    [
        ('<p style={{ margin: 0, color: "tomato" }} />', "tomato"),
        ('<p style={{ color: bad ? "red" : tone }} />', "red"),
        ('<p style={{ border: `1px solid ${"x"} #abc` }} />', "#abc"),
        ('<path onClick={() => go()} d="M0" fill="#abc" />', "#abc"),
        ('<circle stroke={"white"} />', "white"),
        ('const brandColor = "#0af";', "#0af"),
        ('const series = { color: "hsl(20 50% 50%)" };', "hsl("),
    ],
)
def test_a_colour_in_a_component_fails(repo: Path, code: str, colour: str) -> None:
    errors = _with(repo, "a.tsx", f"\n{code}\n")
    assert errors == [f"web/src/a.tsx:2: colour '{colour}' outside {design_check.TOKENS}; use a token"]


def test_a_comment_mark_inside_a_string_hides_nothing(repo: Path) -> None:
    code = """
const all = "/api/*";
const shot = <input accept="image/*" />;
const bad = <p style={{ color: "red" }}>Don't</p>; {/* it's "tomato" */}
const tone = "var(--color-txt)"; /* footer */
"""
    css = '.a::after { content: "/*"; }\n.b { color: #fff; }\n/* end */\n'
    (repo / "web" / "src" / "a.css").write_text(css)
    assert _with(repo, "a.tsx", code) == [
        f"web/src/a.css:2: colour '#fff' outside {design_check.TOKENS}; use a token",
        f"web/src/a.tsx:4: colour 'red' outside {design_check.TOKENS}; use a token",
        "web/src/a.tsx:5: `--color-txt` is not defined in web/src",
    ]


def test_a_comment_mark_inside_a_regular_expression_hides_nothing(repo: Path) -> None:
    code = r"""const path = base.replace(/\/*$/, "");
const bad = <p style={{ color: "red" }} />; /* end */
"""
    assert _with(repo, "a.tsx", code) == [f"web/src/a.tsx:2: colour 'red' outside {design_check.TOKENS}; use a token"]


def test_a_comment_after_an_apostrophe_is_still_a_comment(repo: Path) -> None:
    code = "\nconst a = <p>Don't</p>; {/* it's style={{ color: 'red' }} */}\n// it's style={{ color: 'red' }}\n"
    assert _with(repo, "a.tsx", code) == []


def test_what_only_looks_like_a_colour_passes(repo: Path) -> None:
    css = """
/* was #fff, or red */
#fade, #abc { color: var(--color-text); background: url(#abc) no-repeat, url("red.png"); }
.a::after { content: "#fff red"; grid-area: tan; font-family: Snow, serif; }
.b { color: currentColor; border-color: transparent; outline-color: Highlight; }
.c { background: color-mix(in srgb, var(--color-text) 10%, transparent); }
.d { color: rgb(from var(--color-text) r g b / 50%); --tone: red; }
"""
    code = """
// style={{ color: "red" }} is what we do not do
interface Props { color: "red" | "blue"; href: string }
const link = <a href="#abc" title="red">Issue #123, see https://example.com//x</a>;
const badge = <Badge color="red" fill="white" />;
const chart = <path fill="url(#fade)" stroke="currentColor" className="red" />;
const box = <div style={{ gridArea: "tan", color: kind === "red" ? tone : "inherit" }} />;
if (color === "#fff") go();
"""
    assert _with(repo, "a.css", css) == []
    assert _with(repo, "a.tsx", code) == []


def test_tests_and_generated_files_may_hold_colours(repo: Path) -> None:
    assert _with(repo, "a.test.tsx", 'const color = "#fff";') == []
    assert _with(repo, "schema.gen.ts", 'const color = "#fff";') == []


# --- the tokens are the ones that DESIGN.md explains -------------------------------------


def test_a_token_without_a_meaning_and_a_meaning_without_a_token_fail(repo: Path) -> None:
    (repo / design_check.DESIGN).write_text(DESIGN.replace("`--duration-enter`", "`--duration-leave`"))
    assert design_check.check(repo) == [
        f"{design_check.TOKENS}: `--duration-enter` is not explained in DESIGN.md",
        f"DESIGN.md: `--duration-leave` does not exist in {design_check.TOKENS}",
    ]


def test_a_style_that_uses_a_token_that_does_not_exist_fails(repo: Path) -> None:
    assert _with(repo, "a.css", "\n.a { color: var(--color-txt); }") == [
        "web/src/a.css:2: `--color-txt` is not defined in web/src"
    ]


def test_variables_of_others_pass(repo: Path) -> None:
    css = ".a { width: var(--radix-width); color: var(--color-mine); top: var(--color-maybe, 0); }"
    (repo / "web" / "src" / "a.tsx").write_text('<p style={{ "--color-mine": tone }} />')
    assert _with(repo, "a.css", css) == []


def test_a_name_with_a_star_is_not_a_token(repo: Path) -> None:
    (repo / design_check.TOKENS).write_text(TOKENS.replace(":root {", ":root {\n  --color-*: initial;", 1))
    assert design_check.check(repo) == []


def test_a_variable_set_from_typescript_exists(repo: Path) -> None:
    (repo / "web" / "src" / "tone.ts").write_text('root.style.setProperty("--color-mine", tone);\n')
    assert _with(repo, "a.css", ".a { color: var(--color-mine); }") == []


# --- contrast ----------------------------------------------------------------------------


def test_contrast_is_the_one_of_wcag() -> None:
    assert design_check.contrast("#000", "#ffffff") == pytest.approx(21)
    assert design_check.contrast("#777777", "#fff") == pytest.approx(4.478, abs=0.001)


def test_a_pair_that_cannot_be_read_fails(repo: Path) -> None:
    (repo / design_check.TOKENS).write_text(TOKENS.replace("#222", "#777"))
    assert design_check.check(repo) == [
        f"{design_check.TOKENS}: `--color-text` on `--color-page` in `:root`: contrast 4.47, needs 4.5"
    ]


def test_each_theme_is_measured_and_aliases_are_followed(repo: Path) -> None:
    dark = "@media (prefers-color-scheme: dark) { :root { --color-page: var(--color-text); } }\n"
    (repo / design_check.TOKENS).write_text(TOKENS + dark)
    assert design_check.check(repo) == [
        f"{design_check.TOKENS}: `--color-text` on `--color-page` in `@media (prefers-color-scheme: dark) :root`: "
        "contrast 1.00, needs 4.5"
    ]


def test_themes_that_differ_only_in_a_quoted_name_are_measured_apart(repo: Path) -> None:
    dark = '[data-theme="dark"] { --color-page: #333; }\n'
    light = '[data-theme="light"] { --color-page: #eee; }\n'
    (repo / design_check.TOKENS).write_text(TOKENS + dark + light)
    assert design_check.check(repo) == [
        f'{design_check.TOKENS}: `--color-text` on `--color-page` in `[data-theme="dark"]`: contrast 1.25, needs 4.5'
    ]


@pytest.mark.parametrize(
    "above",
    [
        '@font-face { font-family: "A"; src: url(a.woff2); }',
        "@media print { :root { --color-page: #fff; } }",
        '@property --color-text { syntax: "<color>"; inherits: true; initial-value: black; }',
        "@theme inline { --color-page: #fff; }",
    ],
)
def test_the_default_theme_is_the_root_wherever_it_stands(repo: Path, above: str) -> None:
    (repo / design_check.TOKENS).write_text(f"{above}\n{TOKENS}")
    assert design_check.check(repo) == []


def test_without_a_root_the_first_block_is_the_default_theme(repo: Path) -> None:
    theme = TOKENS.replace(":root", ".app", 1) + ".app.dark { --color-page: #333; }"
    (repo / design_check.TOKENS).write_text(theme)
    (error,) = design_check.check(repo)
    assert "in `.app.dark`: contrast 1.25" in error


def test_a_pair_that_cannot_be_measured_fails(repo: Path) -> None:
    (repo / design_check.TOKENS).write_text(TOKENS.replace("#222", "#22222280"))
    (error,) = design_check.check(repo)
    assert "must be #rgb or #rrggbb" in error


def test_the_table_of_pairs_cannot_be_missing(repo: Path) -> None:
    (repo / design_check.DESIGN).write_text(DESIGN.replace("### Text on background", "### Other"))
    (error,) = design_check.check(repo)
    assert "needs a table with at least one pair" in error


# --- reduced motion ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("css", "time"),
    [
        (".a { transition: opacity 200ms; }", "200ms"),
        (".a { animation: spin var(--ease) 1.5s infinite; }", "1.5s"),
        (".a { transition: opacity var(--duration-enter), top .3s; }", ".3s"),
        (".a { --duration-slow: 1s; transition-duration: var(--duration-slow); }", "--duration-slow"),
    ],
)
def test_a_movement_that_ignores_reduced_motion_fails(repo: Path, css: str, time: str) -> None:
    (error,) = _with(repo, "a.css", css)
    assert error.startswith("web/src/a.css:1: ")
    assert error.endswith(f"still takes {time} with prefers-reduced-motion")


@pytest.mark.parametrize(
    "css",
    [
        ".a { transition: opacity var(--duration-enter) cubic-bezier(0, 0, 1, 1) 1s; }",
        ".a { transition: none; animation-delay: 1s; }",
        ".a { transition: opacity 0s; }",
        ".a { transition: top 1s; } @media (prefers-reduced-motion: reduce) { .a { transition: none; } }",
        "@media (prefers-reduced-motion: no-preference) { .a { animation: spin 1s; } }",
    ],
)
def test_a_movement_that_answers_to_reduced_motion_passes(repo: Path, css: str) -> None:
    assert _with(repo, "a.css", css) == []


# --- size --------------------------------------------------------------------------------


def test_a_long_design_fails(repo: Path) -> None:
    (repo / design_check.DESIGN).write_text(DESIGN + "more\n" * 150)
    assert design_check.check(repo) == ["DESIGN.md: 156 lines (max 150); keep what decides, not what the code says"]
