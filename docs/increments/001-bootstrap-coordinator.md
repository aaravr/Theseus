---
status: done
coder: codex
reviewer: claude
round: 2
---
# 001 · Bootstrap: make check, coordinator, watchdog

Goal: the loop in OPERATING.md runs unattended, without any one agent or person driving it.

1. **`make check`.** pytest (with a `tests/` folder), ruff, and a secret scan over tracked files. It fails on any finding. Add `pyproject.toml` (Python 3.12, uv).
2. **`theseus/coordinator.py`.** A deterministic Python script with no model inside, which applies OPERATING.md:
   - pick the increment;
   - pick the coder and reviewer by roster order and `runs/providers.json`;
   - run the agent headless with the standard prompt and a timeout;
   - classify the exit (ok, quota, auth, timeout, crash), marking a provider out on quota or auth;
   - run `make check` itself after coding;
   - never let a provider review its own round;
   - stop on `blocked`, with no eligible provider, or after N steps.

   Write a heartbeat and the current state to `runs/status.json`. Tests use scripted fake agents, never real CLIs.
3. **`tools/watchdog.sh`.** Plain shell for cron. If the heartbeat is older than 30 minutes, the increment is `blocked`, or the queue is done, append one line to `runs/alerts.log` and call `tools/notify.sh` (a stub for now: the channel is not chosen yet).
4. **Review `tools/publish.sh`** and fix it if needed.
5. **README:** how to install the cron lines (coordinator every 10 minutes with a lock, publish every 10, watchdog every 15).

Out of scope: the full router, the sandboxes, contracts.md. Those are later increments.
