# 0013. Keep this base for the real development of a product, slow on purpose
- Status: Accepted
- Date: 2026-12-25

## Context
The base was written for a hackathon weekend, and `README.md`, `ONBOARDING.md` and `AGENTS.md` said so.
Its rules say something else: every change has an issue, tests first, an independent review (ADR-0012), every
check, and a gate before it enters `dev`. They protect a product that people keep and change for months.

One project that used this base for real development gives an order of size:

| Step | Time |
|---|---|
| The checks on the computer, for each push | about 10 minutes |
| The checks in CI, for each push | about 12 minutes more |
| Bringing one pull request up to date and merging it into `dev` | 20 to 25 minutes, one after the other |

With ten pull requests waiting, the last one enters some four hours later. In a product that lasts, a fault that
these steps stop costs more than that. In an event of two days, it is a large part of the time.

## Decision
We will say near the top of the three documents that this architecture is for the real development of a product
that will be kept, and that it is slow on purpose. We will not loosen a gate to make it fit an event.

What a hackathon would need instead is a proposal in `docs/hackathon-mode.md`. It is not built, not active and
not tried. Turning it on needs an ADR of its own.

What the corpus and the earlier ADRs say about the event stays: it is history.

## Alternatives considered
- **One set of rules for both**: the middle is too slow for two days and too loose for a product.
- **A switch between two modes now**: nobody has tried the fast one, and a switch that loosens gates is one more
  thing that can be left on by mistake.
- **Say nothing**: whoever takes the base for an event finds out in the middle of it.

## Consequences
Easier: a team knows before starting whether this fits, and no agent reads a deadline as a reason to skip a gate.

Harder: a team with two days has work to do first, or needs another base.

Nothing mechanical enforces this. It is seen in review.
