"""Start an increment or advance it by at most one assignment (009e).

Reads establish candidates for recovery. Only a fenced store commit
establishes a durable recovery, assignment or outcome. Execution occurs
after the assignment acknowledgement and before the outcome proposal.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Literal, TypeGuard

import drafts.assurance.application.coordinator as _coordinator
import drafts.assurance.ledger.ledger as _ledger
import drafts.assurance.routing.routing as _routing
from drafts.assurance.application.config import (
    ConfigError,
    ConfigSnapshot,
    build,
    digest,
)
from drafts.assurance.application.ports import (
    AssignmentRunner,
    Busy,
    Clock,
    ControlSource,
    Lease,
    LedgerStore,
    RunResult,
    StoreConflict,
)


# --- Public results -------------------------------------------------------


@dataclass(frozen=True)
class StartOk:
    anchor: _ledger.AnchorOk


StartReason = Literal[
    "busy", "not_empty", "invalid_clock", "config_invalid",
    "store_conflict", "ledger_rejected",
]


@dataclass(frozen=True)
class StartHalted:
    reason: StartReason


StartResult = StartOk | StartHalted


class HaltReason(Enum):
    not_started = "not_started"
    config_invalid = "config_invalid"
    config_mismatch = "config_mismatch"
    invalid_clock = "invalid_clock"
    clock_regression = "clock_regression"
    store_conflict = "store_conflict"
    ledger_rejected = "ledger_rejected"
    integrity = "integrity"


@dataclass(frozen=True)
class Ran:
    """Both the assignment and its outcome were acknowledged."""

    assigned: _ledger.Assigned
    outcome: _ledger.Outcome
    recovered: _ledger.Outcome | None


@dataclass(frozen=True)
class Held:
    reason: _coordinator.PolicyHold | _coordinator.RouteHold
    recovered: _ledger.Outcome | None


@dataclass(frozen=True)
class BusyResult:
    pass


@dataclass(frozen=True)
class Halted:
    reason: HaltReason
    detail: _ledger.Rejection | None = None


CycleResult = Ran | Held | BusyResult | Halted

_Log = tuple[_ledger.Record, ...]
_State = tuple[_Log, _ledger.AnchorOk, _ledger.Facts]
_Event = _ledger.Started | _ledger.Assigned | _ledger.Outcome
_Controls = tuple[object, ...]
_RoutingControl = (
    _routing.CooldownStarted | _routing.ProviderReturned | _routing.Quarantined
)


# --- Storage --------------------------------------------------------------


def _require_lease(lease: object) -> None:
    if type(lease) is not Lease or type(lease.epoch) is not int:
        raise TypeError("store acquisition must yield an exact Lease with an int epoch")


def _read(store: LedgerStore, lease: Lease) -> _Log:
    """Reject unstable reads before inspecting even their length."""
    log = store.read(lease)
    if type(log) is not tuple:
        raise TypeError("store read must be an exact tuple")
    return log


def _load(store: LedgerStore, lease: Lease) -> _State | Halted:
    """Derive the anchor and projection from the same read."""
    log = _read(store, lease)
    integrity = _ledger.verify_internal(log)
    if type(integrity) is _ledger.IntegrityError:
        return Halted(HaltReason.integrity)
    anchor = _ledger.AnchorOk(integrity.length, integrity.head)
    try:
        facts = _ledger.fold(log)
    except _ledger.LedgerRejection:
        return Halted(HaltReason.integrity)
    if not log:
        return Halted(HaltReason.not_started)
    return log, anchor, facts


def _persist(
    store: LedgerStore,
    lease: Lease,
    log: _Log,
    anchor: _ledger.AnchorOk,
    event: _Event,
) -> _State | Halted:
    """Validate locally, then expose the extension only after commitment."""
    extended = _ledger.append(log, event)
    if type(extended) is _ledger.Rejected:
        return Halted(HaltReason.ledger_rejected, extended.reason)
    updated, facts = extended
    committed = store.append(lease, anchor, updated[-1])
    if type(committed) is StoreConflict:
        return Halted(HaltReason.store_conflict)
    if type(committed) is not _ledger.AnchorOk:
        raise TypeError("store acknowledgement must be an exact AnchorOk")
    if type(committed.length) is not int or type(committed.head) is not str:
        raise TypeError("anchor length and head must be exact int and str")
    expected_ack = _ledger.AnchorOk(len(updated), updated[-1].digest)
    if committed != expected_ack:
        raise ValueError("store acknowledgement does not match the proposed extension")
    return updated, committed, facts


# --- Inputs ---------------------------------------------------------------


def _require_snapshot(snapshot: ConfigSnapshot) -> None:
    if type(snapshot) is not ConfigSnapshot:
        raise TypeError("snapshot must be an exact ConfigSnapshot")


def _snapshot_controls(source: ControlSource) -> tuple[_Controls, _Controls]:
    """Capture both inputs before any recovery or dispatch write."""
    pc = source.policy_controls()
    if type(pc) is not tuple:
        raise TypeError("policy controls must be an exact tuple")
    rc = source.routing_controls()
    if type(rc) is not tuple:
        raise TypeError("routing controls must be an exact tuple")
    return pc, rc


def _check_binding(
    snapshot: ConfigSnapshot, facts: _ledger.Facts,
) -> _coordinator.CoordinatorConfig | Halted:
    config = build(snapshot)
    if type(config) is ConfigError:
        return Halted(HaltReason.config_invalid)
    if facts.config_digest != digest(config):
        return Halted(HaltReason.config_mismatch)
    return config


def _valid_now(value: object) -> TypeGuard[datetime]:
    return (
        type(value) is datetime
        and value.tzinfo is timezone.utc
        and 2000 <= value.year <= 9999
    )


def _read_time(clock: Clock, facts: _ledger.Facts) -> datetime | Halted:
    """Compare only valid instants against the latest durable projection."""
    now = clock.now()
    if not _valid_now(now):
        return Halted(HaltReason.invalid_clock)
    if facts.last_at is not None and now < facts.last_at:
        return Halted(HaltReason.clock_regression)
    return now


# --- Start ----------------------------------------------------------------


def _start_empty(
    store: LedgerStore,
    lease: Lease,
    snapshot: ConfigSnapshot,
    increment: str,
    clock: Clock,
) -> StartResult:
    log = _read(store, lease)
    if log:
        return StartHalted("not_empty")
    config = build(snapshot)
    if type(config) is ConfigError:
        return StartHalted("config_invalid")
    now = clock.now()
    if not _valid_now(now):
        return StartHalted("invalid_clock")
    event = _ledger.Started(now, increment, digest(config))
    anchor = _ledger.AnchorOk(0, _ledger.GENESIS)
    stored = _persist(store, lease, log, anchor, event)
    if type(stored) is Halted:
        if stored.reason is HaltReason.store_conflict:
            return StartHalted("store_conflict")
        return StartHalted("ledger_rejected")
    return StartOk(stored[1])


def start(
    store: LedgerStore, snapshot: ConfigSnapshot, increment: str, clock: Clock,
) -> StartResult:
    """Bind a validated configuration to an empty store under a fresh lease."""
    _require_snapshot(snapshot)
    lease = store.acquire()
    if type(lease) is Busy:
        return StartHalted("busy")
    _require_lease(lease)
    try:
        return _start_empty(store, lease, snapshot, increment, clock)
    finally:
        store.release(lease)


# --- Recovery and routing history -----------------------------------------


def _recover(
    store: LedgerStore, lease: Lease, state: _State, now: datetime,
) -> tuple[_State, _ledger.Outcome | None] | Halted:
    """A read suggests a crash. The fenced append decides ownership."""
    log, anchor, facts = state
    candidate = facts.open_assignment
    if candidate is None:
        return state, None
    crash = _ledger.Outcome(
        now, candidate.assignment, candidate.provider, "crash", None,
    )
    stored = _persist(store, lease, log, anchor, crash)
    if type(stored) is Halted:
        return stored
    return stored, crash


def _derived(log: _Log) -> tuple[_routing.CooldownStarted, ...]:
    """Recover original instants from the already verified ledger bytes."""
    entries: list[_routing.CooldownStarted] = []
    for record in log:
        event = _ledger.decode(record.payload)
        if type(event) is _ledger.Outcome and event.exit_class in ("quota", "auth"):
            entries.append(_routing.CooldownStarted(event.provider, event.at))
    return tuple(entries)


def _timed_control(entry: object) -> TypeGuard[_RoutingControl]:
    """Establish only what the merge needs to compare instants safely."""
    if not (
        type(entry) is _routing.CooldownStarted
        or type(entry) is _routing.ProviderReturned
        or type(entry) is _routing.Quarantined
    ):
        return False
    return _valid_now(entry.at)


def _history(log: _Log, rc: _Controls) -> _Controls:
    """Stable merge with derived entries first on ties.

    Leave a malformed control and its suffix intact for routing to
    diagnose. Remaining derived entries retain their own source order.
    """
    derived = _derived(log)
    merged: list[object] = []
    index = 0
    for position, entry in enumerate(rc):
        if not _timed_control(entry):
            merged.extend(rc[position:])
            break
        while index < len(derived) and derived[index].at <= entry.at:
            merged.append(derived[index])
            index += 1
        merged.append(entry)
    merged.extend(derived[index:])
    return tuple(merged)


# --- One cycle ------------------------------------------------------------


@dataclass(frozen=True)
class AdvanceIncrement:
    """Advance once with fresh local state and a single release attempt.

    The snapshot is the only retained configuration. A runner defect
    propagates, leaving closure to a later fenced recovery if necessary.
    """

    store: LedgerStore
    runner: AssignmentRunner
    clock: Clock
    controls: ControlSource
    snapshot: ConfigSnapshot

    def __post_init__(self) -> None:
        _require_snapshot(self.snapshot)

    def run_once(self) -> CycleResult:
        """Acquire, check inputs, recover, decide and dispatch at most once."""
        lease = self.store.acquire()
        if type(lease) is Busy:
            return BusyResult()
        _require_lease(lease)
        try:
            state = _load(self.store, lease)
            if type(state) is Halted:
                return state
            pc, rc = _snapshot_controls(self.controls)
            config = _check_binding(self.snapshot, state[2])
            if type(config) is Halted:
                return config
            now = _read_time(self.clock, state[2])
            if type(now) is Halted:
                return now
            recovery = _recover(self.store, lease, state, now)
            if type(recovery) is Halted:
                return recovery
            current, recovered = recovery
            history = _history(current[0], rc)
            step = _coordinator.next_step(current[0], pc, history, config, now)
            if type(step) is _coordinator.Hold:
                return Held(step.reason, recovered)
            return self._dispatch(lease, current, step.event, recovered)
        finally:
            self.store.release(lease)

    def _dispatch(
        self,
        lease: Lease,
        state: _State,
        assigned: _ledger.Assigned,
        recovered: _ledger.Outcome | None,
    ) -> Ran | Halted:
        """A conflicting assignment never reaches the runner."""
        log, anchor, _ = state
        stored = _persist(self.store, lease, log, anchor, assigned)
        if type(stored) is Halted:
            return stored
        result = self.runner.run(assigned)
        return self._complete(lease, stored, assigned, result, recovered)

    def _complete(
        self,
        lease: Lease,
        state: _State,
        assigned: _ledger.Assigned,
        result: RunResult,
        recovered: _ledger.Outcome | None,
    ) -> Ran | Halted:
        """Check time against the committed assignment before closing it."""
        log, anchor, facts = state
        at = _read_time(self.clock, facts)
        if type(at) is Halted:
            return at
        outcome = _ledger.Outcome(
            at, assigned.assignment, assigned.provider,
            result.exit_class, result.verdict,
        )
        stored = _persist(self.store, lease, log, anchor, outcome)
        if type(stored) is Halted:
            return stored
        return Ran(assigned, outcome, recovered)
