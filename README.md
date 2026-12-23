# Theseus

A model-agnostic, fault-tolerant harness for long-horizon software engineering research.

Every part sits behind a contract and can be replaced: the orchestrator, the provider router, the agent adapters, the review protocol, memory and evals. Any eligible model (Claude, Codex, Gemini, or a local model as the last fallback) can plan, code or review. A deterministic control plane owns admission, so no model certifies its own work and no single provider can stall a run.

- Architecture: [docs/architecture/theseus-v0.2.png](docs/architecture/theseus-v0.2.png)
- Design reviews: [docs/reviews/](docs/reviews/)

The bootstrap coordinator runs one step by default. See [OPERATING.md](OPERATING.md) for roles and handoffs.

Projects plug in through a project adapter. Private projects live in their own repositories and are never committed here.

## Bootstrap on Linux

Install uv, Git, GNU Make and the provider CLIs. Authenticate the CLIs as
the cron user. From the checkout run `uv venv --python 3.12`, then
`uv pip install --group dev` and `make check`. The scan checks tracked
files for common credential patterns. Keep secrets outside the checkout.

Run `.venv/bin/python -m theseus.coordinator --steps 3` for up to three
agent calls. The default timeout is 1200 seconds per command. Quota and
authentication failures put a provider on hold for one hour. Inspect
`runs/status.json` and `runs/providers.json` for local state.

Use `crontab -e` and replace the checkout path below. Include the CLI
installation directories in cron's PATH. Create `runs` with `mkdir -p runs`
before enabling the jobs. Publishing requires a configured origin and
noninteractive Git authentication.

```cron
SHELL=/bin/bash
PATH=/usr/local/bin:/usr/bin:/bin
*/10 * * * * cd /path/to/theseus && flock -n runs/coordinator.lock .venv/bin/python -m theseus.coordinator
*/10 * * * * cd /path/to/theseus && bash tools/publish.sh
*/15 * * * * cd /path/to/theseus && sh tools/watchdog.sh
```

The watchdog uses the modification time of the atomic status file for
the heartbeat. Alerts go to `runs/alerts.log`. External notification is
a stub until a channel is selected.
