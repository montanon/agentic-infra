---
trigger: glob
globs:
  - "DESIGN.md"
  - "web/index.html"
  - "web/src/**/*.css"
  - "web/src/**/*.tsx"
---
<!-- Generated from .agents/rules/design.md by `make sync-agents`. Edit the source. -->
# Design rules

Read `DESIGN.md` first. A new screen, flow or kind of component that it does not cover, or the first screen of a
product while it is still the example, goes through the skill `design`. A fix or a small change does not.
**[check]** marks what `scripts/checks/design_check.py` looks at; ADR-0016 says what it does not see.

1. **Tokens only.** Colours live in `web/src/styles/tokens.css` **[check]**; sizes, spaces and times come from it
   too. The check reads what is written in styles and components, not a colour that comes in a variable. A new
   token enters with its meaning in `DESIGN.md` **[check]**. Text has 4.5:1 on its background: add each new pair to
   the table there **[check]**. What is not text but must be seen (an icon, the edge of a field) has 3:1.
2. **Motion answers or explains.** From 100 to 300 ms, up to 500 for something large like a drawer. What enters or
   leaves starts fast and ends slow; what moves on the screen does both ends slow. Move `transform` and `opacity`.
   What the person does many times a day, or with the keyboard, does not move.
3. **Reduced motion**: with `prefers-reduced-motion` nothing travels or grows **[check: each stylesheet answers, not each movement]**. A change
   of opacity or colour may stay.
4. **A wait, by its length.** Under 1 s, nothing: a sign that flashes disturbs. Up to 10 s, a skeleton of what
   comes, or words that say what is awaited, with a spinner if it helps. Longer, the real steps ("3 of 50"), and the
   person can leave. Never a percentage that nobody measured.
5. **Each touch answers at once** (`:active`), even if the result takes time. Nothing depends on `:hover`. Targets of
   44 px; never under 24 px, the minimum of WCAG. The focus is always seen.
6. **Success only when the server confirmed it.** Until then it is pending, and looks it. An error says what
   happened and what to do now, and keeps what the person wrote.
7. **What cannot be undone looks different** from the main action, is named with its verb and its object ("Delete 3
   items", not "OK"), and is never the default. Prefer undo to a question.
8. **One idea in each block, said once.** No heading that repeats the label below it, no text that explains the
   obvious.
9. **An icon without text only if everyone knows it** (search, close, back), and always with a name
   (`aria-label`). Never an emoji as an icon. Never meaning by colour alone.
