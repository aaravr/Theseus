# 009d bounded static confirmation over `b992627` (Codex Goldfish)

Authority: Z0, 2026-12-29, item 1. This is one bounded review, and no repair is authorised. Fresh read-only Codex session (`codex exec -s read-only --skip-git-repo-check`, stdin closed) over a scratch input folder: the 009d brief and approval, the 009d round-2 acceptance, the 009-R2 approval and integration records, FP-001, the diff `cb28225..b992627` over `drafts/assurance`, and the accepted (`cb28225`) and integrated (`b992627`) copies of ledger, policy, routing, coordinator and the C1–C8 tests. Commands run (audited): read-only `ls`/`cat`/`grep`/`sed` only. Tokens: 31,159. Run 2026-12-29T00:07:12Z–2026-12-29T00:08:05Z. Evidence: `~/theseus-evidence/codex-logs/codex-009d-confirm-b992627/`. Recorded verbatim; the operator did not filter it. The operator separately confirmed, with `cmp`, that `coordinator.py` and `test_coordinator.py` are byte-identical.

---

## 009d bounded static confirmation — `b992627`

**The 009d contract and C1–C8 remain valid unchanged.**

### Findings

**BLOCKING:** None.

**SHOULD-FIX:** None.

**NIT N1 — Stale controls documentation.** `files/coordinator.py:84–88` states that policy does not check its controls container. R2-A now performs that check at `files/policy.py:248–249`. A maintainer reading the coordinator docstring could incorrectly conclude that direct policy calls remain vulnerable to exhausted controls. This is documentation drift only, with no behavioural consequence.

### Component compatibility

| Call | Static confirmation |
|---|---|
| `ledger.fold(log)` | Unchanged exact-tuple input, `Facts` return and exception precedence. `files/ledger.py:603–622`. |
| `policy.decide(facts, controls, config.policy)` | Unchanged signature and `Decision` union. The added guard cannot reject an input that passed 009d. `files/policy.py:136,236–253,314–331`. |
| `routing.Role(launch.role.value)` | Both role values remain compatible. Single conversion preserved. `files/coordinator.py:115`, `files/routing.py:34–38`. |
| `routing.choose(...)` | Unchanged five arguments, eligibility semantics and `Chosen \| Wait \| Rejected` return. The four-argument `_apply` call matches its restored signature. `files/routing.py:211–216,245,260–301`. |
| `ledger.Assigned(...)` | Positional field order and types preserved. `files/ledger.py:39–45`, `files/coordinator.py:119–121`. |
| Test fixture `ledger.append(...)` | Unchanged tuple success result and rejection semantics. `files/ledger.py:625–647`. |

R2-B retains exact event-class validation, common rejection ordering and transition semantics (`files/ledger.py:212–258`). The wire constructors match the event declarations, and malformed wire values remain contained by `decode` (`files/ledger.py:32–54,423–492`).

### C1–C8 static traces

| Test | Confirmed literal expectations | Evidence |
|---|---|---|
| C1 | `not_started` → coder `alpha` (1,1) → reviewer `beta` (2,2) → `Done` | `files/test_coordinator.py:74–86` |
| C2 | Reviewer `gamma` (3,2) after both former coders. All three coders produce `no_eligible_provider`. | `files/test_coordinator.py:92–110`, `files/ledger.py:297–305`, `files/routing.py:266–271` |
| C3 | All eight policy holds pass through unchanged. Invalid routing history under launch produces `Rejected(unknown_control, 0)`. | `files/test_coordinator.py:132–156`, `files/policy.py:270–331`, `files/routing.py:239–241` |
| C4 | Reviewer `beta` (2,2), literal `"reviewer"`, exactly one production role conversion. | `files/test_coordinator.py:162–182`, `files/coordinator.py:115–121` |
| C5 | Exact inputs accepted, frozen configuration preserved, invalid containers and configurations raise `TypeError`, broken digest raises `IntegrityError`, exact pause holds. | `files/test_coordinator.py:200–266`, `files/coordinator.py:41–45,96–101`, `files/ledger.py:540–542,571–572` |
| C6 | Cooling `alpha` selects `beta` at T and `alpha` at T+1h. Quarantine selects `beta` at both tested instants. | `files/test_coordinator.py:272–286`, `files/routing.py:206–229,250–271` |
| C7 | Production imports remain allowlisted. All forbidden-import probes retain their expected findings. | `files/test_coordinator.py:291–344`, `files/coordinator.py:13–20` |
| C8 | Repeated reviewer `beta` (2,2), unchanged inputs. Timeout instead yields coder `alpha` (2,1). | `files/test_coordinator.py:350–364`, `files/policy.py:300–311` |

### Controls and exception boundary

`files/coordinator.py:96–101` checks controls first, configuration second, then folds the log and calls policy. `decide` delegates to `evaluate`, which repeats the identical exact-tuple predicate before reading controls (`files/policy.py:248–250,318`).

The same tuple reaches both checks without conversion or consumption. Generators, iterators, lists and hostile tuple subclasses fail at the coordinator boundary. Exact tuples pass both predicates. The redundancy is harmless, preserves exception precedence and changes no C5 expectation.

No new exception type or rejection reaches 009d callers under the approved contract. The proposed-event acceptance invariant retains its existing `now >= facts.last_at` precondition.

### Snapshot identity

Direct comparison of the complete supplied file contents confirms both pairs are byte-identical.

| File | `cb28225` | `b992627` | Result |
|---|---:|---:|---|
| `coordinator.py` | 4,470 bytes | 4,470 bytes | Identical |
| `test_coordinator.py` | 11,898 bytes | 11,898 bytes | Identical |

The supplied snapshots have different filesystem permission bits. Their contents match.

Static confirmation only. No repository code or tests were executed, and no files were modified. Executable verification and assurance admission remain pending.

VERDICT: GO