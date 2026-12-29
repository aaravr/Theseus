"""Event ledger, canonical encoding and immutable projection for one increment.

The ledger checks structure and internal consistency. It supplies no policy
decisions, persistence, authentication or independent source of anchors.
"""

import hashlib as _hashlib
import json as _json
from dataclasses import dataclass as _dataclass, fields as _fields, replace as _replace
from datetime import datetime as _datetime, timedelta as _timedelta, timezone as _timezone
from enum import Enum as _Enum
from typing import NoReturn as _NoReturn, TypeGuard as _TypeGuard

GENESIS = "0" * 64
_MAX_INTEGER = 2147483647
_MAX_INTEGER_TOKEN = str(_MAX_INTEGER)
_CODER = "coder"
_REVIEWER = "reviewer"
_ROLES = (_CODER, _REVIEWER)
_OK = "ok"
_EXIT_CLASSES = (_OK, "semantic_failure", "quota", "auth", "timeout", "crash")
_VERDICTS = ("GO", "CHANGES")


class _Event:
    @property
    def type(self) -> str:
        """Return the event's class name without validating its fields."""
        return type(self).__name__


@_dataclass(frozen=True)
class Started(_Event):
    at: _datetime
    increment: str
    config_digest: str


@_dataclass(frozen=True)
class Assigned(_Event):
    at: _datetime
    assignment: int
    step: int
    role: str
    provider: str


@_dataclass(frozen=True)
class Outcome(_Event):
    at: _datetime
    assignment: int
    provider: str
    exit_class: str
    verdict: str | None


_EventValue = Started | Assigned | Outcome
_EVENTS: tuple[type[_EventValue], ...] = (Started, Assigned, Outcome)


@_dataclass(frozen=True)
class OpenAssignment:
    assignment: int
    step: int
    role: str
    provider: str


@_dataclass(frozen=True)
class StepFact:
    step: int
    role: str
    assignments: tuple[int, ...]
    completed: bool


@_dataclass(frozen=True)
class OutcomeFact:
    assignment: int
    provider: str
    exit_class: str
    verdict: str | None


@_dataclass(frozen=True)
class VerdictFact:
    step: int
    assignment: int
    reviewer: str
    verdict: str


@_dataclass(frozen=True)
class Facts:
    """Immutable projection of accepted events, initially EMPTY.

    Ledger transitions maintain the relationships between fields. Direct
    construction does not check those relationships.
    """

    started: bool = False
    increment: str | None = None
    config_digest: str | None = None
    last_at: _datetime | None = None
    next_assignment: int = 1
    open_assignment: OpenAssignment | None = None
    current_step: int = 0
    steps: tuple[StepFact, ...] = ()
    outcomes: tuple[OutcomeFact, ...] = ()
    coders: tuple[str, ...] = ()
    verdicts: tuple[VerdictFact, ...] = ()


EMPTY = Facts()


class Rejection(_Enum):
    """Structural rejection reasons in first-failure precedence order."""

    malformed = "malformed"
    not_started = "not_started"
    already_started = "already_started"
    time_regression = "time_regression"
    assignment_open = "assignment_open"
    assignment_sequence = "assignment_sequence"
    step_sequence = "step_sequence"
    step_role = "step_role"
    step_completed = "step_completed"
    unknown_assignment = "unknown_assignment"
    stale_outcome = "stale_outcome"
    provider_mismatch = "provider_mismatch"
    missing_verdict = "missing_verdict"
    unexpected_verdict = "unexpected_verdict"


@_dataclass(frozen=True)
class Accepted:
    facts: Facts


@_dataclass(frozen=True)
class Rejected:
    reason: Rejection
    facts: Facts


class MalformedEvent(ValueError):
    """An event is outside the canonical encoding domain."""


@_dataclass
class LedgerRejection(Exception):
    """Raised during replay at the first malformed or rejected event."""

    reason: Rejection
    seq: int


def _hex_digest(value: object) -> bool:
    return (
        type(value) is str and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _integer(value: object) -> bool:
    return type(value) is int and 1 <= value <= _MAX_INTEGER


def _text(value: object) -> bool:
    if type(value) is not str or not value:
        return False
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return False
    return True


def _valid_at(at: object) -> bool:
    # Check the exact timezone class before invoking any offset behaviour.
    return (
        type(at) is _datetime
        and 2000 <= at.year <= 9999
        and type(at.tzinfo) is _timezone
        and at.utcoffset() == _timedelta(0)
    )


def _valid_started(event: Started) -> bool:
    return _text(event.increment) and _hex_digest(event.config_digest)


def _valid_assigned(event: Assigned) -> bool:
    return (
        _integer(event.assignment) and _integer(event.step)
        and type(event.role) is str and event.role in _ROLES
        and _text(event.provider)
    )


def _valid_outcome(event: Outcome) -> bool:
    return (
        _integer(event.assignment) and _text(event.provider)
        and type(event.exit_class) is str and event.exit_class in _EXIT_CLASSES
        and (event.verdict is None or (
            type(event.verdict) is str and event.verdict in _VERDICTS
        ))
    )


def _is_event(event: object) -> _TypeGuard[_EventValue]:
    return any(type(event) is cls for cls in _EVENTS)


def _valid(event: object) -> _TypeGuard[_EventValue]:
    if not _is_event(event):
        return False
    if not _valid_at(event.at):
        return False
    if type(event) is Started:
        return _valid_started(event)
    if type(event) is Assigned:
        return _valid_assigned(event)
    if type(event) is Outcome:
        return _valid_outcome(event)
    return False


def apply(facts: Facts, event: object) -> Accepted | Rejected:
    """Apply one event to EMPTY or ledger-produced Facts.

    Return Accepted with a new projection, or Rejected with the first
    applicable reason and the identical input Facts. Invalid events are
    rejected without raising. Inconsistent hand-built Facts are outside
    the contract and may raise IndexError. No policy checks are made.
    """
    if not _valid(event):
        return Rejected(Rejection.malformed, facts)
    # Rules 2–3: Started must come first and only once.
    starting = type(event) is Started
    if facts.started == starting:
        reason = Rejection.already_started if starting else Rejection.not_started
        return Rejected(reason, facts)
    if facts.last_at is not None and event.at < facts.last_at:
        return Rejected(Rejection.time_regression, facts)
    return _transition(facts, event)


def _transition(facts: Facts, event: _EventValue) -> Accepted | Rejected:
    """Dispatch a validated event after the common rejection rules."""
    if type(event) is Started:
        return _start(facts, event)
    if type(event) is Assigned:
        return _assign(facts, event)
    if type(event) is Outcome:
        return _close(facts, event)
    return Rejected(Rejection.malformed, facts)


def _start(facts: Facts, event: Started) -> Accepted:
    return Accepted(_replace(
        facts, started=True, increment=event.increment,
        config_digest=event.config_digest, last_at=event.at,
    ))


def _assignment_steps(
    facts: Facts, event: Assigned,
) -> tuple[StepFact, ...] | Rejection:
    """Check step sequence, role and completion, then record the launch."""
    if event.step not in (facts.current_step, facts.current_step + 1):
        return Rejection.step_sequence
    if event.step != facts.current_step:
        step = StepFact(event.step, event.role, (event.assignment,), False)
        return facts.steps + (step,)

    # A valid step is positive, so a retry always has a current, last step.
    step = facts.steps[-1]
    if step.role != event.role:
        return Rejection.step_role
    if step.completed:
        return Rejection.step_completed
    updated = _replace(step, assignments=step.assignments + (event.assignment,))
    return facts.steps[:-1] + (updated,)


def _assign(facts: Facts, event: Assigned) -> Accepted | Rejected:
    if facts.open_assignment is not None:
        return Rejected(Rejection.assignment_open, facts)
    if event.assignment != facts.next_assignment:
        return Rejected(Rejection.assignment_sequence, facts)
    steps = _assignment_steps(facts, event)
    if isinstance(steps, Rejection):
        return Rejected(steps, facts)

    coders = facts.coders
    if event.role == _CODER and event.provider not in coders:
        coders += (event.provider,)
    opened = OpenAssignment(event.assignment, event.step, event.role, event.provider)
    return Accepted(_replace(
        facts, last_at=event.at, open_assignment=opened,
        next_assignment=facts.next_assignment + 1,
        current_step=event.step, steps=steps, coders=coders,
    ))


def _verdict_rejection(opened: OpenAssignment, event: Outcome) -> Rejection | None:
    requires_verdict = opened.role == _REVIEWER and event.exit_class == _OK
    if requires_verdict and event.verdict is None:
        return Rejection.missing_verdict
    if not requires_verdict and event.verdict is not None:
        return Rejection.unexpected_verdict
    return None


def _close(facts: Facts, event: Outcome) -> Accepted | Rejected:
    opened = facts.open_assignment
    if event.assignment >= facts.next_assignment:
        return Rejected(Rejection.unknown_assignment, facts)
    if opened is None or event.assignment != opened.assignment:
        return Rejected(Rejection.stale_outcome, facts)
    if event.provider != opened.provider:
        return Rejected(Rejection.provider_mismatch, facts)
    reason = _verdict_rejection(opened, event)
    if reason is not None:
        return Rejected(reason, facts)

    outcome = OutcomeFact(event.assignment, event.provider, event.exit_class, event.verdict)
    verdicts = facts.verdicts
    steps = facts.steps
    # Rules 13–14 ensure only a successful review carries a verdict.
    if event.verdict is not None:
        verdicts += (VerdictFact(
            opened.step, opened.assignment, opened.provider, event.verdict,
        ),)
    # After verdict validation, success completes either role. An open
    # assignment always belongs to the last step because launches are serial.
    if event.exit_class == _OK:
        steps = steps[:-1] + (_replace(steps[-1], completed=True),)
    return Accepted(_replace(
        facts, last_at=event.at, open_assignment=None, steps=steps,
        outcomes=facts.outcomes + (outcome,), verdicts=verdicts,
    ))


def _format_at(at: _datetime) -> str:
    return (
        f"{at.year:04d}-{at.month:02d}-{at.day:02d}T"
        f"{at.hour:02d}:{at.minute:02d}:{at.second:02d}.{at.microsecond:06d}Z"
    )


def _parse_at(value: object) -> _datetime:
    """Parse YYYY-MM-DDTHH:MM:SS.ffffffZ using fixed ASCII positions."""
    if type(value) is not str or len(value) != 27:
        raise MalformedEvent()
    separators = (value[4], value[7], value[10], value[13], value[16], value[19], value[26])
    if separators != ("-", "-", "T", ":", ":", ".", "Z"):
        raise MalformedEvent()
    parts = (
        value[:4], value[5:7], value[8:10], value[11:13],
        value[14:16], value[17:19], value[20:26],
    )
    digits = "".join(parts)
    if not digits.isascii() or not digits.isdigit():
        raise MalformedEvent()
    try:
        year, month, day, hour, minute, second, microsecond = (
            int(part, 10) for part in parts
        )
        return _datetime(
            year, month, day, hour, minute, second, microsecond,
            tzinfo=_timezone.utc,
        )
    except ValueError as error:
        raise MalformedEvent() from error


def encode(event: object) -> bytes:
    """Return canonical UTF-8 bytes for a valid ledger event.

    Raise MalformedEvent before serialisation for invalid fields or an
    unsupported event type. Time requires an exact datetime with an exact
    zero-offset timezone and year 2000–9999. History is not checked.
    """
    if not _valid(event):
        raise MalformedEvent()
    obj: dict[str, object] = {
        field.name: getattr(event, field.name) for field in _fields(event)
    }
    obj["type"] = event.type
    obj["at"] = _format_at(event.at)
    return _json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    obj: dict[str, object] = {}
    for key, value in pairs:
        if key in obj:
            raise MalformedEvent()
        obj[key] = value
    return obj


def _reject_number(token: str) -> _NoReturn:
    raise MalformedEvent()


def _parse_integer(token: str) -> int:
    width = len(_MAX_INTEGER_TOKEN)
    if not (
        1 <= len(token) <= width and token[0] in "123456789"
        and all(c in "0123456789" for c in token)
        and (len(token) < width or token <= _MAX_INTEGER_TOKEN)
    ):
        raise MalformedEvent()
    return int(token, 10)


def _wire_string(value: object) -> str:
    if type(value) is not str:
        raise MalformedEvent()
    return value


def _wire_integer(value: object) -> int:
    if type(value) is not int:
        raise MalformedEvent()
    return value


def _wire_event(
    cls: type[_EventValue], at: _datetime, obj: dict[str, object],
) -> _EventValue:
    """Construct an event from its checked key set and exact wire types."""
    if cls is Started:
        return Started(
            at, _wire_string(obj["increment"]), _wire_string(obj["config_digest"]),
        )
    if cls is Assigned:
        return Assigned(
            at, _wire_integer(obj["assignment"]), _wire_integer(obj["step"]),
            _wire_string(obj["role"]), _wire_string(obj["provider"]),
        )
    if cls is Outcome:
        verdict = obj["verdict"]
        return Outcome(
            at, _wire_integer(obj["assignment"]), _wire_string(obj["provider"]),
            _wire_string(obj["exit_class"]),
            None if verdict is None else _wire_string(verdict),
        )
    raise MalformedEvent()


def _event_from_object(obj: object) -> _EventValue:
    """Require exactly the named event's fields and parse its wire time."""
    if type(obj) is not dict:
        raise MalformedEvent()
    fields: dict[str, object] = obj
    name = _wire_string(fields.get("type"))
    fields.pop("type")
    cls = next((candidate for candidate in _EVENTS if candidate.__name__ == name), None)
    if cls is None or fields.keys() != {field.name for field in _fields(cls)}:
        raise MalformedEvent()
    return _wire_event(cls, _parse_at(fields["at"]), fields)


def decode(data: bytes) -> _EventValue | Rejection:
    """Return the event represented by exact canonical bytes.

    Wrong types, invalid fields and noncanonical encodings return
    Rejection.malformed without raising a parsing exception. Decoding
    checks neither chain integrity nor event order.
    """
    if type(data) is not bytes:
        return Rejection.malformed
    try:
        text = data.decode("utf-8", errors="strict")
        obj: object = _json.loads(
            text, object_pairs_hook=_unique_object, parse_float=_reject_number,
            parse_constant=_reject_number, parse_int=_parse_integer,
        )
        event = _event_from_object(obj)
    except (ValueError, TypeError, OverflowError, RecursionError):
        # MalformedEvent from the JSON hooks and time parser is a ValueError.
        return Rejection.malformed
    if not _valid(event) or encode(event) != data:
        return Rejection.malformed
    return event


@_dataclass(frozen=True)
class Record:
    """One chain entry whose digest covers its sequence, link and payload."""

    seq: int
    prev: str
    payload: bytes
    digest: str


@_dataclass(frozen=True)
class IntegrityOk:
    length: int
    head: str


@_dataclass
class IntegrityError(Exception):
    """First chain failure, returned by verification and raised by replay."""

    kind: str
    seq: int


@_dataclass(frozen=True)
class AnchorOk:
    length: int
    head: str


@_dataclass(frozen=True)
class AnchorError:
    kind: str
    expected: int | str
    actual: int | str


def _digest(seq: int, prev: str, payload: bytes) -> str:
    preimage = (
        b"theseus-009a-event-v1\n" + str(seq).encode("ascii") + b"\n"
        + prev.encode("ascii") + b"\n" + payload
    )
    return _hashlib.sha256(preimage).hexdigest()


def _require_log(log: object) -> None:
    if type(log) is not tuple:
        raise TypeError("A ledger log must be an exact tuple")


def _well_shaped(record: object) -> _TypeGuard[Record]:
    return (
        type(record) is Record and type(record.seq) is int
        and _hex_digest(record.prev) and _hex_digest(record.digest)
        and type(record.payload) is bytes
    )


def verify_internal(log: tuple[Record, ...]) -> IntegrityOk | IntegrityError:
    """Check an exact tuple of records, raising TypeError for any other log.

    Return IntegrityOk with length and head, or the first IntegrityError
    by index, checking shape, sequence, link and digest in that order.
    Payload semantics are unchecked. Internal consistency cannot detect
    a removed tail, an extension or a wholesale rewrite with recomputed
    digests.
    """
    _require_log(log)
    head = GENESIS
    for i, record in enumerate(log):
        if not _well_shaped(record):
            return IntegrityError("shape", i)
        if record.seq != i:
            return IntegrityError("seq_gap", i)
        if record.prev != head:
            return IntegrityError("prev_link", i)
        if record.digest != _digest(i, record.prev, record.payload):
            return IntegrityError("digest", i)
        head = record.digest
    return IntegrityOk(len(log), head)


def verify_anchored(
    log: tuple[Record, ...], expected_head: str, expected_length: int,
) -> AnchorOk | IntegrityError | AnchorError:
    """Check an exact tuple against a separately supplied head and length.

    Raise TypeError for any other log and ValueError for a malformed
    digest or a length that is not an exact nonnegative integer.
    Return the first internal failure, then any length or head mismatch,
    otherwise AnchorOk. This does not authenticate the supplied anchors
    or check payload semantics.
    """
    _require_log(log)
    if type(expected_length) is not int or expected_length < 0:
        raise ValueError("Invalid expected length")
    if not _hex_digest(expected_head):
        raise ValueError("Invalid expected head")
    result = verify_internal(log)
    if isinstance(result, IntegrityError):
        return result
    if result.length != expected_length:
        return AnchorError("length", expected_length, result.length)
    if result.head != expected_head:
        return AnchorError("head", expected_head, result.head)
    return AnchorOk(result.length, result.head)


def fold(log: tuple[Record, ...]) -> Facts:
    """Verify and replay the same exact tuple, returning Facts or EMPTY.

    Raise TypeError for any other log. An IntegrityError anywhere in
    the chain takes precedence over the first LedgerRejection during
    decoding or application. Replay supplies no external anchor check.
    """
    integrity = verify_internal(log)
    if isinstance(integrity, IntegrityError):
        raise integrity
    facts = EMPTY
    for record in log:
        event = decode(record.payload)
        if event is Rejection.malformed:
            raise LedgerRejection(Rejection.malformed, record.seq)
        result = apply(facts, event)
        if isinstance(result, Rejected):
            raise LedgerRejection(result.reason, record.seq)
        facts = result.facts
    return facts


def append(
    log: tuple[Record, ...], event: object,
) -> tuple[tuple[Record, ...], Facts] | Rejected:
    """Fold and extend the same exact tuple without mutating it.

    Raise TypeError for any other log and propagate IntegrityError or
    LedgerRejection from the existing history before checking the event.
    Return Rejected for an invalid or inconsistent proposal, otherwise
    return the extended tuple and Facts obtained from the stored bytes.
    This performs no persistence or external anchor check.
    """
    facts = fold(log)
    try:
        payload = encode(event)
    except MalformedEvent:
        return Rejected(Rejection.malformed, facts)
    result = apply(facts, decode(payload))
    if isinstance(result, Rejected):
        return result
    seq = len(log)
    prev = log[-1].digest if log else GENESIS
    record = Record(seq, prev, payload, _digest(seq, prev, payload))
    return log + (record,), result.facts
