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
- **Direction chosen**: the fonts of the system on white. A product writes here its direction and the ADR
  that has the ones it refused.

## Colors

| Token | Means | Never for |
|---|---|---|
| `--color-surface` | The page | |
| `--color-text` | What the person came to read | |
| `--color-text-muted` | What helps but can be skipped: a wait, an empty list | Anything needed to decide |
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
group, `--space-2` between groups and at the edge, `--space-3` around the page.

## Shapes

No boxes yet, so no radius and no shadow. The first one adds one radius for all.

## Motion

Motion answers or explains; it never decorates. What appears takes `--duration-enter` with `--ease-enter`.
A wait stays silent for `--delay-wait`. With reduced motion the duration is zero, in the tokens file.

## States

| State | What the person sees |
|---|---|
| Loading | Nothing for one second, then "Loading…" in the muted colour |
| Empty | What is missing, in the muted colour: "No items yet." |
| Error | What failed, in the danger colour and announced (`role="alert"`). Never an empty list |
| Success | The result itself, only after the server confirmed it |
| Money or destructive action | None here. A product says how each looks, what it confirms and how to undo it |

The example does not offer to try again after an error. A product should.

## Words

Short and plain, in the language of the person. Say what happened and what to do, not whose fault it is.

## Refuses

- A colour, a time of motion or a size that is not a token.
- A sign for a state with colour alone.
- Decoration that says nothing: gradients, glows, a card around each thing.
