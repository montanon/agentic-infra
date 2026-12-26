# Design

> **Example, to replace.** This describes the small neutral page that `web/` has today. Each product
> writes its own with the `design` skill, and then deletes this note.

The contract of how the product looks and behaves. Read it before you change a screen. The values are in
`web/src/styles/tokens.css`; here is what each one means, why, and what we refuse.
`scripts/checks/design_check.py` fails when the two disagree. At most 150 lines: it is read on each change
of a screen.

## Overview

- **Who and when**: a developer who has just cloned the base and wants to see that it runs.
- **The one task**: see the list of items, and tell at once if it is empty or broken.
- **Character**: quiet and plain. It must not look like a brand, so that nobody keeps it by accident.
- **Direction chosen**: none. Nobody chose this; it is a placeholder, the font of the system on white. A product
  writes here its direction and the ADR that has the ones it refused.

## Colors

| Token | Means | Never for |
|---|---|---|
| `--color-surface` | The page | Text |
| `--color-text` | What the person came to read, also that there is nothing: "No items yet." | A background |
| `--color-text-muted` | A wait, and help that is extra | An answer, or anything needed to decide |
| `--color-danger` | Something failed, or will be lost | Brand, decoration, an amount below zero |

One colour, one meaning. The page has no colour for actions, for success or for a dark theme yet: add each
one with the first screen that needs it.

### Text on background

Each text colour with each background it is used on. The check demands 4.5:1 in every theme.

| Text | Background |
|---|---|
| `--color-text` | `--color-surface` |
| `--color-text-muted` | `--color-surface` |
| `--color-danger` | `--color-surface` |

## Typography

`--font-body` is the font of the system: nothing to download, and it reads well. Two sizes, in `rem` so that
they grow with the person's setting: `--text-title` with `--leading-title` for the name of the screen, once,
and `--text-body` with `--leading-body` for the rest.

## Layout

One column, never wider than `--measure`, on small and large screens. Three spaces: `--space-1` inside a
group, `--space-2` between groups and at the sides of the page, `--space-3` above and below it.

## Shapes

No boxes yet, so no radius and no shadow. The first one adds one radius for all.

## Motion

Motion answers or explains; it never decorates. The only movement is the fade of the wait: it takes
`--duration-enter` with `--ease-enter`, after a silence of `--delay-wait`. With reduced motion the duration is zero, in the tokens file.

## States

| State | What the person sees |
|---|---|
| Loading | Nothing for one second, then "Loading…" in the muted colour, announced (`role="status"`) |
| Empty | What is missing, in the normal text colour and announced: "No items yet." |
| Error | What failed, in the danger colour and announced (`role="alert"`). Never an empty list. It does not say yet what to do, nor offer to try again |
| Success | The result itself, only after the server confirmed it |
| Longest text | It wraps, and is never cut |
| Many items | The first 20. The page does not say that there are more |
| No connection | The same as an error, with the words of the browser |
| No permission | None here: there is no sign-in |
| Money or destructive action | None here. A product says how each looks, what it confirms and how to undo it |

A product says after an error what to do and offers to try again, puts its own words to a lost connection, and
says when there are more items.

## Words

Short and plain, in the language of the person. Say what happened and what to do, not whose fault it is.

## Refuses

- A colour, a time of motion or a size that is not a token.
- A sign for a state with colour alone.
- Decoration that says nothing: gradients, glows, a card around each thing.
