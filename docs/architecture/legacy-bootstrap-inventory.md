# Legacy bootstrap infrastructure: entry points and dependencies

**Status:** classification by Z0's decision of 2026-12-28.
- `theseus/coordinator.py` and its satellite scripts are **legacy bootstrap infrastructure, pending independent architectural assessment**.
- They are **not** the foundation of the Theseus core. They must not be extended, or promoted into it.

**Basis:** a read-only inventory of `develop` at 0ba2cd7. Nothing was executed.

## 1. Why the coordinator is classified as legacy

`run(steps, timeout)` (`theseus/coordinator.py:88-168`, 81 lines) does all of the following in one function:

| Concern | Where in `run` / module |
|---|---|
| Orchestration loop and stop conditions | `:91-93`, `:166-168` |
| Domain policy (review vs code, the no-eligible-reviewer block) | `:95`, `:121-139` |
| Provider selection and cooldown eligibility | `:107-120` (roster = `COMMANDS` order, `:10-15`) |
| Git history parsing and git commits | `:96-104`, `:127-137` |
| Persistence (`runs/*.json`, brief front-matter rewrite) | `:19-27`, `:96-97`, `:107`, `:123-126`, `:145`, `:155-161` |
| Process execution of provider CLIs and `make check` | `:30-54`, `:140`, `:147-153`, `:162-163` |
| Verification (running gates) | `:140`, `:162-165` |
| Failure classification and handling | `:42-54`, `:154-168` |
| Wall clock | `:108`, `:159` |

There are no ports, no injected dependencies and no typed domain state. State is held in dicts parsed from front matter and JSON. Policy can't be tested without a filesystem, git, subprocesses and the clock. `tests/test_loop.py` therefore has to monkeypatch module internals and build temporary repositories.

This is the coupling the Theseus core must avoid (see `craftsmanship-baseline.md`).

## 2. Entry points

| # | Entry point | Invoked by | What it does | Direct dependencies |
|---|---|---|---|---|
| E1 | `python -m theseus.coordinator [--steps N] [--timeout S]` (`coordinator.py:171-176`) | cron every 10 min under `flock -n runs/coordinator.lock` (`README.md:35`); manual runs | Picks the lowest increment not marked done, chooses a provider, launches its CLI, runs `make check`, records status | `docs/increments/NNN-*.md`; `runs/status.json`, `providers.json`, `coders.json`; `git log -p`, `git commit`; the provider CLIs `codex`, `gemini`, `claude` and `codex -p local` (`:10-15`); `make check`; `os.killpg`/`signal`; the UTC clock; `PATH` |
| E2 | `bash tools/publish.sh` | cron every 10 min (`README.md:36`) | Pushes local `main` to `origin/main` if the trailers show a reviewer distinct from the coder | `git fetch`, `git rev-list`, `git log` trailers, `git push`; `runs/publish.log`; network and Git credentials |
| E3 | `sh tools/watchdog.sh` | cron every 15 min (`README.md:37`) | Alerts on a stale heartbeat or a failure status | `runs/status.json` (mtime and contents); `runs/alerts.log`, `runs/watchdog.last`; `tools/notify.sh` |
| E4 | `tools/notify.sh` | E3 | Stub, exits 0 | none |
| E5 | `python tools/scan.py` | `make check` | Scans tracked and untracked files for credential patterns, reporting paths only | `git ls-files`; the filesystem |
| E6 | `make check` (`Makefile`) | E1; OPERATING.md coder and reviewer steps (suspended for the 009 line) | `pytest -q`, `ruff check .`, E5 | `.venv` with pytest and ruff (`pyproject.toml` dev group) |
| E7 | `tests/test_loop.py` | E6 | Tests E1 to E5 through monkeypatching and temporary git repositories | `theseus.coordinator` internals; `subprocess`; git |
| E8 | Agent instruction entry: `OPERATING.md`, through `AGENTS.md`, `CLAUDE.md` and `GEMINI.md` | Every agent CLI | The process rules that E1 partly implements | none (documents) |

**Not entry points:**
- `drafts/assurance/ledger/` (on `feature/009a-successor-ledger`) is a pure library with no `__main__`. It has no dependency on, and isn't depended on by, any of E1–E8.
- E1's queue glob, `[0-9][0-9][0-9]-*.md` (`coordinator.py:58`), doesn't match `009a-successor-ledger.md`. So the legacy coordinator never dispatches that increment. This is consistent with Z0's "not automatic coordinator dispatch".

## 3. Dependency graph (current)

```
cron ──> E1 coordinator.run ──┬─> filesystem (docs/increments, runs/*.json)
                              ├─> git (log -p, commit)
                              ├─> provider CLIs (codex, gemini, claude, codex -p local)
                              ├─> make check ──> pytest, ruff, E5 scan ──> git ls-files
                              ├─> process groups / signals
                              └─> wall clock
cron ──> E2 publish.sh ──> git fetch/rev-list/log/push ──> origin (network)
cron ──> E3 watchdog.sh ──> runs/status.json (written by E1) ──> E4 notify.sh
```

The coupling points between scripts are the files in `runs/`: E1 writes `status.json`, and E3 reads its contents and mtime. There is no typed contract between them.

## 4. Rules from this classification

1. **No extension.** No new feature, policy or provider logic is added to E1–E3.
   - Changes to the legacy code are limited to defects and containment fixes approved by Z0.
   - The planned extraction into `theseus-assurance` (roadmap 0A.2 and 0A.4) treats the legacy code as **source material to re-derive behaviour from**, not as code to move as it is. Only behaviour that a brief restates and tests is carried forward.
2. **No promotion.** Nothing in the new core imports `theseus.coordinator` or `tools/`. The 009 line's static import probes (for example, 009a-successor L10) already enforce this for the ledger.
3. **Coexistence.** E1–E8 keep running as they are until the new core replaces them through a separately approved increment. Their containment restrictions are unchanged.
4. **Assessment.** An independent architectural assessment of the legacy code is still pending. This document records structure and dependencies only. It makes no correctness or security claim about the legacy code.

## 5. Operational status (read-only inspection, 2026-12-28)

| Check | Result |
|---|---|
| The user crontab (`crontab -l`) | Present but **empty**: no coordinator, publish or watchdog entries |
| `/etc/cron*` | No Theseus entries; only the system `e2scrub_all` |
| systemd user timers | None matching `theseus`, `coordinator` or `launcher` |
| Running processes | No `theseus.coordinator`, `tools/publish.sh` or `tools/watchdog.sh` process |
| `runs/` in the main checkout | No `status.json` heartbeat. The last `publish.log` entry is `2026-12-23T18:30:03Z` ("waiting for a single known reviewer"), and there is none since. `providers.json` holds a stale Gemini hold that expired on 2026-12-24 |

**The legacy coordinator is dormant.** It has no unattended execution, no cron dispatch and no publication.

## 6. Z0's decision on the legacy coordinator (2026-12-28)

The legacy coordinator is preserved as **historical bootstrap infrastructure**.
- **Do not resume** its unattended execution, cron dispatch or publication mechanisms (E1–E3). The cron block in `README.md` is a historical record, not an instruction to follow.
- **The existing containment restrictions take precedence over legacy instructions.** That includes `README.md` and the parts of `OPERATING.md` that the legacy coordinator implements: the "Run `make check`" steps, `tools/publish.sh` pushing, and "Commands to run another agent headless".
