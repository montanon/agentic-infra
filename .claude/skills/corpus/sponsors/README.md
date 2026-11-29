# Sponsors and their APIs

Read a sponsor's file before writing a request; then the official page it links for the
exact endpoint. When the file and the live docs disagree, the live docs win: update the file.

| Sponsor | What | Confidence | Read |
|---|---|---|---|
| Payku | Payment gateway: pay-ins, payouts, refunds, subscriptions, escrow; the `Sign` header | official | [payku.md](payku.md) |
| Flyra | Field-service CRM: REST API, named actions, MCP server | official | [flyra.md](flyra.md) |
| Croma | Government-data API for agents | unverified | [croma.md](croma.md) |
| ElevenLabs, Firecrawl, Wispr Flow, Markip, CENIA, logo sponsors | Perks and credits | second-hand | [others.md](others.md) |

## Rules for any sponsor integration

1. Keys go in `.env` (git-ignored), read through `app/settings.py`; never in code, tests,
   commits or prompts.
2. Anything that moves money or messages real people runs in the sandbox until a human
   says otherwise.
3. Webhooks are at-least-once: deduplicate with a database constraint and confirm state with
   a GET before acting (see `specs/webhook_idempotency/`).
