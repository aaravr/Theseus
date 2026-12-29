"""Acceptance tests E1-E12 for 009e, including the accepted addendum A1.

Written before the implementation. Static review only: no agent runs them.

Expected records are built from literal events through ledger.append.
Additional digest vectors use independent, literal canonical byte strings.
All interleavings are synchronous. Expiry is explicitly simulated.
"""

import ast
import hashlib
from collections.abc import Mapping
from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone, tzinfo
from pathlib import Path

import pytest

import drafts.assurance.ledger.ledger as ledger
import drafts.assurance.policy.policy as policy
import drafts.assurance.routing.routing as routing
from drafts.assurance.adapters.fakes import (
    InMemoryLedgerStore,
    ScriptedRunner,
    StaticControls,
    SteppingClock,
)
from drafts.assurance.application.config import (
    COOLDOWN_SECONDS_MAX,
    ConfigError,
    ConfigSnapshot,
    build,
    digest,
    load_config,
)
from drafts.assurance.application.coordinator import CoordinatorConfig
from drafts.assurance.application.cycle import (
    AdvanceIncrement,
    BusyResult,
    CycleResult,
    Halted,
    HaltReason,
    Held,
    Ran,
    StartHalted,
    StartOk,
    StartResult,
    start,
)
from drafts.assurance.application.ports import (
    AssignmentRunner,
    Busy,
    Clock,
    ControlSource,
    Lease,
    LedgerStore,
    NotHeld,
    Released,
    RunResult,
    StoreConflict,
)

T = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
EARLIER = T - timedelta(microseconds=1)
FIRST = datetime(2000, 1, 1, tzinfo=timezone.utc)
LAST = datetime(9999, 12, 31, 23, 59, 59, 999999, tzinfo=timezone.utc)
INCREMENT = "009e-acceptance"
ROSTER = ("alpha", "beta", "gamma")
DIGEST = "54df53ed7584296bf86f085927db8a2e99d93944a0df97fdb780e9e84d12f518"
ONE_ATTEMPT_BYTES = (
    b'{"attempt_bound":1,"cooldown_microseconds":3600000000,'
    b'"failover_bound":2,"roster":["alpha","beta","gamma"]}'
)
ONE_SECOND_BYTES = (
    b'{"attempt_bound":2,"cooldown_microseconds":1000000,'
    b'"failover_bound":2,"roster":["alpha","beta","gamma"]}'
)
MAX_SECONDS_BYTES = (
    b'{"attempt_bound":2,"cooldown_microseconds":252455616000000000,'
    b'"failover_bound":2,"roster":["alpha","beta","gamma"]}'
)
ONE_ATTEMPT_DIGEST = hashlib.sha256(ONE_ATTEMPT_BYTES).hexdigest()
ONE_SECOND_DIGEST = hashlib.sha256(ONE_SECOND_BYTES).hexdigest()
MAX_SECONDS_DIGEST = hashlib.sha256(MAX_SECONDS_BYTES).hexdigest()

SNAPSHOT = ConfigSnapshot(2, 2, ROSTER, 3600)
START = ledger.Started(T, INCREMENT, DIGEST)
X = ledger.Assigned(T, 1, 1, "coder", "alpha")
X_OK = ledger.Outcome(T, 1, "alpha", "ok", None)
X_CRASH = ledger.Outcome(T, 1, "alpha", "crash", None)
Y = ledger.Assigned(T, 2, 1, "coder", "alpha")
Y_OK = ledger.Outcome(T, 2, "alpha", "ok", None)
REVIEW = ledger.Assigned(T, 2, 2, "reviewer", "beta")
GO = ledger.Outcome(T, 2, "beta", "ok", "GO")
OK = RunResult("ok", None)
PAUSE = (policy.PauseRequested(),)
PAUSED = policy.Wait(policy.WaitReason.z0_pause)
EMPTY_ANCHOR = ledger.AnchorOk(0, ledger.GENESIS)


def raw_config(**changes):
    raw = {
        "attempt_bound": 2,
        "failover_bound": 2,
        "roster": ["alpha", "beta", "gamma"],
        "cooldown_seconds": 3600,
    }
    raw.update(changes)
    return raw


def log_of(*events):
    """Apply the accepted ledger encoding and chain rule to literal events."""
    log = ()
    for event in events:
        result = ledger.append(log, event)
        assert type(result) is tuple
        log = result[0]
    return log


def anchor_of(*events):
    log = log_of(*events)
    return ledger.AnchorOk(len(log), log[-1].digest) if log else EMPTY_ANCHOR


def assert_stored(store, *events):
    assert type(store.records) is tuple
    assert store.records == log_of(*events)


class _ObservedStore(InMemoryLedgerStore):
    """Test-side observation of port calls, including unsuccessful attempts."""

    def __init__(self):
        super().__init__()
        self.acquisitions = []
        self.reads = []
        self.appends = []
        self.releases = []
        self.release_results = []

    def acquire(self):
        result = super().acquire()
        self.acquisitions.append(result)
        return result

    def read(self, lease):
        self.reads.append(lease)
        return super().read(lease)

    def append(self, lease, expected, record):
        result = super().append(lease, expected, record)
        self.appends.append((lease, expected, record, result))
        return result

    def release(self, lease):
        self.releases.append(lease)
        result = super().release(lease)
        self.release_results.append(result)
        return result


def seed(*events, store=None, expire=False):
    """Seed through the port under a real fake-store lease."""
    if store is None:
        store = _ObservedStore()
    lease = store.acquire()
    assert type(lease) is Lease
    anchor = EMPTY_ANCHOR
    for record in log_of(*events):
        anchor = store.append(lease, anchor, record)
        assert anchor == ledger.AnchorOk(record.seq + 1, record.digest)
    if expire:
        store.expire(lease)
    else:
        assert store.release(lease) == Released()
    assert store.current_lease is None
    assert_stored(store, *events)
    return store


def cycle(store, runner, *times, snapshot=SNAPSHOT, pc=(), rc=()):
    return AdvanceIncrement(
        store, runner, SteppingClock(times), StaticControls(pc, rc), snapshot,
    )


def assert_released(store, lease):
    assert store.releases.count(lease) == 1
    assert store.release_results[-1] == Released()
    assert store.current_lease is None


# --- E1 lifecycle ---------------------------------------------------------


def test_e1_lifecycle():
    store = _ObservedStore()
    runner = ScriptedRunner((OK, RunResult("ok", "GO")))
    clock = SteppingClock((T, T, T, T, T, T))
    operation = AdvanceIncrement(store, runner, clock, StaticControls(), SNAPSHOT)

    assert start(store, SNAPSHOT, INCREMENT, clock) == StartOk(anchor_of(START))
    assert_stored(store, START)
    assert_released(store, store.acquisitions[0])

    assert operation.run_once() == Ran(X, X_OK, None)
    assert_stored(store, START, X, X_OK)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[1])

    assert operation.run_once() == Ran(REVIEW, GO, None)
    assert_stored(store, START, X, X_OK, REVIEW, GO)
    assert runner.calls == (X, REVIEW)
    assert_released(store, store.acquisitions[2])

    assert operation.run_once() == Held(policy.Done(), None)
    assert_stored(store, START, X, X_OK, REVIEW, GO)
    assert runner.calls == (X, REVIEW)
    assert_released(store, store.acquisitions[3])
    assert store.releases == store.acquisitions
    assert store.release_results == [Released(), Released(), Released(), Released()]


def test_e1_empty_cycle_does_not_start_itself():
    store = _ObservedStore()
    runner = ScriptedRunner(())
    assert cycle(store, runner).run_once() == Halted(HaltReason.not_started, None)
    assert_stored(store)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[0])


# --- E2 write-ahead -------------------------------------------------------


def test_e2_assignment_is_durable_before_run():
    store = seed(START)
    seen = []

    def inspect(event):
        assert event == X
        assert_stored(store, START, X)
        assert store.records[-1] == log_of(START, X)[-1]
        assert store.current_lease == store.acquisitions[-1]
        seen.append(event)
        return OK

    runner = ScriptedRunner((inspect,))
    assert cycle(store, runner, T, T).run_once() == Ran(X, X_OK, None)
    assert seen == [X]
    assert runner.calls == (X,)
    assert_stored(store, START, X, X_OK)
    lease = store.acquisitions[-1]
    assert store.appends[-2:] == [
        (lease, anchor_of(START), log_of(START, X)[-1], anchor_of(START, X)),
        (
            lease, anchor_of(START, X), log_of(START, X, X_OK)[-1],
            anchor_of(START, X, X_OK),
        ),
    ]
    assert_released(store, lease)


def test_e2_assignment_conflict_prevents_run():
    store = seed(START)
    store.conflict_next()
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T).run_once() == Halted(HaltReason.store_conflict, None)
    assert runner.calls == ()
    assert_stored(store, START)
    lease = store.acquisitions[-1]
    assert store.appends[-1] == (
        lease, anchor_of(START), log_of(START, X)[-1], StoreConflict(),
    )
    assert_released(store, lease)


def test_e2_start_conflict_stores_nothing():
    store = _ObservedStore()
    store.conflict_next()
    assert start(store, SNAPSHOT, INCREMENT, SteppingClock((T,))) == (
        StartHalted("store_conflict")
    )
    assert_stored(store)
    assert_released(store, store.acquisitions[0])


# --- E3 recovery and budget ----------------------------------------------


def test_e3_expired_assignment_is_charged_once_then_retried():
    store = seed(START, X, expire=True)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T, T).run_once() == Ran(Y, Y_OK, X_CRASH)
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    assert runner.calls == (Y,)
    assert_released(store, store.acquisitions[-1])

    assert cycle(store, runner, T, pc=PAUSE).run_once() == Held(PAUSED, None)
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    assert runner.calls == (Y,)


def test_e3_single_attempt_is_exhausted_by_recovery():
    snapshot = ConfigSnapshot(1, 2, ROSTER, 3600)
    started = ledger.Started(T, INCREMENT, ONE_ATTEMPT_DIGEST)
    store = seed(started, X, expire=True)
    runner = ScriptedRunner(())
    blocked = policy.Blocked(policy.BlockReason.attempt_exhausted)
    assert cycle(store, runner, T, snapshot=snapshot).run_once() == (
        Held(blocked, X_CRASH)
    )
    assert_stored(store, started, X, X_CRASH)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])

    assert cycle(store, runner, T, snapshot=snapshot).run_once() == Held(blocked, None)
    assert_stored(store, started, X, X_CRASH)
    assert runner.calls == ()


# --- E4 runner failure ----------------------------------------------------


class _RunnerDefect(Exception):
    pass


class _ReleaseDefect(Exception):
    pass


class _ReadDefect(Exception):
    pass


def test_e4_reported_crash_is_an_outcome():
    store = seed(START)
    runner = ScriptedRunner((RunResult("crash", None),))
    assert cycle(store, runner, T, T).run_once() == Ran(X, X_CRASH, None)
    assert_stored(store, START, X, X_CRASH)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[-1])


def test_e4_runner_exception_propagates_then_next_cycle_recovers_once():
    store = seed(START)
    defect = _RunnerDefect("runner defect")

    def fail(event):
        assert event == X
        assert_stored(store, START, X)
        raise defect

    runner = ScriptedRunner((fail, OK))
    with pytest.raises(_RunnerDefect) as caught:
        cycle(store, runner, T).run_once()
    assert caught.value is defect
    assert_stored(store, START, X)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[-1])

    assert cycle(store, runner, T, T).run_once() == Ran(Y, Y_OK, X_CRASH)
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    assert runner.calls == (X, Y)
    assert_released(store, store.acquisitions[-1])


def test_e4_missing_reviewer_verdict_is_rejected_by_ledger():
    store = seed(START, X, X_OK)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T, T).run_once() == Halted(
        HaltReason.ledger_rejected, ledger.Rejection.missing_verdict,
    )
    assert_stored(store, START, X, X_OK, REVIEW)
    assert runner.calls == (REVIEW,)
    assert_released(store, store.acquisitions[-1])


# --- E5 cooldown ingestion ------------------------------------------------


@pytest.mark.parametrize("exit_class", ["quota", "auth"])
@pytest.mark.parametrize(("now", "provider"), [
    (T + timedelta(minutes=59), "beta"),
    (T + timedelta(hours=1), "alpha"),
])
def test_e5_cooldown_from_outcome_has_inclusive_expiry(exit_class, now, provider):
    first_outcome = ledger.Outcome(T, 1, "alpha", exit_class, None)
    store = seed(START, X, first_outcome)
    runner = ScriptedRunner((OK,))
    retry = ledger.Assigned(now, 2, 1, "coder", provider)
    completed = ledger.Outcome(now, 2, provider, "ok", None)
    assert cycle(store, runner, now, now).run_once() == Ran(retry, completed, None)
    assert_stored(store, START, X, first_outcome, retry, completed)
    assert runner.calls == (retry,)


@pytest.mark.parametrize(("exit_class", "controls"), [
    ("timeout", ()),
    ("quota", (routing.ProviderReturned("alpha", T),)),
    ("auth", (routing.ProviderReturned("alpha", T),)),
])
def test_e5_timeout_and_same_instant_return_leave_alpha_eligible(exit_class, controls):
    first_outcome = ledger.Outcome(T, 1, "alpha", exit_class, None)
    store = seed(START, X, first_outcome)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T, T, rc=controls).run_once() == Ran(Y, Y_OK, None)
    assert_stored(store, START, X, first_outcome, Y, Y_OK)
    assert runner.calls == (Y,)


def test_e5_decreasing_controls_reach_router_unsorted():
    quota = ledger.Outcome(T, 1, "alpha", "quota", None)
    store = seed(START, X, quota)
    runner = ScriptedRunner(())
    controls = (
        routing.CooldownStarted("beta", T + timedelta(minutes=2)),
        routing.CooldownStarted("gamma", T + timedelta(minutes=1)),
    )
    assert cycle(store, runner, T + timedelta(minutes=3), rc=controls).run_once() == (
        Held(routing.Rejected(routing.RejectReason.time_regression, 2), None)
    )
    assert_stored(store, START, X, quota)
    assert runner.calls == ()


def test_e5_controls_before_and_after_derived_entry_keep_their_order():
    quota = ledger.Outcome(T, 1, "alpha", "quota", None)
    store = seed(START, X, quota)
    runner = ScriptedRunner((OK,))
    now = T + timedelta(minutes=1)
    controls = (
        routing.CooldownStarted("beta", EARLIER),
        routing.ProviderReturned("alpha", now),
    )
    retry = ledger.Assigned(now, 2, 1, "coder", "alpha")
    completed = ledger.Outcome(now, 2, "alpha", "ok", None)
    assert cycle(store, runner, now, now, rc=controls).run_once() == (
        Ran(retry, completed, None)
    )
    assert_stored(store, START, X, quota, retry, completed)
    assert runner.calls == (retry,)


# --- E6 RT-3 and A1.5 -----------------------------------------------------


def test_e6_literal_vector_and_snapshot_semantics():
    raw = raw_config()
    snapshot = load_config(raw)
    assert type(snapshot) is ConfigSnapshot
    assert snapshot == ConfigSnapshot(2, 2, ("alpha", "beta", "gamma"), 3600)
    raw["roster"][0] = "delta"
    raw["roster"].append("epsilon")
    raw["attempt_bound"] = 1
    assert snapshot == ConfigSnapshot(2, 2, ("alpha", "beta", "gamma"), 3600)
    with pytest.raises(FrozenInstanceError):
        snapshot.attempt_bound = 1

    first = build(snapshot)
    second = build(snapshot)
    assert first == second == CoordinatorConfig(
        policy.PolicyConfig(2, 2),
        routing.RoutingConfig(("alpha", "beta", "gamma"), timedelta(hours=1)),
    )
    assert first is not second
    assert first.policy is not second.policy
    assert first.routing is not second.routing
    assert digest(first) == DIGEST
    assert digest(second) == DIGEST


def test_e6_different_snapshot_cannot_recover_or_dispatch():
    store = _ObservedStore()
    assert start(store, SNAPSHOT, INCREMENT, SteppingClock((T,))) == (
        StartOk(anchor_of(START))
    )
    lease = store.acquire()
    assert type(lease) is Lease
    assert store.append(lease, anchor_of(START), log_of(START, X)[-1]) == (
        anchor_of(START, X)
    )
    store.expire(lease)
    different = load_config(raw_config(attempt_bound=1))
    assert different == ConfigSnapshot(1, 2, ROSTER, 3600)
    runner = ScriptedRunner(())
    assert cycle(store, runner, snapshot=different).run_once() == (
        Halted(HaltReason.config_mismatch, None)
    )
    assert_stored(store, START, X)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


def test_e6_altered_snapshot_fails_at_use_before_clock_or_write():
    snapshot = load_config(raw_config())
    store = seed(START, X, expire=True)
    runner = ScriptedRunner(())
    operation = cycle(store, runner, snapshot=snapshot)
    object.__setattr__(snapshot, "roster", ["alpha", "beta", "gamma"])
    assert build(snapshot) == ConfigError("roster")
    assert operation.run_once() == Halted(HaltReason.config_invalid, None)
    assert_stored(store, START, X)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])

    empty = _ObservedStore()
    assert start(empty, snapshot, INCREMENT, SteppingClock(())) == (
        StartHalted("config_invalid")
    )
    assert_stored(empty)
    assert_released(empty, empty.acquisitions[0])


class _SnapshotSubclass(ConfigSnapshot):
    pass


@pytest.mark.parametrize("invalid", [
    _SnapshotSubclass(2, 2, ROSTER, 3600),
    policy.PolicyConfig(2, 2),
    routing.RoutingConfig(ROSTER, timedelta(hours=1)),
    CoordinatorConfig(
        policy.PolicyConfig(2, 2), routing.RoutingConfig(ROSTER, timedelta(hours=1)),
    ),
    raw_config(),
])
def test_e6_only_exact_snapshots_enter_the_runtime(invalid):
    store = _ObservedStore()
    runner = ScriptedRunner(())
    with pytest.raises(TypeError):
        start(store, invalid, INCREMENT, SteppingClock(()))
    with pytest.raises(TypeError):
        cycle(store, runner, snapshot=invalid)
    assert store.acquisitions == []
    assert_stored(store)
    assert runner.calls == ()


def test_e6_missing_or_extra_key_is_refused():
    missing = raw_config()
    del missing["roster"]
    assert type(load_config(missing)) is ConfigError
    assert type(load_config(raw_config(extra=1))) is ConfigError


@pytest.mark.parametrize(("seconds", "expected_digest"), [
    (1, ONE_SECOND_DIGEST),
    (3600, DIGEST),
    (252_455_616_000, MAX_SECONDS_DIGEST),
])
def test_e6_cooldown_domain_and_exact_digest_encoding(seconds, expected_digest):
    assert COOLDOWN_SECONDS_MAX == 252_455_616_000
    snapshot = load_config(raw_config(cooldown_seconds=seconds))
    assert snapshot == ConfigSnapshot(2, 2, ROSTER, seconds)
    config = build(snapshot)
    assert config == CoordinatorConfig(
        policy.PolicyConfig(2, 2), routing.RoutingConfig(ROSTER, timedelta(seconds=seconds)),
    )
    assert digest(config) == expected_digest


@pytest.mark.parametrize("seconds", [252_455_616_001, 10**30, 0, -1])
def test_e6_cooldown_outside_domain_is_a_config_error(seconds):
    assert load_config(raw_config(cooldown_seconds=seconds)) == (
        ConfigError("cooldown_seconds")
    )
    altered = ConfigSnapshot(2, 2, ROSTER, 3600)
    object.__setattr__(altered, "cooldown_seconds", seconds)
    assert build(altered) == ConfigError("cooldown_seconds")


def test_e6_maximum_cooldown_spans_entire_valid_time_range():
    snapshot = load_config(raw_config(cooldown_seconds=252_455_616_000))
    assert snapshot == ConfigSnapshot(2, 2, ROSTER, 252_455_616_000)
    config = build(snapshot)
    assert config.routing.cooldown == timedelta(days=2_921_940)
    assert routing.choose(
        routing.Role.coder, ("alpha",), (routing.CooldownStarted("alpha", FIRST),),
        config.routing, LAST,
    ) == routing.Chosen("beta")

    started = ledger.Started(FIRST, INCREMENT, MAX_SECONDS_DIGEST)
    assigned = ledger.Assigned(FIRST, 1, 1, "coder", "alpha")
    quota = ledger.Outcome(FIRST, 1, "alpha", "quota", None)
    retry = ledger.Assigned(LAST, 2, 1, "coder", "beta")
    completed = ledger.Outcome(LAST, 2, "beta", "ok", None)
    store = seed(started, assigned, quota)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, LAST, LAST, snapshot=snapshot).run_once() == (
        Ran(retry, completed, None)
    )
    assert_stored(store, started, assigned, quota, retry, completed)
    assert runner.calls == (retry,)


@pytest.mark.parametrize(("seconds", "expected_digest"), [
    (1, ONE_SECOND_DIGEST),
    (252_455_616_000, MAX_SECONDS_DIGEST),
])
def test_e6_m_two_cycles_at_maximum_instant(seconds, expected_digest):
    snapshot = load_config(raw_config(cooldown_seconds=seconds))
    assert snapshot == ConfigSnapshot(2, 2, ROSTER, seconds)
    store = _ObservedStore()
    runner = ScriptedRunner((RunResult("quota", None), OK))
    clock = SteppingClock((LAST, LAST, LAST, LAST, LAST))
    operation = AdvanceIncrement(store, runner, clock, StaticControls(), snapshot)
    started = ledger.Started(LAST, INCREMENT, expected_digest)
    first = ledger.Assigned(LAST, 1, 1, "coder", "alpha")
    quota = ledger.Outcome(LAST, 1, "alpha", "quota", None)
    second = ledger.Assigned(LAST, 2, 1, "coder", "beta")
    completed = ledger.Outcome(LAST, 2, "beta", "ok", None)

    assert start(store, snapshot, INCREMENT, clock) == StartOk(anchor_of(started))
    assert operation.run_once() == Ran(first, quota, None)
    assert_stored(store, started, first, quota)
    assert runner.calls == (first,)
    assert operation.run_once() == Ran(second, completed, None)
    assert_stored(store, started, first, quota, second, completed)
    assert runner.calls == (first, second)
    assert store.current_lease is None


# --- E7 controls and shared FP-001 fixtures -------------------------------


def counted_tuple(values, calls):
    """Counters live outside the input, so checking them never reads it."""

    class CountedTuple(tuple):
        def __iter__(self):
            calls.append("__iter__")
            return super().__iter__()

        def __len__(self):
            calls.append("__len__")
            return super().__len__()

        def __getitem__(self, key):
            calls.append("__getitem__")
            return super().__getitem__(key)

        def __bool__(self):
            calls.append("__bool__")
            return tuple.__len__(self) != 0

    return CountedTuple(values)


UNSTABLE = ("generator", "iterator", "list", "tuple_subclass")


def unstable(kind, values, calls):
    if kind == "generator":
        return (value for value in values)
    if kind == "iterator":
        return iter(values)
    if kind == "list":
        return list(values)
    assert kind == "tuple_subclass"
    return counted_tuple(values, calls)


def assert_unread(kind, value, first, calls):
    assert calls == []
    if kind in ("generator", "iterator"):
        assert next(value) is first


def test_e7_pause_holds_without_assignment():
    store = seed(START)
    runner = ScriptedRunner(())
    assert cycle(store, runner, T, pc=PAUSE).run_once() == Held(PAUSED, None)
    assert_stored(store, START)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


@pytest.mark.parametrize("kind", UNSTABLE)
@pytest.mark.parametrize("boundary", ["pc", "rc"])
@pytest.mark.parametrize("abandoned", [False, True])
def test_e7_unstable_controls_refused_before_any_write(kind, boundary, abandoned):
    events = (START, X) if abandoned else (START,)
    store = seed(*events, expire=abandoned)
    runner = ScriptedRunner(())
    first = (
        policy.PauseRequested() if boundary == "pc"
        else routing.CooldownStarted("alpha", T)
    )
    calls = []
    value = unstable(kind, (first,), calls)
    pc, rc = (value, ()) if boundary == "pc" else ((), value)
    operation = cycle(store, runner, pc=pc, rc=rc)
    before = len(store.appends)
    with pytest.raises(TypeError):
        operation.run_once()
    assert_unread(kind, value, first, calls)
    assert len(store.appends) == before
    assert_stored(store, *events)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


def test_e7_pause_allows_recovery_but_prevents_dispatch():
    store = seed(START, X, expire=True)
    runner = ScriptedRunner(())
    assert cycle(store, runner, T, pc=PAUSE).run_once() == Held(PAUSED, X_CRASH)
    assert_stored(store, START, X, X_CRASH)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


# --- E8 ring boundaries and the deterministic A1.5 gate -------------------


ASSURANCE = Path(__file__).resolve().parents[2]
FILES = {
    "ports.py": ASSURANCE / "application" / "ports.py",
    "config.py": ASSURANCE / "application" / "config.py",
    "cycle.py": ASSURANCE / "application" / "cycle.py",
    "fakes.py": ASSURANCE / "adapters" / "fakes.py",
}
LEDGER = "drafts.assurance.ledger.ledger"
POLICY = "drafts.assurance.policy.policy"
ROUTING = "drafts.assurance.routing.routing"
COORDINATOR = "drafts.assurance.application.coordinator"
PORTS = "drafts.assurance.application.ports"
CONFIG = "drafts.assurance.application.config"
COMMON = {"typing", "dataclasses", "datetime"}
ALLOW = {
    "ports.py": COMMON | {LEDGER, ROUTING},
    "config.py": COMMON | {"hashlib", "json", POLICY, ROUTING, COORDINATOR},
    "cycle.py": COMMON | {"enum", LEDGER, POLICY, ROUTING, COORDINATOR, PORTS, CONFIG},
    "fakes.py": COMMON | {PORTS, LEDGER},
}
DYNAMIC_CALLS = {"getattr", "setattr", "vars", "eval", "exec", "compile"}


def _name(node):
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return node.attr
    return None


def _cooldown(node):
    return isinstance(node, ast.Attribute) and node.attr == "cooldown"


class _Gate(ast.NodeVisitor):
    """Syntactic checks only. Independent review still owns value flow."""

    def __init__(self, filename):
        self.filename = filename
        self.scope = []
        self.findings = []
        self.json_modules = set()
        self.duration_names = {"timedelta"}
        self.call_aliases = {}

    def flag(self, node, rule):
        self.findings.append((node.lineno, rule))

    def inside(self, name):
        return self.filename == "config.py" and self.scope == [name]

    def visit_FunctionDef(self, node):
        # Defaults, annotations and decorators are outside the function body.
        for decorator in node.decorator_list:
            self.visit(decorator)
        self.visit(node.args)
        if node.returns is not None:
            self.visit(node.returns)
        self.scope.append(node.name)
        for statement in node.body:
            self.visit(statement)
        self.scope.pop()

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.scope.append("<class>")
        self.generic_visit(node)
        self.scope.pop()

    def check_module(self, node, module):
        if module not in ALLOW[self.filename]:
            self.flag(node, "import")
        if module.split(".")[0] == "operator":
            self.flag(node, "A1.5-6")

    def visit_Import(self, node):
        for alias in node.names:
            self.check_module(node, alias.name)
            if alias.name == "json":
                self.json_modules.add(alias.asname or "json")
            if alias.name == "timedelta" or alias.asname == "timedelta":
                self.flag(node, "A1.5-2")

    def visit_ImportFrom(self, node):
        module = node.module or ""
        self.check_module(node, module)
        if node.level:
            self.flag(node, "import")
        for alias in node.names:
            if alias.name == "*" or alias.name.startswith("_"):
                self.flag(node, "import")
            if module == "json" and alias.name != "dumps":
                self.flag(node, "json")
            if alias.name in DYNAMIC_CALLS | {"open", "__import__"}:
                self.call_aliases[alias.asname or alias.name] = alias.name
            if alias.name == "timedelta" or alias.asname == "timedelta":
                if not (
                    self.filename == "config.py" and module == "datetime"
                    and not node.level and alias.name == "timedelta"
                ):
                    self.flag(node, "A1.5-2")
                self.duration_names.add(alias.asname or alias.name)

    def visit_Name(self, node):
        if node.id in self.duration_names and not self.inside("build"):
            self.flag(node, "A1.5-2")
        if node.id == "__dict__":
            self.flag(node, "A1.5-5")

    def visit_Attribute(self, node):
        if _cooldown(node) and isinstance(node.ctx, ast.Load) and not self.inside("digest"):
            self.flag(node, "A1.5-1")
        if node.attr == "timedelta" and not self.inside("build"):
            self.flag(node, "A1.5-2")
        if node.attr == "__dict__":
            self.flag(node, "A1.5-5")
        if (
            isinstance(node.value, ast.Name)
            and node.value.id in self.json_modules and node.attr != "dumps"
        ):
            self.flag(node, "json")
        self.generic_visit(node)

    def visit_Call(self, node):
        name = _name(node.func)
        if isinstance(node.func, ast.Name):
            name = self.call_aliases.get(name, name)
        if name in {"open", "__import__"}:
            self.flag(node, "call")
        if name in DYNAMIC_CALLS:
            self.flag(node, "A1.5-5")
        self.generic_visit(node)

    def arithmetic(self, node, left, right):
        if isinstance(node.op, (ast.Add, ast.Sub)):
            if self.inside("build"):
                self.flag(node, "A1.5-3")
            if self.inside("digest") and (_cooldown(left) or _cooldown(right)):
                self.flag(node, "A1.5-4")
        self.generic_visit(node)

    def visit_BinOp(self, node):
        self.arithmetic(node, node.left, node.right)

    def visit_AugAssign(self, node):
        # Augmented assignment also reads its Store-context target.
        if _cooldown(node.target) and not self.inside("digest"):
            self.flag(node, "A1.5-1")
        self.arithmetic(node, node.target, node.value)


def findings(filename, source):
    gate = _Gate(filename)
    gate.visit(ast.parse(source))
    return tuple(sorted(gate.findings))


@pytest.mark.parametrize("filename", tuple(FILES))
def test_e8_production_files_obey_boundaries(filename):
    source = FILES[filename].read_text(encoding="utf-8")
    assert source.strip()
    assert findings(filename, source) == ()


@pytest.mark.parametrize("module", [
    "subprocess", "os", "sys", "socket", "pathlib", "io", "open", "shutil",
    "importlib", "urllib", "urllib.request", "http", "http.client", "requests",
    "git", "gitlab", "anthropic", "openai", "theseus.coordinator", "operator",
])
@pytest.mark.parametrize("filename", tuple(FILES))
def test_e8_forbidden_imports_are_flagged(filename, module):
    assert (1, "import") in findings(filename, f"import {module}\n")
    assert (1, "import") in findings(filename, f"from {module} import value\n")


@pytest.mark.parametrize(("filename", "source", "rule"), [
    ("ports.py", "import drafts.assurance.policy.policy\n", "import"),
    ("config.py", "import drafts.assurance.ledger.ledger\n", "import"),
    ("cycle.py", "import drafts.assurance.adapters.fakes\n", "import"),
    ("fakes.py", "import drafts.assurance.application.cycle\n", "import"),
    ("cycle.py", "from .ports import Lease\n", "import"),
    ("cycle.py", "from theseus import coordinator\n", "import"),
    ("cycle.py", "from drafts.assurance.routing.routing import _active\n", "import"),
    ("cycle.py", "from drafts.assurance.ledger.ledger import *\n", "import"),
    ("cycle.py", "open('file')\n", "call"),
    ("cycle.py", "builtins.open('file')\n", "call"),
    ("ports.py", "__import__('os')\n", "call"),
    ("config.py", "import json\njson.loads(data)\n", "json"),
    ("config.py", "from json import loads\n", "json"),
    ("config.py", "import json as j\nj.load(stream)\n", "json"),
])
def test_e8_boundary_synthetic_denials(filename, source, rule):
    assert rule in {reason for _, reason in findings(filename, source)}


@pytest.mark.parametrize(("filename", "source", "rule"), [
    ("cycle.py", "d = config.routing.cooldown\ndeadline = now + d\n", "A1.5-1"),
    ("ports.py", "x = cfg.cooldown\n", "A1.5-1"),
    ("config.py", "def build(s):\n    return s.cooldown\n", "A1.5-1"),
    ("fakes.py", "x.cooldown += d\n", "A1.5-1"),
    ("cycle.py", "now + timedelta(seconds=1)\n", "A1.5-2"),
    ("fakes.py", "from datetime import timedelta\n", "A1.5-2"),
    ("ports.py", "duration = datetime.timedelta\n", "A1.5-2"),
    ("config.py", "def digest(c):\n    return timedelta(seconds=1)\n", "A1.5-2"),
    ("config.py", "def build(s):\n    return now + d\n", "A1.5-3"),
    ("config.py", "def build(s):\n    return now - d\n", "A1.5-3"),
    ("config.py", "def build(s):\n    now += d\n", "A1.5-3"),
    ("config.py", "def build(s):\n    now -= d\n", "A1.5-3"),
    (
        "config.py", "def digest(config):\n    return now + config.routing.cooldown\n",
        "A1.5-4",
    ),
    ("config.py", "def digest(c):\n    return c.cooldown - now\n", "A1.5-4"),
    ("config.py", "def digest(c):\n    now -= c.cooldown\n", "A1.5-4"),
    ("config.py", "def digest(c):\n    c.cooldown += now\n", "A1.5-4"),
    ("cycle.py", "x = obj.__dict__\n", "A1.5-5"),
    ("ports.py", "obj.__dict__ = {}\n", "A1.5-5"),
    ("fakes.py", "import operator as op\n", "A1.5-6"),
    ("config.py", "from operator import add\n", "A1.5-6"),
])
def test_e8_each_addendum_rule_flags_its_source(filename, source, rule):
    assert rule in {reason for _, reason in findings(filename, source)}


@pytest.mark.parametrize("name", ["getattr", "setattr", "vars", "eval", "exec", "compile"])
def test_e8_dynamic_calls_are_flagged(name):
    assert (1, "A1.5-5") in findings("cycle.py", f"{name}(value)\n")
    assert (1, "A1.5-5") in findings("cycle.py", f"builtins.{name}(value)\n")


@pytest.mark.parametrize(("filename", "source"), [
    ("ports.py", "import drafts.assurance.ledger.ledger as ledger\n"),
    ("cycle.py", "from drafts.assurance.application.ports import Lease\n"),
    ("fakes.py", "from drafts.assurance.application.ports import RunResult\n"),
    ("config.py", "import json\nencoded = json.dumps(data)\n"),
    ("config.py", "from json import dumps\nencoded = dumps(data)\n"),
    (
        "config.py",
        "from datetime import datetime, timedelta\n"
        "def build(s):\n"
        "    return timedelta(seconds=s.cooldown_seconds)\n",
    ),
    (
        "config.py",
        "def digest(config):\n"
        "    return (days * 86400 + seconds) * 1_000_000 + microseconds\n",
    ),
    (
        "config.py",
        "def digest(config):\n"
        "    return ((config.routing.cooldown.days * 86400"
        " + config.routing.cooldown.seconds) * 1_000_000"
        " + config.routing.cooldown.microseconds)\n",
    ),
    ("cycle.py", "n = snapshot.cooldown_seconds\nmaximum = COOLDOWN_SECONDS_MAX\n"),
])
def test_e8_permitted_sources_are_accepted(filename, source):
    assert findings(filename, source) == ()


# --- E9 ownership, fencing and lease lifecycle ----------------------------


def test_e9_busy_successor_neither_reads_nor_writes_nor_releases():
    store = seed(START)
    other_runner = ScriptedRunner(())
    other = cycle(store, other_runner)
    nested = []

    def run_a(event):
        assert event == X
        owner = store.current_lease
        assert type(owner) is Lease
        assert_stored(store, START, X)
        reads = list(store.reads)
        appends = list(store.appends)
        releases = list(store.releases)
        nested.append(other.run_once())
        assert nested == [BusyResult()]
        assert store.acquisitions[-1] == Busy()
        assert store.reads == reads
        assert store.appends == appends
        assert store.releases == releases
        assert store.current_lease == owner
        assert other_runner.calls == ()
        assert_stored(store, START, X)
        return OK

    runner = ScriptedRunner((run_a,))
    assert cycle(store, runner, T, T).run_once() == Ran(X, X_OK, None)
    assert nested == [BusyResult()]
    assert runner.calls == (X,)
    assert other_runner.calls == ()
    assert_stored(store, START, X, X_OK)
    assert_released(store, store.acquisitions[1])


def test_e9_busy_start_does_not_read_or_release():
    store = _ObservedStore()
    owner = store.acquire()
    assert type(owner) is Lease
    assert start(store, SNAPSHOT, INCREMENT, SteppingClock(())) == StartHalted("busy")
    assert store.acquisitions == [owner, Busy()]
    assert store.reads == []
    assert store.appends == []
    assert store.releases == []
    assert store.current_lease == owner
    assert_stored(store)
    assert store.release(owner) == Released()


def test_e9_a_expired_runner_cannot_commit_after_successor_recovery():
    store = seed(START)
    other_runner = ScriptedRunner((OK,))
    other = cycle(store, other_runner, T, T)
    nested = []

    def run_a(event):
        assert event == X
        owner = store.current_lease
        assert type(owner) is Lease
        store.expire(owner)
        nested.append(other.run_once())
        assert nested == [Ran(Y, Y_OK, X_CRASH)]
        assert_stored(store, START, X, X_CRASH, Y, Y_OK)
        return OK

    runner = ScriptedRunner((run_a,))
    assert cycle(store, runner, T, T).run_once() == Halted(HaltReason.store_conflict, None)
    assert nested == [Ran(Y, Y_OK, X_CRASH)]
    assert runner.calls == (X,)
    assert other_runner.calls == (Y,)
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    owner, successor = store.acquisitions[1:]
    assert successor.epoch > owner.epoch
    assert store.appends[-1] == (
        owner, anchor_of(START, X), log_of(START, X, X_OK)[-1], StoreConflict(),
    )
    assert store.releases[-2:] == [successor, owner]
    assert store.release_results[-2:] == [Released(), NotHeld()]
    assert store.current_lease is None


def test_e9_b_expired_lease_conflicts_even_with_matching_anchor():
    store = seed(START)
    owner = store.acquire()
    assert type(owner) is Lease
    expected = anchor_of(START)
    record = log_of(START, X)[-1]
    assert store.read(owner) == log_of(START)
    store.expire(owner)
    assert store.current_lease is None
    assert store.append(owner, expected, record) == StoreConflict()
    assert_stored(store, START)
    assert store.release(owner) == NotHeld()

    successor = store.acquire()
    assert type(successor) is Lease
    assert successor.epoch > owner.epoch
    assert store.append(successor, expected, record) == anchor_of(START, X)
    assert store.read(owner) == log_of(START, X)
    assert store.release(successor) == Released()
    assert_stored(store, START, X)


class _ReadRaceStore(_ObservedStore):
    """Interleave a successor after A obtains its tuple, before A uses it."""

    after_read = None

    def read(self, lease):
        log = super().read(lease)
        callback = self.after_read
        if callback is not None:
            self.after_read = None
            callback(lease, log)
        return log


def test_e9_c_stale_recovery_cannot_close_successors_open_retry():
    store = seed(START, X, store=_ReadRaceStore(), expire=True)
    interrupted = _RunnerDefect("B interrupted with Y open")
    order = []

    def run_b(event):
        assert event == Y
        assert_stored(store, START, X, X_CRASH, Y)
        order.append("B runs Y")
        raise interrupted

    runner_b = ScriptedRunner((run_b,))
    operation_b = cycle(store, runner_b, T)

    def after_read(owner, log):
        assert log == log_of(START, X)
        assert store.current_lease == owner
        order.append("A reads X")
        store.expire(owner)
        with pytest.raises(_RunnerDefect) as caught:
            operation_b.run_once()
        assert caught.value is interrupted
        assert_stored(store, START, X, X_CRASH, Y)
        assert store.current_lease is None
        order.append("B leaves Y open")

    store.after_read = after_read
    runner_a = ScriptedRunner(())
    assert cycle(store, runner_a, T).run_once() == Halted(HaltReason.store_conflict, None)
    assert order == ["A reads X", "B runs Y", "B leaves Y open"]
    assert runner_a.calls == ()
    assert runner_b.calls == (Y,)
    assert_stored(store, START, X, X_CRASH, Y)
    owner, successor = store.acquisitions[1:]
    assert successor.epoch > owner.epoch
    crash_record = log_of(START, X, X_CRASH)[-1]
    assert store.appends[-3:] == [
        (
            successor, anchor_of(START, X), crash_record,
            anchor_of(START, X, X_CRASH),
        ),
        (
            successor, anchor_of(START, X, X_CRASH),
            log_of(START, X, X_CRASH, Y)[-1], anchor_of(START, X, X_CRASH, Y),
        ),
        (owner, anchor_of(START, X), crash_record, StoreConflict()),
    ]
    assert store.releases == [successor, owner]
    assert store.release_results == [Released(), NotHeld()]
    assert store.current_lease is None


def test_e9_d_stale_release_cannot_invalidate_successor():
    store = seed(START)
    owner = store.acquire()
    assert type(owner) is Lease
    store.expire(owner)
    successor = store.acquire()
    assert type(successor) is Lease
    assert successor.epoch > owner.epoch
    assert store.release(owner) == NotHeld()
    assert store.current_lease == successor
    assert store.acquire() == Busy()
    assert store.append(successor, anchor_of(START), log_of(START, X)[-1]) == (
        anchor_of(START, X)
    )
    assert_stored(store, START, X)
    assert store.release(successor) == Released()
    assert store.release(successor) == NotHeld()
    assert store.current_lease is None


def test_e9_e_failed_recovery_commits_nothing_then_fresh_cycle_recovers_once():
    store = seed(START, X, expire=True)
    store.conflict_next()
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T).run_once() == Halted(HaltReason.store_conflict, None)
    assert_stored(store, START, X)
    assert runner.calls == ()
    first = store.acquisitions[-1]
    assert store.appends[-1] == (
        first, anchor_of(START, X), log_of(START, X, X_CRASH)[-1], StoreConflict(),
    )
    assert_released(store, first)

    assert cycle(store, runner, T, T).run_once() == Ran(Y, Y_OK, X_CRASH)
    assert store.acquisitions[-1].epoch > first.epoch
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    assert runner.calls == (Y,)
    assert_released(store, store.acquisitions[-1])


def test_e9_f_start_nonempty_releases_once_without_clock():
    store = seed(START)
    assert start(store, SNAPSHOT, INCREMENT, SteppingClock(())) == StartHalted("not_empty")
    assert_stored(store, START)
    assert_released(store, store.acquisitions[-1])


class _RaisingReadStore(_ObservedStore):
    def __init__(self, defect):
        super().__init__()
        self.defect = defect

    def read(self, lease):
        self.reads.append(lease)
        raise self.defect


@pytest.mark.parametrize("operation", ["start", "run_once"])
def test_e9_f_read_exception_releases_once(operation):
    defect = _ReadDefect("read defect")
    store = _RaisingReadStore(defect)
    runner = ScriptedRunner(())
    with pytest.raises(_ReadDefect) as caught:
        if operation == "start":
            start(store, SNAPSHOT, INCREMENT, SteppingClock(()))
        else:
            cycle(store, runner).run_once()
    assert caught.value is defect
    assert store.reads == [store.acquisitions[0]]
    assert store.releases == [store.acquisitions[0]]
    assert_released(store, store.acquisitions[0])
    assert_stored(store)
    assert runner.calls == ()


def test_e9_g_raising_release_preserves_context_and_strands_fake_lease():
    store = seed(START)
    runner_defect = _RunnerDefect("in flight")
    release_defect = _ReleaseDefect("release failed")
    owners = []

    def fail(event):
        assert event == X
        owners.append(store.current_lease)
        store.fail_release_next(release_defect)
        raise runner_defect

    runner = ScriptedRunner((fail,))
    with pytest.raises(_ReleaseDefect) as caught:
        cycle(store, runner, T).run_once()
    assert caught.value is release_defect
    assert caught.value.__context__ is runner_defect
    assert runner.calls == (X,)
    assert_stored(store, START, X)
    assert len(owners) == 1
    owner = owners[0]
    assert type(owner) is Lease
    assert store.releases.count(owner) == 1
    assert store.current_lease == owner
    assert store.acquire() == Busy()
    assert store.acquire() == Busy()
    assert store.current_lease == owner

    store.expire(owner)
    successor = store.acquire()
    assert type(successor) is Lease
    assert successor.epoch > owner.epoch
    assert store.release(successor) == Released()
    assert_stored(store, START, X)


@pytest.mark.parametrize("bad", ["length", "head", "seq", "prev"])
def test_e9_atomic_commit_checks_anchor_and_extension_independently(bad):
    store = seed(START)
    lease = store.acquire()
    assert type(lease) is Lease
    expected = anchor_of(START)
    record = log_of(START, X)[-1]
    if bad == "length":
        expected = replace(expected, length=0)
    elif bad == "head":
        expected = replace(expected, head=ledger.GENESIS)
    elif bad == "seq":
        record = replace(record, seq=2)
    else:
        record = replace(record, prev=ledger.GENESIS)
    assert store.append(lease, expected, record) == StoreConflict()
    assert_stored(store, START)
    assert store.read(lease) == log_of(START)
    assert store.append(lease, anchor_of(START), log_of(START, X)[-1]) == (
        anchor_of(START, X)
    )
    first = store.read(lease)
    second = store.read(lease)
    assert type(first) is type(second) is tuple
    assert first == second == log_of(START, X)
    assert first is not second
    assert store.release(lease) == Released()


# --- E10 clock ------------------------------------------------------------


class _DateTimeSubclass(datetime):
    pass


class _CustomUTC(tzinfo):
    def utcoffset(self, value):
        return timedelta(0)

    def dst(self, value):
        return timedelta(0)


INVALID_TIMES = [
    T.replace(tzinfo=None),
    _DateTimeSubclass(2026, 12, 28, 12, tzinfo=timezone.utc),
    T.replace(tzinfo=timezone(timedelta(0), "Z")),
    T.replace(tzinfo=_CustomUTC()),
    datetime(1999, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
]


def test_e10_equal_readings_are_allowed():
    store = seed(START)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T, T).run_once() == Ran(X, X_OK, None)
    assert_stored(store, START, X, X_OK)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[-1])


def test_e10_a_regression_at_entry_prevents_dispatch():
    store = seed(START)
    runner = ScriptedRunner(())
    assert cycle(store, runner, EARLIER).run_once() == Halted(
        HaltReason.clock_regression, None,
    )
    assert_stored(store, START)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


def test_e10_b_regression_before_outcome_leaves_assignment_for_recovery():
    store = seed(START)
    runner = ScriptedRunner((OK, OK))
    assert cycle(store, runner, T, EARLIER).run_once() == Halted(
        HaltReason.clock_regression, None,
    )
    assert_stored(store, START, X)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[-1])

    assert cycle(store, runner, T, T).run_once() == Ran(Y, Y_OK, X_CRASH)
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    assert runner.calls == (X, Y)
    assert_released(store, store.acquisitions[-1])


def test_e10_b_outcome_clock_is_compared_to_new_assignment():
    store = seed(START)
    runner = ScriptedRunner((OK,))
    later = T + timedelta(microseconds=1)
    assigned = ledger.Assigned(later, 1, 1, "coder", "alpha")
    assert cycle(store, runner, later, T).run_once() == Halted(
        HaltReason.clock_regression, None,
    )
    assert_stored(store, START, assigned)
    assert runner.calls == (assigned,)
    assert_released(store, store.acquisitions[-1])


@pytest.mark.parametrize("invalid", INVALID_TIMES)
def test_e10_c_invalid_start_clock_stores_nothing(invalid):
    store = _ObservedStore()
    assert start(store, SNAPSHOT, INCREMENT, SteppingClock((invalid,))) == (
        StartHalted("invalid_clock")
    )
    assert_stored(store)
    assert store.appends == []
    assert_released(store, store.acquisitions[0])


@pytest.mark.parametrize("invalid", INVALID_TIMES)
def test_e10_c_invalid_entry_clock_prevents_dispatch(invalid):
    store = seed(START)
    runner = ScriptedRunner(())
    assert cycle(store, runner, invalid).run_once() == Halted(HaltReason.invalid_clock, None)
    assert_stored(store, START)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


@pytest.mark.parametrize("invalid", INVALID_TIMES)
def test_e10_invalid_outcome_clock_prevents_completion(invalid):
    store = seed(START)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T, invalid).run_once() == Halted(
        HaltReason.invalid_clock, None,
    )
    assert_stored(store, START, X)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[-1])


# --- E11 FP-001 at both store-read boundaries -----------------------------


def test_e11_exact_tuple_reads_proceed():
    store = _ObservedStore()
    store.read_next(())
    assert start(store, SNAPSHOT, INCREMENT, SteppingClock((T,))) == StartOk(anchor_of(START))
    assert_stored(store, START)
    assert_released(store, store.acquisitions[0])

    records = log_of(START)
    store.read_next(records)
    runner = ScriptedRunner((OK,))
    assert cycle(store, runner, T, T).run_once() == Ran(X, X_OK, None)
    assert_stored(store, START, X, X_OK)
    assert runner.calls == (X,)
    assert_released(store, store.acquisitions[-1])


@pytest.mark.parametrize("operation", ["start", "run_once"])
@pytest.mark.parametrize("kind", UNSTABLE)
def test_e11_unstable_store_read_is_rejected_unread(operation, kind):
    store = seed(START)
    runner = ScriptedRunner(())
    records = log_of(START)
    calls = []
    value = unstable(kind, records, calls)
    store.read_next(value)
    before = len(store.appends)
    with pytest.raises(TypeError):
        if operation == "start":
            start(store, SNAPSHOT, INCREMENT, SteppingClock(()))
        else:
            cycle(store, runner).run_once()
    assert_unread(kind, value, records[0], calls)
    assert len(store.appends) == before
    assert_stored(store, START)
    assert runner.calls == ()
    lease = store.acquisitions[-1]
    assert store.reads == [lease]
    assert_released(store, lease)


class _RecordSubclass(ledger.Record):
    pass


@pytest.mark.parametrize("operation", ["start", "run_once"])
def test_e11_record_subclass_inside_exact_tuple(operation):
    store = seed(START)
    runner = ScriptedRunner(())
    record = log_of(START)[0]
    substitute = (_RecordSubclass(record.seq, record.prev, record.payload, record.digest),)
    store.read_next(substitute)
    before = len(store.appends)
    if operation == "start":
        assert start(store, SNAPSHOT, INCREMENT, SteppingClock(())) == StartHalted("not_empty")
    else:
        assert cycle(store, runner).run_once() == Halted(HaltReason.integrity, None)
    assert len(store.appends) == before
    assert_stored(store, START)
    assert runner.calls == ()
    assert_released(store, store.acquisitions[-1])


# --- E12 FP-001 at load_config -------------------------------------------


def counted_dict(data, calls):
    class CountedDict(dict):
        def __getitem__(self, key):
            calls.append("__getitem__")
            return super().__getitem__(key)

        def __iter__(self):
            calls.append("__iter__")
            return super().__iter__()

        def __len__(self):
            calls.append("__len__")
            return super().__len__()

        def __contains__(self, key):
            calls.append("__contains__")
            return super().__contains__(key)

        def __bool__(self):
            calls.append("__bool__")
            return dict.__len__(self) != 0

        def keys(self):
            calls.append("keys")
            return super().keys()

        def items(self):
            calls.append("items")
            return super().items()

        def values(self):
            calls.append("values")
            return super().values()

        def get(self, key, default=None):
            calls.append("get")
            return super().get(key, default)

    return CountedDict(data)


def counted_mapping(data, calls):
    class CountedMapping(Mapping):
        def __getitem__(self, key):
            calls.append("__getitem__")
            return data[key]

        def __iter__(self):
            calls.append("__iter__")
            return iter(data)

        def __len__(self):
            calls.append("__len__")
            return len(data)

        def __contains__(self, key):
            calls.append("__contains__")
            return key in data

        def __bool__(self):
            calls.append("__bool__")
            return bool(data)

        def keys(self):
            calls.append("keys")
            return data.keys()

        def items(self):
            calls.append("items")
            return data.items()

        def values(self):
            calls.append("values")
            return data.values()

        def get(self, key, default=None):
            calls.append("get")
            return data.get(key, default)

    return CountedMapping()


def counted_pair(pair, calls):
    class CountedPair(tuple):
        def __iter__(self):
            calls.append("__iter__")
            return super().__iter__()

        def __len__(self):
            calls.append("__len__")
            return super().__len__()

        def __getitem__(self, key):
            calls.append("__getitem__")
            return super().__getitem__(key)

    return CountedPair(pair)


def counted_list(values, calls):
    class CountedList(list):
        def __iter__(self):
            calls.append("__iter__")
            return super().__iter__()

        def __len__(self):
            calls.append("__len__")
            return super().__len__()

        def __getitem__(self, key):
            calls.append("__getitem__")
            return super().__getitem__(key)

        def __contains__(self, item):
            calls.append("__contains__")
            return super().__contains__(item)

        def __bool__(self):
            calls.append("__bool__")
            return list.__len__(self) != 0

        def __reversed__(self):
            calls.append("__reversed__")
            return super().__reversed__()

        def __getattribute__(self, name):
            calls.append("__getattribute__")
            return super().__getattribute__(name)

    return CountedList(values)


def counted_outer_tuple(values, calls):
    class CountedOuterTuple(tuple):
        def __iter__(self):
            calls.append("__iter__")
            return super().__iter__()

        def __len__(self):
            calls.append("__len__")
            return super().__len__()

        def __getitem__(self, key):
            calls.append("__getitem__")
            return super().__getitem__(key)

        def __contains__(self, item):
            calls.append("__contains__")
            return super().__contains__(item)

        def __bool__(self):
            calls.append("__bool__")
            return tuple.__len__(self) != 0

        def __reversed__(self):
            calls.append("__reversed__")
            return reversed(tuple.__getitem__(self, slice(None)))

        def __getattribute__(self, name):
            calls.append("__getattribute__")
            return super().__getattribute__(name)

    return CountedOuterTuple(values)


def test_e12_exact_dict_is_accepted():
    assert load_config({
        "attempt_bound": 2,
        "failover_bound": 2,
        "roster": ["alpha", "beta", "gamma"],
        "cooldown_seconds": 3600,
    }) == ConfigSnapshot(2, 2, ("alpha", "beta", "gamma"), 3600)


@pytest.mark.parametrize("factory", [counted_dict, counted_mapping])
def test_e12_a_b_mapping_inputs_rejected_without_instrumented_calls(factory):
    calls = []
    raw = factory(raw_config(), calls)
    calls.clear()
    result = load_config(raw)
    assert calls == []
    assert result == ConfigError("raw")


@pytest.mark.parametrize("kind", ["generator", "iterator"])
def test_e12_c_d_pair_streams_are_unconsumed(kind):
    pairs = tuple(raw_config().items())
    raw = (pair for pair in pairs) if kind == "generator" else iter(pairs)
    assert load_config(raw) == ConfigError("raw")
    assert next(raw) is pairs[0]


@pytest.mark.parametrize("outer", ["list", "tuple", "list_subclass", "tuple_subclass"])
def test_e12_e_f_pair_containers_have_zero_instrumented_calls(outer):
    # Exact outer built-ins cannot report every traversal. Direct base-class
    # calls can also bypass overrides. Source review must check the entire
    # rejection path, starting at the first operation involving raw.
    pair_calls = [[], [], [], []]
    pairs = [
        counted_pair(pair, calls)
        for pair, calls in zip(raw_config().items(), pair_calls)
    ]
    outer_calls = []
    if outer == "list":
        raw = list(pairs)
    elif outer == "tuple":
        raw = tuple(pairs)
    elif outer == "list_subclass":
        raw = counted_list(pairs, outer_calls)
    else:
        raw = counted_outer_tuple(pairs, outer_calls)

    outer_calls.clear()
    for calls in pair_calls:
        calls.clear()
    result = load_config(raw)
    assert outer_calls == []
    assert pair_calls == [[], [], [], []]
    assert result == ConfigError("raw")


@pytest.mark.parametrize("kind", ["generator", "iterator", "tuple", "list_subclass"])
def test_e12_g_roster_requires_exact_list_before_traversal(kind):
    calls = []
    if kind == "generator":
        roster = (provider for provider in ROSTER)
    elif kind == "iterator":
        roster = iter(ROSTER)
    elif kind == "tuple":
        roster = ROSTER
    else:
        roster = counted_list(ROSTER, calls)
    raw = raw_config(roster=roster)
    calls.clear()
    result = load_config(raw)
    assert calls == []
    assert result == ConfigError("roster")
    if kind in ("generator", "iterator"):
        assert next(roster) == "alpha"


class _StringSubclass(str):
    pass


class _IntegerSubclass(int):
    pass


def test_e12_h_roster_items_require_exact_strings():
    raw = raw_config(roster=[_StringSubclass("alpha"), "beta", "gamma"])
    assert load_config(raw) == ConfigError("roster")


@pytest.mark.parametrize("field", ["attempt_bound", "failover_bound", "cooldown_seconds"])
@pytest.mark.parametrize("value", [True, _IntegerSubclass(2)])
def test_e12_i_numeric_fields_require_exact_integers(field, value):
    raw = raw_config()
    raw[field] = value
    assert load_config(raw) == ConfigError(field)


def test_e12_j_roster_mutation_cannot_change_snapshot():
    raw = raw_config()
    roster = raw["roster"]
    snapshot = load_config(raw)
    assert snapshot == ConfigSnapshot(2, 2, ("alpha", "beta", "gamma"), 3600)
    roster.reverse()
    roster.clear()
    assert snapshot == ConfigSnapshot(2, 2, ("alpha", "beta", "gamma"), 3600)
    assert digest(build(snapshot)) == DIGEST
