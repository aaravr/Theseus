"""Deterministic in-memory runtime adapters for synchronous tests (009e).

Interleavings occur between port calls. The store has no time source:
only explicit expiry or successful release invalidates a grant.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Callable, cast

from drafts.assurance.application.ports import (
    Busy,
    Lease,
    NotHeld,
    Released,
    RunResult,
    StoreConflict,
)
from drafts.assurance.ledger.ledger import GENESIS, AnchorOk, Assigned, Record


class InMemoryLedgerStore:
    """An append-only store with one current grant and scripted faults.

    Each commit completes synchronously without callbacks. This fake
    models the fence and explicit lease loss, not production deadlines
    or concurrent threads.
    """

    def __init__(self) -> None:
        self._records: list[Record] = []
        self._epoch = 0
        self._current: Lease | None = None
        self._conflict = False
        self._release_error: Exception | None = None
        self._scripted_read: tuple[object, ...] = ()

    @property
    def records(self) -> tuple[Record, ...]:
        """Return the durable sequence without consuming a scripted read."""
        return tuple(self._records)

    @property
    def current_lease(self) -> Lease | None:
        return self._current

    def acquire(self) -> Lease | Busy:
        if self._current is not None:
            return Busy()
        self._epoch += 1
        self._current = Lease(self._epoch)
        return self._current

    def read(self, lease: Lease) -> tuple[Record, ...]:
        """Reads are unfenced. A scripted fault passes through untouched."""
        if self._scripted_read:
            value, = self._scripted_read
            self._scripted_read = ()
            # Fault injection deliberately permits a broken port result.
            return cast(tuple[Record, ...], value)
        return tuple(self._records)

    def _extends(self, expected: AnchorOk, record: Record) -> bool:
        """Compare against the actual tail without interpreting payloads."""
        length = len(self._records)
        head = self._records[-1].digest if self._records else GENESIS
        return (
            expected.length == length
            and expected.head == head
            and record.seq == length
            and record.prev == head
        )

    def append(
        self, lease: Lease, expected: AnchorOk, record: Record,
    ) -> AnchorOk | StoreConflict:
        """Fence and extend in one synchronous operation."""
        if self._conflict:
            self._conflict = False
            return StoreConflict()
        if self._current is None or lease is not self._current:
            return StoreConflict()
        if not self._extends(expected, record):
            return StoreConflict()
        self._records.append(record)
        return AnchorOk(len(self._records), record.digest)

    def release(self, lease: Lease) -> Released | NotHeld:
        """A scripted exception occurs before any change of ownership."""
        if self._release_error is not None:
            error = self._release_error
            self._release_error = None
            raise error
        if self._current is None or lease is not self._current:
            return NotHeld()
        self._current = None
        return Released()

    def expire(self, lease: Lease) -> None:
        """Invalidate only the indicated grant, without calling release."""
        if lease is self._current:
            self._current = None

    def conflict_next(self) -> None:
        """Refuse the next append without changing durable contents."""
        self._conflict = True

    def fail_release_next(self, error: Exception) -> None:
        """Raise the supplied exception on the next release attempt."""
        self._release_error = error

    def read_next(self, value: object) -> None:
        """Supply one arbitrary read result without inspecting the value."""
        self._scripted_read = (value,)


_Action = RunResult | Callable[[Assigned], RunResult]


class ScriptedRunner:
    """Consume one report or callback per call, recording calls first."""

    def __init__(self, script: tuple[_Action, ...]) -> None:
        if type(script) is not tuple:
            raise TypeError("runner script must be an exact tuple")
        self._script = iter(script)
        self._calls: list[Assigned] = []

    @property
    def calls(self) -> tuple[Assigned, ...]:
        return tuple(self._calls)

    def run(self, event: Assigned) -> RunResult:
        """Callbacks may interleave another cycle or raise a defect."""
        self._calls.append(event)
        action = next(self._script)
        if callable(action):
            return action(event)
        return action


class SteppingClock:
    """Supply scripted instants unchanged, including invalid readings."""

    def __init__(self, times: tuple[datetime, ...]) -> None:
        if type(times) is not tuple:
            raise TypeError("clock script must be an exact tuple")
        self._times = iter(times)

    def now(self) -> datetime:
        return next(self._times)


@dataclass(frozen=True)
class StaticControls:
    """Pass through each supplied object for application boundary checks."""

    pc: tuple[object, ...] = ()
    rc: tuple[object, ...] = ()

    def policy_controls(self) -> tuple[object, ...]:
        return self.pc

    def routing_controls(self) -> tuple[object, ...]:
        return self.rc
