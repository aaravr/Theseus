# Theseus

A model-agnostic, fault-tolerant harness for long-horizon software engineering research.

Every part sits behind a contract and can be replaced: the orchestrator, the provider router, the agent adapters, the review protocol, memory and evals. Any eligible model (Claude, Codex, Gemini, or a local model as the last fallback) can plan, code or review. A deterministic control plane owns admission, so no model certifies its own work and no single provider can stall a run.

![Theseus architecture v0.2](docs/architecture/theseus-v0.2.png)

- Design reviews: [docs/reviews/](docs/reviews/)

Projects plug in through a project adapter. Private projects live in their own repositories and are never committed here.

## Status

Since 2026-12-25, candidate execution and the legacy bootstrap automation have been suspended pending acceptance of the 0A.R isolation boundary. Do not install or run the bootstrap coordinator, `publish.sh`, the watchdog, the cron jobs or `make check`. Do not execute candidate code or tests.

See the [gate-escape incident and containment record](docs/incidents/2026-12-25-gate-escape.md) and [OPERATING.md](OPERATING.md) for the current operating rules.
