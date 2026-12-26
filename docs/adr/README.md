# Architecture Decision Records

<!-- adr-index:start -->
| ADR | Title | Status |
|---|---|---|
| [0001](0001-record-architecture-decisions.md) | Record architecture decisions | Accepted |
| [0002](0002-python-toolchain.md) | Use uv, ruff and strict mypy for Python | Accepted |
| [0003](0003-backend-layers.md) | Layer the backend as api, services, db | Accepted |
| [0004](0004-generated-api-types.md) | Generate the frontend's API types from the backend's OpenAPI schema | Accepted |
| [0005](0005-red-first-fixes.md) | Prove every fix with a test that failed first | Accepted |
| [0006](0006-linear-as-work-tracker.md) | Track work in Linear: projects for epics, issues for tasks | Accepted |
| [0007](0007-tla-for-protocols.md) | Model concurrency and retry protocols in TLA+, when they carry risk | Accepted |
| [0008](0008-public-mit-repository.md) | Publish the repository under MIT, with no secrets in it | Accepted |
| [0009](0009-multi-agent-roles-and-models.md) | Build issues with a planner, workers and review lenses, one model per role | Accepted |
| [0010](0010-swarm-delivers-a-stack.md) | Deliver a swarm issue as a stack of pull requests, one layer per task | Accepted |
| [0011](0011-dev-integration-main-release.md) | Integrate in `dev`; release to `main` only through a `dev → main` pull request | Accepted |
| [0012](0012-review-lens-on-every-change.md) | Run an independent review lens on every change, not only swarm issues | Accepted |
| [0013](0013-this-base-is-for-real-development.md) | Keep this base for the real development of a product, slow on purpose | Accepted |
| [0014](0014-agents-may-merge-ready-prs-into-dev.md) | Offer agents merging their own ready pull requests into dev, off by default | Accepted |
| [0015](0015-run-ci-as-little-as-possible.md) | Run CI as little as possible | Accepted |
| [0016](0016-design-is-decided-like-architecture.md) | Decide, record and check design like architecture | Accepted |
<!-- adr-index:end -->
