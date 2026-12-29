"""Acceptance tests E13-E14 for 009e security remediation R1.

Written before the production change. Static review only: no agent runs them.

Expected records come from literal events through ledger.append. The store
double varies commitment and acknowledgement independently for one write.
Only the fake's public observations establish what it actually stored.
"""

import hashlib
from datetime import datetime, timezone

import pytest

import drafts.assurance.ledger.ledger as ledger
import drafts.assurance.policy.policy as policy
from drafts.assurance.adapters.fakes import (
    InMemoryLedgerStore,
    ScriptedRunner,
    StaticControls,
    SteppingClock,
)
from drafts.assurance.application.config import ConfigSnapshot
from drafts.assurance.application.cycle import (
    AdvanceIncrement,
    BusyResult,
    Halted,
    HaltReason,
    Held,
    Ran,
    StartHalted,
    StartOk,
    start,
)
from drafts.assurance.application.ports import (
    Busy,
    Lease,
    NotHeld,
    Released,
    RunResult,
    StoreConflict,
)

T = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
INCREMENT = "009e-acceptance"
ROSTER = ("alpha", "beta", "gamma")
DIGEST = "54df53ed7584296bf86f085927db8a2e99d93944a0df97fdb780e9e84d12f518"
ONE_ATTEMPT_BYTES = (
    b'{"attempt_bound":1,"cooldown_microseconds":3600000000,'
    b'"failover_bound":2,"roster":["alpha","beta","gamma"]}'
)
ONE_ATTEMPT_DIGEST = hashlib.sha256(ONE_ATTEMPT_BYTES).hexdigest()

SNAPSHOT = ConfigSnapshot(2, 2, ROSTER, 3600)
ONE_ATTEMPT = ConfigSnapshot(1, 2, ROSTER, 3600)
START = ledger.Started(T, INCREMENT, DIGEST)
START_ONE = ledger.Started(T, INCREMENT, ONE_ATTEMPT_DIGEST)
X = ledger.Assigned(T, 1, 1, "coder", "alpha")
X_OK = ledger.Outcome(T, 1, "alpha", "ok", None)
X_CRASH = ledger.Outcome(T, 1, "alpha", "crash", None)
Y = ledger.Assigned(T, 2, 1, "coder", "alpha")
Y_OK = ledger.Outcome(T, 2, "alpha", "ok", None)
OK = RunResult("ok", None)
EMPTY_ANCHOR = ledger.AnchorOk(0, ledger.GENESIS)


def log_of(*events):
    """Build the expected chain independently of the store and cycle."""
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
    """Record attempts, including calls that do not change the store."""

    def __init__(self):
        super().__init__()
        self.acquire_script = ()
        self.append_script = None
        self.reset_observations()

    def reset_observations(self):
        self.acquisitions = []
        self.reads = []
        self.appends = []
        self.releases = []
        self.release_results = []
        self.scripted_calls = 0

    def acquire(self):
        if self.acquire_script:
            result, = self.acquire_script
            self.acquire_script = ()
        else:
            result = super().acquire()
        self.acquisitions.append(result)
        return result

    def read(self, lease):
        self.reads.append(lease)
        return super().read(lease)

    def append(self, lease, expected, record):
        self.appends.append((lease, expected, record))
        if self.append_script is None:
            return super().append(lease, expected, record)
        number, commit, reply = self.append_script
        if len(self.appends) != number:
            return super().append(lease, expected, record)

        self.append_script = None
        self.scripted_calls += 1
        actual = None
        if commit:
            actual = super().append(lease, expected, record)
            assert type(actual) is ledger.AnchorOk
        return reply(expected, actual)

    def release(self, lease):
        self.releases.append(lease)
        result = super().release(lease)
        self.release_results.append(result)
        return result


def seed(*events, expire=False):
    """Keep setup calls separate from observations of the operation."""
    store = _ObservedStore()
    if events:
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
    store.reset_observations()
    return store


def assert_released(store):
    """One operation acquired and released the very same valid token."""
    lease, = store.acquisitions
    assert type(lease) is Lease
    assert type(lease.epoch) is int
    released, = store.releases
    assert released is lease
    assert store.release_results == [Released()]
    assert store.current_lease is None
    return lease


def assert_writes(store, initial, *events):
    """Check every attempted write, including the last refused proposal."""
    lease = assert_released(store)
    read, = store.reads
    assert read is lease
    log = log_of(*initial, *events)
    assert len(store.appends) == len(events)
    for index, (owner, expected, record) in enumerate(store.appends):
        assert owner is lease
        assert expected == anchor_of(*initial, *events[:index])
        assert record == log[len(initial) + index]


def cycle(store, runner, snapshot=SNAPSHOT):
    return AdvanceIncrement(
        store, runner, SteppingClock((T, T)), StaticControls(), snapshot,
    )


# --- E13 acquisition ------------------------------------------------------


class _ObservedInputs:
    """Make each clock and control read independently observable."""

    def __init__(self):
        self.calls = []

    def now(self):
        self.calls.append("now")
        return T

    def policy_controls(self):
        self.calls.append("policy_controls")
        return ()

    def routing_controls(self):
        self.calls.append("routing_controls")
        return ()


class _BusySubclass(Busy):
    pass


class _LeaseSubclass(Lease):
    pass


class _EpochOnly:
    epoch = 1


class _IntSubclass(int):
    pass


def counted_lease(calls):
    class CountedLease(Lease):
        def __getattribute__(self, name):
            calls.append(name)
            return super().__getattribute__(name)

    return CountedLease(1)


def acquire_operation(operation, store, runner, inputs):
    if operation == "start":
        return start(store, SNAPSHOT, INCREMENT, inputs)
    assert operation == "run_once"
    return AdvanceIncrement(
        store, runner, inputs, inputs, SNAPSHOT,
    ).run_once()


def assert_acquire_only(store, runner, inputs, initial):
    assert len(store.acquisitions) == 1
    assert store.reads == []
    assert store.appends == []
    assert store.releases == []
    assert store.release_results == []
    assert runner.calls == ()
    assert inputs.calls == []
    assert_stored(store, *initial)


def test_e13_exact_leases_proceed_and_are_released_once_each():
    store = _ObservedStore()
    runner = ScriptedRunner((OK,))
    clock = SteppingClock((T, T, T))
    operation = AdvanceIncrement(store, runner, clock, StaticControls(), SNAPSHOT)

    assert start(store, SNAPSHOT, INCREMENT, clock) == StartOk(anchor_of(START))
    assert_stored(store, START)
    assert_writes(store, (), START)
    first, = store.acquisitions
    assert runner.calls == ()

    store.reset_observations()
    assert operation.run_once() == Ran(X, X_OK, None)
    assert_stored(store, START, X, X_OK)
    assert_writes(store, (START,), X, X_OK)
    second, = store.acquisitions
    assert second is not first
    assert runner.calls == (X,)


@pytest.mark.parametrize("operation", ["start", "run_once"])
def test_e13_exact_busy_stops_before_any_other_port_call(operation):
    initial = () if operation == "start" else (START,)
    store = seed(*initial)
    holder = store.acquire()
    assert type(holder) is Lease
    store.reset_observations()
    runner = ScriptedRunner((OK,))
    inputs = _ObservedInputs()

    result = acquire_operation(operation, store, runner, inputs)
    if operation == "start":
        assert result == StartHalted("busy")
    else:
        assert result == BusyResult()
    assert_acquire_only(store, runner, inputs, initial)
    assert type(store.acquisitions[0]) is Busy
    assert store.current_lease is holder


def assert_bad_acquisition(operation, value):
    initial = () if operation == "start" else (START,)
    store = seed(*initial)
    store.acquire_script = (value,)
    runner = ScriptedRunner((OK,))
    inputs = _ObservedInputs()

    with pytest.raises(TypeError) as error:
        acquire_operation(operation, store, runner, inputs)
    assert error.type is TypeError
    assert_acquire_only(store, runner, inputs, initial)
    assert store.acquisitions[0] is value


@pytest.mark.parametrize("operation", ["start", "run_once"])
@pytest.mark.parametrize(
    "value",
    [
        pytest.param(None, id="none"),
        pytest.param(_BusySubclass(), id="busy-subclass"),
        pytest.param(_LeaseSubclass(1), id="lease-subclass"),
        pytest.param(_EpochOnly(), id="epoch-only"),
        pytest.param(Lease(True), id="bool-epoch"),
        pytest.param(Lease("1"), id="str-epoch"),
        pytest.param(Lease(1.0), id="float-epoch"),
        pytest.param(Lease(_IntSubclass(1)), id="int-subclass-epoch"),
        pytest.param(StoreConflict(), id="store-conflict"),
        pytest.param(Released(), id="released"),
    ],
)
def test_e13_malformed_acquisition_is_never_used_or_released(operation, value):
    assert_bad_acquisition(operation, value)


@pytest.mark.parametrize("operation", ["start", "run_once"])
def test_e13_lease_subclass_is_rejected_before_attribute_access(operation):
    calls = []
    value = counted_lease(calls)
    assert_bad_acquisition(operation, value)
    assert calls == []


# --- E14 commit acknowledgement ------------------------------------------


class _ConflictSubclass(StoreConflict):
    pass


class _AnchorSubclass(ledger.AnchorOk):
    pass


def spoof_length(calls):
    class SpoofLength(int):
        def __eq__(self, other):
            calls.append("length.__eq__")
            return True

    return SpoofLength(99)


def spoof_head(calls):
    class SpoofHead(str):
        def __eq__(self, other):
            calls.append("head.__eq__")
            return True

    return SpoofHead("not the proposed digest")


POINTS = ("started", "recovery", "assigned", "outcome")


def store_for(point):
    if point == "started":
        return seed()
    if point == "recovery":
        return seed(START, X, expire=True)
    assert point in ("assigned", "outcome")
    return seed(START)


def script_append(store, point, commit, reply):
    # Outcome follows the ordinary, acknowledged write-ahead append.
    number = 2 if point == "outcome" else 1
    store.append_script = (number, commit, reply)


def invoke(point, store, runner):
    if point == "started":
        return start(store, SNAPSHOT, INCREMENT, SteppingClock((T,)))
    return cycle(store, runner).run_once()


def expected_ack(point):
    if point == "started":
        return anchor_of(START)
    if point == "recovery":
        return anchor_of(START, X, X_CRASH)
    if point == "assigned":
        return anchor_of(START, X)
    assert point == "outcome"
    return anchor_of(START, X, X_OK)


def own_ack(expected, actual):
    assert type(actual) is ledger.AnchorOk
    return actual


def distinct_ack(expected, actual):
    assert type(actual) is ledger.AnchorOk
    copy = ledger.AnchorOk(actual.length, actual.head)
    assert copy == actual
    assert copy is not actual
    return copy


def conflict(expected, actual):
    assert actual is None
    return StoreConflict()


@pytest.mark.parametrize("point", POINTS)
@pytest.mark.parametrize("reply", [own_ack, distinct_ack])
def test_e14_exact_acknowledgements_proceed_by_value(point, reply):
    store = store_for(point)
    script_append(store, point, True, reply)
    runner = ScriptedRunner((OK,))

    result = invoke(point, store, runner)
    assert store.scripted_calls == 1
    if point == "started":
        assert result == StartOk(anchor_of(START))
        assert_stored(store, START)
        assert_writes(store, (), START)
        assert runner.calls == ()
    elif point == "recovery":
        assert result == Ran(Y, Y_OK, X_CRASH)
        assert_stored(store, START, X, X_CRASH, Y, Y_OK)
        assert_writes(store, (START, X), X_CRASH, Y, Y_OK)
        assert runner.calls == (Y,)
    else:
        assert result == Ran(X, X_OK, None)
        assert_stored(store, START, X, X_OK)
        assert_writes(store, (START,), X, X_OK)
        assert runner.calls == (X,)


@pytest.mark.parametrize("reply", [own_ack, distinct_ack])
def test_e14_acknowledged_recovery_can_exhaust_the_attempt_bound(reply):
    store = seed(START_ONE, X, expire=True)
    script_append(store, "recovery", True, reply)
    runner = ScriptedRunner(())
    blocked = policy.Blocked(policy.BlockReason.attempt_exhausted)

    assert cycle(store, runner, ONE_ATTEMPT).run_once() == Held(blocked, X_CRASH)
    assert store.scripted_calls == 1
    assert_stored(store, START_ONE, X, X_CRASH)
    assert_writes(store, (START_ONE, X), X_CRASH)
    assert runner.calls == ()


def assert_stopped_at(point, store, runner, commit):
    """No later append or dispatch, regardless of the scripted write's fate."""
    assert store.scripted_calls == 1
    if point == "started":
        assert_writes(store, (), START)
        assert runner.calls == ()
        if commit:
            assert_stored(store, START)
        else:
            assert_stored(store)
    elif point == "recovery":
        assert_writes(store, (START, X), X_CRASH)
        assert runner.calls == ()
        if commit:
            assert_stored(store, START, X, X_CRASH)
        else:
            assert_stored(store, START, X)
    elif point == "assigned":
        assert_writes(store, (START,), X)
        assert runner.calls == ()
        if commit:
            assert_stored(store, START, X)
        else:
            assert_stored(store, START)
    else:
        assert point == "outcome"
        assert_writes(store, (START,), X, X_OK)
        assert runner.calls == (X,)
        if commit:
            assert_stored(store, START, X, X_OK)
        else:
            assert_stored(store, START, X)


@pytest.mark.parametrize("point", POINTS)
def test_e14_exact_conflict_halts_at_the_chosen_write(point):
    store = store_for(point)
    script_append(store, point, False, conflict)
    runner = ScriptedRunner((OK,))

    result = invoke(point, store, runner)
    if point == "started":
        assert result == StartHalted("store_conflict")
    else:
        assert result == Halted(HaltReason.store_conflict, None)
    assert_stopped_at(point, store, runner, False)


WRONG_TYPES = (
    "none",
    "false",
    "not-held",
    "released",
    "conflict-subclass",
    "anchor-subclass",
    "bool-length",
    "spoof-length",
    "spoof-head",
)
WRONG_VALUES = ("echo", "off-by-one", "different-head")


def malformed_reply(kind, ack, calls):
    """Construct the defect without consulting any application result."""
    if kind == "echo":
        return echo_expected
    values = {
        "none": None,
        "false": False,
        "not-held": NotHeld(),
        "released": Released(),
        "conflict-subclass": _ConflictSubclass(),
        "anchor-subclass": _AnchorSubclass(ack.length, ack.head),
        "bool-length": ledger.AnchorOk(True, ack.head),
        "spoof-length": ledger.AnchorOk(spoof_length(calls), ack.head),
        "spoof-head": ledger.AnchorOk(ack.length, spoof_head(calls)),
        "off-by-one": ledger.AnchorOk(ack.length + 1, ack.head),
        "different-head": ledger.AnchorOk(ack.length, ledger.GENESIS),
    }
    value = values[kind]

    def replace_reply(expected, actual):
        return value

    return replace_reply


def echo_expected(expected, actual):
    return expected


def assert_bad_ack(point, kind, commit, exception):
    store = store_for(point)
    runner = ScriptedRunner((OK,))
    calls = []
    ack = expected_ack(point)
    if kind == "bool-length" and point == "started":
        assert ack.length == 1
    if kind == "different-head":
        assert ack.head != ledger.GENESIS
    reply = malformed_reply(kind, ack, calls)
    script_append(store, point, commit, reply)

    # Propagation excludes every normal result, including StartOk and Ran.
    with pytest.raises(exception) as error:
        invoke(point, store, runner)
    assert error.type is exception
    assert calls == []
    assert_stopped_at(point, store, runner, commit)
    return store, runner


@pytest.mark.parametrize("point", POINTS)
@pytest.mark.parametrize("commit", [False, True], ids=["not-stored", "stored"])
@pytest.mark.parametrize("kind", WRONG_TYPES)
def test_e14_wrong_ack_type_stops_the_cycle(point, commit, kind):
    assert_bad_ack(point, kind, commit, TypeError)


@pytest.mark.parametrize("point", POINTS)
@pytest.mark.parametrize("commit", [False, True], ids=["not-stored", "stored"])
@pytest.mark.parametrize("kind", WRONG_VALUES)
def test_e14_wrong_ack_value_stops_the_cycle(point, commit, kind):
    assert_bad_ack(point, kind, commit, ValueError)


@pytest.mark.parametrize(
    "kind, exception",
    [(kind, TypeError) for kind in WRONG_TYPES]
    + [(kind, ValueError) for kind in WRONG_VALUES],
)
def test_e14_stored_assignment_with_bad_ack_is_recovered_once(kind, exception):
    store, runner = assert_bad_ack("assigned", kind, True, exception)
    first, = store.acquisitions
    assert_stored(store, START, X)
    assert runner.calls == ()

    store.reset_observations()
    assert cycle(store, runner).run_once() == Ran(Y, Y_OK, X_CRASH)
    second, = store.acquisitions
    assert second is not first
    assert store.scripted_calls == 0
    assert_writes(store, (START, X), X_CRASH, Y, Y_OK)
    assert_stored(store, START, X, X_CRASH, Y, Y_OK)
    assert runner.calls == (Y,)
