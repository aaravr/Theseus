# Theseus

A model-agnostic, fault-tolerant harness for long-horizon software engineering research.

Every part sits behind a contract and can be replaced: the orchestrator, the provider router, the agent adapters, the review protocol, memory and evals. Any eligible model (Claude, Codex, Gemini, or a local model as the last fallback) can plan, code or review. A deterministic control plane owns admission, so no model certifies its own work and no single provider can stall a run.

![Theseus architecture v0.2](docs/architecture/theseus-v0.2.png)

- Design reviews: [docs/reviews/](docs/reviews/)

The bootstrap coordinator runs one step by default. See [OPERATING.md](OPERATING.md) for roles and handoffs.

Projects plug in through a project adapter. Private projects live in their own repositories and are never committed here.

## Bootstrap on Linux

Install uv, Git, GNU Make and the provider CLIs. Authenticate the CLIs as
the account running the coordinator. From the checkout run `uv venv --python 3.12`, then
`uv pip install --group dev` and `make check`. The scan checks tracked
files for common credential patterns. Keep secrets outside the checkout.

Run `.venv/bin/python -m theseus.coordinator --steps 3` for up to three
agent calls. The default timeout is 1200 seconds per command. Quota and
authentication failures put a provider on hold for one hour. Inspect
`runs/status.json` and `runs/providers.json` for local state.

## Release procedure

The old cron setup is superseded. Leave it disabled while
`tools/publish.sh` can still push local `develop` directly.

Feature PRs target `develop`. Merge only after an independent GO and a
passing harness run of `make check` on the exact PR head. Before promoting
`develop` to `main`, verify review independence across the full range since
`main` and rerun `make check` in a clean worktree at the exact `develop`
SHA. Promote only that tested SHA.

The watchdog uses the status file's modification time for its heartbeat.
Alerts go to `runs/alerts.log` and publisher decisions to `runs/publish.log`.
See [OPERATING.md](OPERATING.md) for sandbox bundle handoff.
