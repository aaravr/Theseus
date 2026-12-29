"""Runtime ports and their immutable boundary values (009e).

The application owns the sequence of calls. Adapters own persistence,
lease expiry, execution failure translation and the sources of inputs.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from drafts.assurance.ledger.ledger import AnchorOk, Assigned, Record


@dataclass(frozen=True)
class Lease:
    """An exclusive grant with a strictly increasing store-local epoch."""

    epoch: int


@dataclass(frozen=True)
class Busy:
    pass


@dataclass(frozen=True)
class StoreConflict:
    """The proposed record was not committed."""

    pass


@dataclass(frozen=True)
class Released:
    pass


@dataclass(frozen=True)
class NotHeld:
    pass


@dataclass(frozen=True)
class RunResult:
    """An execution report, subject to ledger validation on completion."""

    exit_class: str
    verdict: str | None


class LedgerStore(Protocol):
    """Append-only storage with exclusive leases and fenced commits.

    A production store expires each grant within a finite duration on
    its own clock. The application cannot extend that duration. A raising
    release establishes nothing about the validity of the grant.
    """

    def acquire(self) -> Lease | Busy:
        """Grant a fresh epoch or report an existing valid holder."""
        ...

    def read(self, lease: Lease) -> tuple[Record, ...]:
        """Return a faithful tuple snapshot even for a stale holder."""
        ...

    def append(
        self, lease: Lease, expected: AnchorOk, record: Record,
    ) -> AnchorOk | StoreConflict:
        """Atomically check ownership, anchor and extension, then commit.

        Success acknowledges durability. A conflict leaves storage
        unchanged. No read alone establishes authority to commit.
        """
        ...

    def release(self, lease: Lease) -> Released | NotHeld:
        """Invalidate only the current grant. Stale releases are harmless."""
        ...


class AssignmentRunner(Protocol):
    """Translate execution failures into reports at the adapter boundary."""

    def run(self, event: Assigned) -> RunResult:
        """Run a durable assignment. Programming errors propagate."""
        ...


class Clock(Protocol):
    def now(self) -> datetime:
        """Supply an instant for application validation."""
        ...


class ControlSource(Protocol):
    """Supply ordered snapshots for one decision."""

    def policy_controls(self) -> tuple[object, ...]:
        """Return the policy controls as an exact tuple."""
        ...

    def routing_controls(self) -> tuple[object, ...]:
        """Return the routing controls as an exact tuple."""
        ...
