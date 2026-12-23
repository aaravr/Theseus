# Theseus

A model-agnostic, fault-tolerant harness for long-horizon software engineering research.

Every part sits behind a contract and can be replaced: the orchestrator, the provider router, the agent adapters, the review protocol, memory and evals. Any eligible model (Claude, Codex, Gemini, or a local model as the last fallback) can plan, code or review. A deterministic control plane owns admission, so no model certifies its own work and no single provider can stall a run.

- Architecture: [docs/architecture/theseus-v0.2.png](docs/architecture/theseus-v0.2.png)
- Design reviews: [docs/reviews/](docs/reviews/)

Status: design approved with changes (v0.2). The contracts document and the bootstrap loop come next, in small reviewed increments.

Projects plug in through a project adapter. Private projects live in their own repositories and are never committed here.
