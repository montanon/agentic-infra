"""DESIGN.md and the styles in web/src agree, in the parts that a machine can decide (ADR-0016).

1. Colours live only in ``web/src/styles/tokens.css``.
2. Every token is explained in DESIGN.md, and every token that DESIGN.md names or a style uses exists.
3. Every pair of DESIGN.md's table "Text on background" has a contrast of 4.5:1, in each theme.
4. A stylesheet that moves something answers to ``prefers-reduced-motion``: with a rule of its own, or by taking
   its times from ``--duration-*`` tokens that the tokens file changes for reduced motion.
5. DESIGN.md stays short: agents read it on each change of a screen.

It leaves alone what it cannot be sure of. Whether the design is good is for ``review-design`` and a person.
"""

import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[2]
DESIGN = "DESIGN.md"
SRC = "web/src"
TOKENS = "web/src/styles/tokens.css"
MAX_LINES = 150
MIN_CONTRAST = 4.5
SRGB_LINEAR_BELOW = 0.04045  # WCAG 2.2, relative luminance
PAIRS_HEADING = "### Text on background"

HEX = r"#(?:[0-9a-f]{8}|[0-9a-f]{6}|[0-9a-f]{3,4})(?![\w-])"
FUNCTION = r"(?<![\w-])(?:rgba?|hsla?|hwb|lab|lch|oklab|oklch|color)\((?!\s*from\s+var\()"
LITERAL = re.compile(f"{HEX}|{FUNCTION}", re.IGNORECASE)
# The names of CSS Color 4. `transparent`, `currentColor` and the system colours are not a choice of palette.
NAMES = """aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet brown
burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue darkcyan darkgoldenrod
darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange darkorchid darkred darksalmon
darkseagreen darkslateblue darkslategray darkslategrey darkturquoise darkviolet deeppink deepskyblue dimgray dimgrey
dodgerblue firebrick floralwhite forestgreen fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey
honeydew hotpink indianred indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral
lightcyan lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen lightskyblue
lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta maroon mediumaquamarine
mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue mediumspringgreen mediumturquoise
mediumvioletred midnightblue mintcream mistyrose moccasin navajowhite navy oldlace olive olivedrab orange orangered
orchid palegoldenrod palegreen paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple
rebeccapurple red rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue
slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white whitesmoke yellow
yellowgreen"""
NAMED = re.compile(rf"(?<![\w-])(?:{'|'.join(NAMES.split())})(?![\w-])", re.IGNORECASE)
COLOUR_PROPERTY = re.compile(
    r"color|background|border|outline|shadow|fill|stroke|decoration|column-rule", re.IGNORECASE
)

# A string is read before a comment, and the other way round, so that "image/*" does not open one. In a component, an
# apostrophe after a letter is text ("Don't"), not the start of a string, and what follows a backslash opens nothing.
QUOTED = r"(?i:url)\([^)]*\)|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'"
CSS_COMMENT = re.compile(rf"(?P<keep>{QUOTED})|/\*.*?\*/", re.DOTALL)
CODE_COMMENT = re.compile(
    r"(?P<keep>\\.|\"(?:\\.|[^\"\\\n])*\"|(?<!\w)'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`)|/\*.*?\*/|(?<!\S)//[^\n]*",
    re.DOTALL,
)
STRING = r"\"[^\"\n]*\"|'[^'\n]*'|`[^`]*`"
SVG_TAG = re.compile(rf"<[a-z][\w-]*\s(?:=>|{STRING}|[^<>])*")
SVG_COLOUR = re.compile(
    rf"(?<![\w-])(fill|stroke|color|(?:stop|flood|lighting)-?color)=\{{?\s*({STRING})", re.IGNORECASE
)
STYLE = re.compile(r"(?<![\w-])style=\{\{")
STYLE_ENTRY = re.compile(rf"([\w-]+)[\"']?\s*:((?:{STRING}|[^,\"'`])*)")
CHOSEN = re.compile(rf"(?:^|[?:|])\s*({STRING})")
KEYED = re.compile(
    rf"(?<![\w$])[\w$]*(?:colou?r|background|fill|stroke|shadow)[\"']?\s*[:=]\s*({STRING})", re.IGNORECASE
)

MOVES = re.compile(r"(?:-webkit-)?(?:animation|transition)(?:-duration)?")
# The first time of an animation or a transition is how long it moves; the second one, how long it waits.
TIME = re.compile(r"(?<![\w.-])(?:\d*\.)?\d+m?s\b|var\(\s*--(?:duration|delay)-[\w-]+", re.IGNORECASE)
COMMA = re.compile(r",(?![^(]*\))")
USED = re.compile(r"var\(\s*(--([a-z]+)[\w-]*)\s*\)")
SET_IN_CODE = re.compile(r"[\"'`](--[a-z][\w-]*)[\"'`]")
TOKEN = re.compile(r"--[\w-]+")  # not Tailwind's `--color-*: initial`, which removes a family
TOKEN_IN_DOC = re.compile(r"`(--[a-z][\w-]*)`")
PAIR = re.compile(r"^\|\s*`(--[\w-]+)`\s*\|\s*`(--[\w-]+)`\s*\|", re.MULTILINE)
ALIAS = re.compile(r"var\(\s*(--[\w-]+)\s*\)")
DEFAULT = re.compile(r"(?:^|,\s*):root(?=\s*(?:,|$))|^@theme\b")
CONDITION = re.compile(r"@(?:media|supports|container)\b")
OPAQUE = re.compile(r"#(?:[0-9a-f]{6}|[0-9a-f]{3})", re.IGNORECASE)


class Declaration(NamedTuple):
    line: int
    block: tuple[str, ...]  # the selectors and at-rules around it, outermost first
    name: str
    value: str


def _blank(match: re.Match[str]) -> str:
    return re.sub(r"[^\n]", " ", match.group())


def _uncomment(text: str, comment: re.Pattern[str]) -> str:
    return comment.sub(lambda m: m["keep"] or _blank(m), text)


def declarations(css: str) -> Iterator[Declaration]:
    """Every `name: value` of a stylesheet. Comments, strings and url() are blanked: they hold no colour."""
    source = _uncomment(css, CSS_COMMENT)
    text = re.sub(QUOTED, _blank, source)
    block: list[str] = []
    start = 0
    for mark in re.finditer(r"[{};]", text):
        piece = text[start : mark.start()]
        line = text.count("\n", 0, start + len(piece) - len(piece.lstrip())) + 1
        around = source[start : mark.start()]  # with its strings: [data-theme="dark"] is not [data-theme="light"]
        start = mark.end()
        if mark.group() == "{":
            block.append(" ".join(around.split()))
            continue
        name, colon, value = piece.partition(":")
        if colon and not name.strip().startswith("@"):
            yield Declaration(line, tuple(block), name.strip(), " ".join(value.split()))
        if mark.group() == "}" and block:
            block.pop()


def _colour_in(name: str, value: str) -> str | None:
    found = LITERAL.search(value) or (
        COLOUR_PROPERTY.search(name) and not name.startswith("--") and NAMED.search(value)
    )
    return found.group() if found else None


def css_colours(css: str) -> Iterator[tuple[int, str]]:
    for d in declarations(css):
        if colour := _colour_in(d.name, d.value):
            yield d.line, colour


def _style_objects(code: str) -> Iterator[tuple[int, str]]:
    for match in STYLE.finditer(code):
        depth, end = 2, match.end()
        while depth and end < len(code):
            depth += {"{": 1, "}": -1}.get(code[end], 0)
            end += 1
        yield match.end(), code[match.end() : end - 2]


def tsx_colours(code: str) -> Iterator[tuple[int, str]]:
    """Colours in `style={{…}}`, in the attributes of an SVG element, and literals under a key named as a colour."""
    code = _uncomment(code, CODE_COMMENT)
    found: dict[int, str] = {}

    def look(at: int, name: str, value: str) -> None:
        if colour := _colour_in(name, re.sub(r"url\([^)]*\)", "", value)):
            found.setdefault(at, colour)

    for offset, style in _style_objects(code):
        for entry in STYLE_ENTRY.finditer(style):
            for chosen in CHOSEN.finditer(entry.group(2)):
                look(offset + entry.start(2) + chosen.start(1), entry.group(1), chosen.group(1))
    for tag in SVG_TAG.finditer(code):
        for attribute in SVG_COLOUR.finditer(tag.group()):
            look(tag.start() + attribute.start(2), attribute.group(1), attribute.group(2))
    for keyed in KEYED.finditer(code):
        look(keyed.start(1), "", keyed.group(1))
    for at in sorted(found):
        yield code.count("\n", 0, at) + 1, found[at]


def sources(root: Path) -> dict[str, str]:
    """The stylesheets and the code of web/src, by path. Not the tests nor what is generated."""
    return {
        path.relative_to(root).as_posix(): path.read_text(encoding="utf-8")
        for path in sorted((root / SRC).rglob("*"))
        if path.suffix in {".css", ".ts", ".tsx"} and ".test." not in path.name and ".gen." not in path.name
    }


def check_colours(root: Path) -> list[str]:
    errors = []
    for rel, text in sources(root).items():
        if rel != TOKENS:
            colours = css_colours(text) if rel.endswith(".css") else tsx_colours(text)
            errors += [f"{rel}:{n}: colour '{c}' outside {TOKENS}; use a token" for n, c in colours]
    return errors


def check_names(design: str, tokens: list[Declaration]) -> list[str]:
    defined = {d.name for d in tokens}
    named = set(TOKEN_IN_DOC.findall(design))
    errors = [f"{TOKENS}: `{t}` is not explained in {DESIGN}" for t in sorted(defined - named)]
    return errors + [f"{DESIGN}: `{t}` does not exist in {TOKENS}" for t in sorted(named - defined)]


def themes(tokens: list[Declaration]) -> dict[str, dict[str, str]]:
    """The tokens of each theme: the default one, and then each block that changes some of them.

    The default one is `:root`, with Tailwind's `@theme`, outside any @media. Without them, the first block.
    """
    blocks: dict[tuple[str, ...], dict[str, str]] = {}
    for d in tokens:
        blocks.setdefault(d.block, {})[d.name] = d.value
    always = [b for b in blocks if b and DEFAULT.search(b[-1]) and not any(CONDITION.match(part) for part in b)]
    base: dict[str, str] = {}
    for block in always or list(blocks)[:1]:
        base |= blocks.pop(block)
    return {":root" if always else "the first block": base} | {" ".join(b): {**base, **v} for b, v in blocks.items()}


def _resolve(name: str, theme: dict[str, str]) -> str:
    value, seen = theme.get(name, ""), {name}
    while (alias := ALIAS.fullmatch(value)) and alias.group(1) not in seen:
        seen.add(alias.group(1))
        value = theme.get(alias.group(1), "")
    return value


def _luminance(colour: str) -> float:
    digits = colour[1:] if len(colour) > len("#rgb") else "".join(c * 2 for c in colour[1:])
    channels = [int(digits[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    red, green, blue = (c / 12.92 if c <= SRGB_LINEAR_BELOW else ((c + 0.055) / 1.055) ** 2.4 for c in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    dark, light = sorted((_luminance(one), _luminance(other)))
    return (light + 0.05) / (dark + 0.05)


def check_pairs(design: str, tokens: list[Declaration]) -> list[str]:
    section = re.split(r"^#{1,3} ", design.partition(PAIRS_HEADING)[2], maxsplit=1, flags=re.MULTILINE)[0]
    pairs = PAIR.findall(section)
    if not pairs:
        return [f"{DESIGN}: '{PAIRS_HEADING}' needs a table with at least one pair of tokens"]
    errors = []
    seen = set()
    for theme, values in themes(tokens).items():
        for text, background in pairs:
            colours = [_resolve(text, values), _resolve(background, values)]
            if (text, background, *colours) in seen:
                continue  # this block changes other tokens
            seen.add((text, background, *colours))
            where = f"{TOKENS}: `{text}` on `{background}` in `{theme}`"
            if not all(OPAQUE.fullmatch(c) for c in colours):
                errors.append(f"{where}: {colours} must be #rgb or #rrggbb, to measure the contrast")
            elif (ratio := contrast(*colours)) < MIN_CONTRAST:
                # Cut, not rounded: 4.499 must not read as 4.50.
                errors.append(f"{where}: contrast {int(ratio * 100) / 100:.2f}, needs {MIN_CONTRAST}")
    return errors


def check_motion(root: Path, tokens: list[Declaration]) -> list[str]:
    calmed = {d.name for d in tokens if any("prefers-reduced-motion" in b for b in d.block)}
    calmed |= {d.name for d in tokens if (alias := ALIAS.fullmatch(d.value)) and alias.group(1) in calmed}
    errors = []
    for path in sorted((root / SRC).rglob("*.css")):
        found = list(declarations(path.read_text(encoding="utf-8")))
        if any("prefers-reduced-motion" in b for d in found for b in d.block) and path != root / TOKENS:
            continue
        for d in found:
            if not MOVES.fullmatch(d.name):
                continue
            for part in COMMA.split(d.value):
                time = TIME.search(part)
                lasts = time.group().removeprefix("var(").strip() if time else ""
                if lasts.strip("0.ms") and lasts not in calmed:
                    where = f"{path.relative_to(root).as_posix()}:{d.line}"
                    errors.append(f"{where}: `{d.name}` still takes {lasts} with prefers-reduced-motion")
    return errors


def check_uses(root: Path, tokens: list[Declaration]) -> list[str]:
    """`var(--color-primry)` paints nothing and fails nowhere else. Only the families of the tokens file are ours."""
    families = {d.name[2:].partition("-")[0] for d in tokens}
    files = sources(root)
    defined: set[str] = set()
    for rel, text in files.items():
        defined |= {d.name for d in declarations(text)} if rel.endswith(".css") else set(SET_IN_CODE.findall(text))
    return [
        f"{rel}:{text.count(chr(10), 0, use.start()) + 1}: `{use.group(1)}` is not defined in {SRC}"
        for rel, text in files.items()
        for use in USED.finditer(_uncomment(text, CSS_COMMENT if rel.endswith(".css") else CODE_COMMENT))
        if use.group(2) in families and use.group(1) not in defined
    ]


def check(root: Path = ROOT) -> list[str]:
    missing = [f"{rel} is missing" for rel in (DESIGN, TOKENS) if not (root / rel).is_file()]
    if missing:
        return missing
    design = (root / DESIGN).read_text(encoding="utf-8")
    tokens = [d for d in declarations((root / TOKENS).read_text(encoding="utf-8")) if TOKEN.fullmatch(d.name)]
    lines = len(design.splitlines())
    errors = [f"{DESIGN}: {lines} lines (max {MAX_LINES}); keep what decides, not what the code says"]
    return (
        (errors if lines > MAX_LINES else [])
        + check_names(design, tokens)
        + check_pairs(design, tokens)
        + check_colours(root)
        + check_uses(root, tokens)
        + check_motion(root, tokens)
    )


def main(root: Path = ROOT) -> int:
    errors = check(root)
    for e in errors:
        print(f"design: {e}")
    if not errors:
        print(f"design: {DESIGN} and {SRC} agree")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
