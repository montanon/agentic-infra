# 0016. Decide, record and check design like architecture
- Status: Accepted
- Date: 2026-12-26

## Context
For architecture this base has ADRs, layers, contracts and gates. For design it had a lens at the end (`review-design`)
and one rule for `web/`. Nothing said how a design is decided, where it is written, or what a machine can check. An
agent without that direction falls back on the most common design of its training data.

What others do, read on 2026-12-26:

- Google's [DESIGN.md](https://github.com/google-labs-code/design.md) (Apache-2.0) is one file in the root with the values
  of the tokens as YAML and the reasons as text, and a linter in npm. Its version is `alpha` and it says that it may change.
- [Atlassian](https://www.atlassian.com/blog/ai-at-work/atlassians-design-md-is-here-what-we-learned-testing-portable-design-context-in-practice)
  published its own, of 80 KB, and measured it: with that file as the only guide, one screen took some 7.2 million tokens,
  against 4.4 with a skill and 4.2 with nothing. It is one task, and they call it not conclusive. They find the file
  useful for the direction, and prefer guidance on demand and lint rules for the detail.
- [Anthropic](https://claude.com/blog/improving-frontend-design-through-skills): guidance for design belongs in a skill,
  loaded only when it is needed, neither as vague as "make it good" nor a list of fixed values. Its
  [guide for Claude Code](https://code.claude.com/docs/en/best-practices): give the agent something to check itself with,
  such as a screenshot next to the mock-up.
- The [format of the W3C community group](https://www.designtokens.org/tr/drafts/format/) for tokens is JSON for passing them
  between tools. Its page is a draft that asks not to be implemented; the last published version is 2025.10.
- Three skills that people install:
  [Emil Kowalski's](https://github.com/emilkowalski/skills) (MIT),
  [Impeccable](https://github.com/pbakaus/impeccable) (Apache-2.0) and
  [Taste](https://github.com/Leonxlnx/taste-skill) (MIT). The last two work with scripts of their own. The `SKILL.md` in
  Taste's repository also declares a hook that runs when the agent stops, and checks only what its full kit builds; the
  compact package leaves it out.

## Decision
**Design has the four parts that architecture has.**

| Part | Architecture | Design |
|---|---|---|
| How it is decided | skill `adr` | skill `design`: references, and every state before the code. For a new identity, two or three directions, and a person chooses on a render |
| Where it is written | `docs/adr/` | `DESIGN.md`; a new identity also has an ADR, with the directions that were refused |
| What to follow while building | `.agents/rules/` | `.agents/rules/design.md`, loaded only with the files of a screen |
| Who checks | `lint-imports`, `review-diff` | `scripts/checks/design_check.py` in `make contracts`; `review-design` with images |

**`DESIGN.md` has the meaning and `web/src/styles/tokens.css` has the values.** Each value is in one place. We use the
order and the names of the headings of Google's format, without its YAML and its linter. It has at most 150 lines and is
not loaded in each session.

**The check decides only what a machine can be sure of**: no colour written outside the tokens file in a
stylesheet, a `style={{…}}`, an attribute of an SVG or a key named as a colour; each token explained, and none used or
named that does not exist; 4.5:1 for each pair that `DESIGN.md` declares, in each theme; an answer to reduced motion in
each stylesheet that moves something. It has no list of exceptions. The rest is for the lens and a person.

The rules are ours, in our words. What they draw on:

| Rule | From |
|---|---|
| Contrast, size of targets, text at 200 % | [WCAG 2.2](https://www.w3.org/TR/WCAG22/): 1.4.3, 1.4.11, 2.5.8 and 2.5.5, 1.4.4 |
| Waits by their length | [Nielsen Norman Group](https://www.nngroup.com/articles/progress-indicators/) |
| Times and curves, no motion in what is repeated, the answer to a touch | Emil Kowalski's skills |
| Every state, words that name the action, no block that repeats another, precision before decoration in a tool | Impeccable |
| Look at similar products and take a reason, not the look; compare the render with them; invent no facts | Taste |

## Alternatives considered
- **Install the three skills**: the most knowledge at once. But they contradict each other (one moves only `transform` and
  `opacity`, another asks to go beyond), they weigh on the context, they change without review, and two bring scripts.
  A person may install them for themselves.
- **One large document** with every component and rule: it is loaded whole for each small change, and prose is not a gate.
- **Google's format complete, with its linter**: the values would be in two places, or the CSS would have to be generated
  from an alpha format. If it settles, this table of tokens is easy to pass to it.
- **Tokens in the W3C format**: worth it with several platforms or a design tool. Here the only reader is the CSS.
- **Compare screenshots in CI**: it needs a browser and approved images for each platform, and costs minutes (ADR-0015).
  Worth another look when a product has screens that must not change.
- **Only the lens, as before**: it finds the fault when the screen is already built.

## Consequences
Easier: a new session knows what the product looks like and why. The lens reviews against a decision, not against its
taste. A colour written by habit is stopped before the review.

Harder: a new screen has a step before the code, and a first identity waits for a person. Two files change for each new
token. The colours of a pair are written as `#rrggbb`, so that the check can measure them without a library.

What the check does not see:
- a colour held in a variable, an array or a call to a canvas, inside an image or a library, or in `web/index.html`;
- the classes of a CSS framework. If a style uses a variable of the framework from one of our families
  (`--color-red-500`), it fails as not defined: its palette is not in `DESIGN.md`. With a fallback, `var(--x, …)`, it passes;
- a text on a background that nobody declared;
- a movement made from TypeScript, or one left out of an answer: one `prefers-reduced-motion` block excuses all the
  movement of its file. A global reset in one file does not excuse the others: they need their own, or the tokens.

These are for the lens. A product that adds such a library extends the check.

`web/` had no styles: it now has the tokens and one small stylesheet, neutral on purpose, as the example to replace.

Enforced by: `scripts/checks/design_check.py`, with its tests in `tests/checks/test_design_check.py`. That a person chose
the direction, and that the lens saw images, is seen in the review.
