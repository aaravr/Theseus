"""Deterministic execution policy for one increment (009b).

Domain ring: a pure, total decision over ledger facts, Z0's controls and a
bounded configuration. It owns the repair, attempt and failover budgets,
the manual pause, terminal outcomes and ledger capacity. It never chooses
a provider (009c), and it performs no I/O.

Precondition: ``facts`` is a ledger projection (``ledger.fold`` or
``ledger.apply`` output). The policy reads its fields and never calls the
ledger's functions.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from drafts.assurance.ledger.ledger import Facts, StepFact

REPAIR_LIMIT = 2
"""Repairs per increment, from OPERATING.md; not configurable."""

LEDGER_MAX = 2147483647
"""The ledger's inclusive bound on assignment and step numbers."""

_CONFIG_MAX = 100
_FAILOVER_EXITS = frozenset(("quota", "auth"))
_ATTEMPT_EXITS = frozenset(("timeout", "crash"))


class Role(Enum):
    coder = "coder"
    reviewer = "reviewer"


class WaitReason(Enum):
    z0_pause = "z0_pause"
    not_started = "not_started"
    outcome_pending = "outcome_pending"
    failover_exhausted = "failover_exhausted"


class BlockReason(Enum):
    repair_exhausted = "repair_exhausted"
    attempt_exhausted = "attempt_exhausted"
    capacity_exhausted = "capacity_exhausted"


class RejectReason(Enum):
    unknown_control = "unknown_control"
    already_paused = "already_paused"
    not_paused = "not_paused"
    invalid_grant = "invalid_grant"


def _in_range(value: object, upper: int) -> bool:
    """True for an exact ``int`` in 1..upper; ``bool`` and subclasses fail."""
    return type(value) is int and 1 <= value <= upper


@dataclass(frozen=True)
class PolicyConfig:
    """Attempt bound A and failover bound F, each an exact int in 1-100."""

    attempt_bound: int
    failover_bound: int

    def __post_init__(self) -> None:
        for value in (self.attempt_bound, self.failover_bound):
            if not _in_range(value, _CONFIG_MAX):
                raise ValueError("policy bounds must be exact ints in 1-100")


@dataclass(frozen=True)
class PauseRequested:
    pass


@dataclass(frozen=True)
class Resumed:
    pass


@dataclass(frozen=True)
class FailoverGrant:
    count: int


@dataclass(frozen=True)
class Rejected:
    """The first invalid control, by zero-based position."""

    reason: RejectReason
    index: int


@dataclass(frozen=True)
class Evaluation:
    """Budgets derived from the facts and controls.

    Repair and failover counts cover the whole increment.
    ``attempts_in_step`` counts attempt charges in the last step only;
    ``max_step_attempts`` is the largest per-step count over all steps, so
    an exhausted earlier step still blocks a later approval.
    """

    paused: bool
    repair_used: int
    failover_used: int
    failover_limit: int
    attempts_in_step: int
    max_step_attempts: int


@dataclass(frozen=True)
class Wait:
    reason: WaitReason


@dataclass(frozen=True)
class Blocked:
    reason: BlockReason


@dataclass(frozen=True)
class Done:
    pass


@dataclass(frozen=True)
class Launch:
    role: Role
    step: int


Decision = Wait | Blocked | Done | Launch | Rejected


class _Charge(Enum):
    none = "none"
    repair = "repair"
    failover = "failover"
    attempt = "attempt"


@dataclass(frozen=True)
class _Controls:
    paused: bool
    granted: int


# --- Control validation ---------------------------------------------------


def _control_error(
    control: object, paused: bool, failover_bound: int,
) -> RejectReason | None:
    if type(control) is PauseRequested:
        return RejectReason.already_paused if paused else None
    if type(control) is Resumed:
        return None if paused else RejectReason.not_paused
    if type(control) is FailoverGrant:
        valid = _in_range(control.count, failover_bound)
        return None if valid else RejectReason.invalid_grant
    return RejectReason.unknown_control


def _read_controls(
    controls: tuple[object, ...], failover_bound: int,
) -> _Controls | Rejected:
    paused, granted = False, 0
    for index, control in enumerate(controls):
        reason = _control_error(control, paused, failover_bound)
        if reason is not None:
            return Rejected(reason, index)
        if type(control) is FailoverGrant:
            granted += control.count
        else:
            paused = type(control) is PauseRequested
    return _Controls(paused, granted)


# --- Counting -------------------------------------------------------------


def _role(step: StepFact) -> Role:
    """The single conversion from a ledger role string."""
    return Role(step.role)


def _charge(role: Role, exit_class: str) -> _Charge:
    """What one outcome charges; reviewer CHANGES counts through verdicts."""
    if exit_class in _FAILOVER_EXITS:
        return _Charge.failover
    if exit_class in _ATTEMPT_EXITS:
        return _Charge.attempt
    if exit_class == "semantic_failure":
        return _Charge.repair if role is Role.coder else _Charge.attempt
    return _Charge.none


def _charges(facts: Facts) -> tuple[tuple[int, _Charge], ...]:
    """Each outcome's step number and charge, in ledger order."""
    owner = {number: step for step in facts.steps for number in step.assignments}
    return tuple(
        (owner[outcome.assignment].step,
         _charge(_role(owner[outcome.assignment]), outcome.exit_class))
        for outcome in facts.outcomes
    )


def _attempts(facts: Facts, charges: tuple[tuple[int, _Charge], ...]) -> list[int]:
    """Attempt charges per step, in step order, counted in one pass."""
    per_step: dict[int, int] = {step.step: 0 for step in facts.steps}
    for step_number, charge in charges:
        if charge is _Charge.attempt:
            per_step[step_number] += 1
    return [per_step[step.step] for step in facts.steps]


def _evaluation(facts: Facts, controls: _Controls, config: PolicyConfig) -> Evaluation:
    charges = _charges(facts)
    kinds = [charge for _, charge in charges]
    changes = sum(1 for verdict in facts.verdicts if verdict.verdict == "CHANGES")
    per_step = _attempts(facts, charges)
    return Evaluation(
        paused=controls.paused,
        repair_used=changes + kinds.count(_Charge.repair),
        failover_used=kinds.count(_Charge.failover),
        failover_limit=config.failover_bound + controls.granted,
        attempts_in_step=per_step[-1] if per_step else 0,
        max_step_attempts=max(per_step, default=0),
    )


def evaluate(
    facts: Facts, controls: tuple[object, ...], config: PolicyConfig,
) -> Evaluation | Rejected:
    """Validate controls in order, then derive every budget from the facts.

    Raises ``TypeError``, before reading any element or the facts, unless
    ``controls`` is an exact tuple: an exhausted or hostile collection
    could otherwise hide a Z0 pause (FP-001, PO-1). ``decide`` inherits
    this through ``evaluate``. Returns the first invalid control as
    ``Rejected`` (zero-based index), otherwise the ``Evaluation`` whose
    fields are documented on that class.
    """
    if type(controls) is not tuple:
        raise TypeError("controls must be an exact tuple")
    read = _read_controls(controls, config.failover_bound)
    if isinstance(read, Rejected):
        return read
    return _evaluation(facts, read, config)


# --- Decision -------------------------------------------------------------


def _approved(facts: Facts) -> bool:
    """The last step is a reviewer step whose verdict is GO."""
    if not facts.steps:
        return False
    last = facts.steps[-1]
    return _role(last) is Role.reviewer and any(
        verdict.step == last.step and verdict.verdict == "GO"
        for verdict in facts.verdicts
    )


def _terminal(
    facts: Facts, evaluation: Evaluation, config: PolicyConfig,
) -> Blocked | Done | None:
    """Rows 3-5: fail closed over the whole history before Done."""
    if evaluation.repair_used >= REPAIR_LIMIT:
        return Blocked(BlockReason.repair_exhausted)
    if evaluation.max_step_attempts >= config.attempt_bound:
        return Blocked(BlockReason.attempt_exhausted)
    if _approved(facts):
        return Done()
    return None


def _hold(facts: Facts, evaluation: Evaluation) -> Wait | Blocked | None:
    """Rows 6-8: conditions that prevent any launch now."""
    if facts.open_assignment is not None:
        return Wait(WaitReason.outcome_pending)
    if evaluation.failover_used >= evaluation.failover_limit:
        return Wait(WaitReason.failover_exhausted)
    if facts.next_assignment > LEDGER_MAX:
        return Blocked(BlockReason.capacity_exhausted)
    return None


def _last_exit(facts: Facts, step: StepFact) -> str:
    """Exit class of the step's last assignment (no assignment is open)."""
    last = step.assignments[-1]
    return next(o.exit_class for o in reversed(facts.outcomes) if o.assignment == last)


def _launch(facts: Facts) -> Launch:
    """Rows 9-13: the role and step the ledger will accept next."""
    if not facts.steps:
        return Launch(Role.coder, 1)
    last = facts.steps[-1]
    role = _role(last)
    if last.completed:
        following = Role.reviewer if role is Role.coder else Role.coder
        return Launch(following, last.step + 1)
    if role is Role.coder and _last_exit(facts, last) == "semantic_failure":
        return Launch(Role.coder, last.step + 1)
    return Launch(role, last.step)


def decide(
    facts: Facts, controls: tuple[object, ...], config: PolicyConfig,
) -> Decision:
    """The first matching row of the brief's decision table."""
    evaluation = evaluate(facts, controls, config)
    if isinstance(evaluation, Rejected):
        return evaluation
    if evaluation.paused:
        return Wait(WaitReason.z0_pause)
    if not facts.started:
        return Wait(WaitReason.not_started)
    terminal = _terminal(facts, evaluation, config)
    if terminal is not None:
        return terminal
    hold = _hold(facts, evaluation)
    if hold is not None:
        return hold
    return _launch(facts)
