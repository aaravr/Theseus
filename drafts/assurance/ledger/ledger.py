"""Pure event ledger and immutable projection for a single increment."""

import hashlib as _hashlib
import json as _json
from dataclasses import dataclass as _dataclass, fields as _fields, replace as _replace
from datetime import datetime as _datetime, timedelta as _timedelta, timezone as _timezone
from enum import Enum as _Enum

GENESIS = "0" * 64
_TIME_FORMAT = "%Y-%m-%dT%H:%M:%S.%fZ"
_MAX_INTEGER = 2147483647
_EXIT_CLASSES = ("ok", "semantic_failure", "quota", "auth", "timeout", "crash")


class _Event:
    @property
    def type(self) -> str:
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


_EVENTS = {cls.__name__: cls for cls in (Started, Assigned, Outcome)}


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
    reason: Rejection
    seq: int


def _hex_digest(value):
    return (
        type(value) is str and len(value) == 64
        and all(c in "0123456789abcdef" for c in value)
    )


def _integer(value):
    return type(value) is int and 1 <= value <= _MAX_INTEGER


def _text(value):
    if type(value) is not str or not value:
        return False
    try:
        value.encode("utf-8", errors="strict")
    except UnicodeEncodeError:
        return False
    return True


def _valid(event):
    if type(event) not in (Started, Assigned, Outcome):
        return False
    if type(event.at) is not _datetime or not 2000 <= event.at.year <= 9999:
        return False
    try:
        if event.at.utcoffset() != _timedelta(0):
            return False
    except (TypeError, ValueError, OverflowError):
        return False
    if type(event) is Started:
        return _text(event.increment) and _hex_digest(event.config_digest)
    if not _integer(event.assignment) or not _text(event.provider):
        return False
    if type(event) is Assigned:
        return (
            _integer(event.step) and type(event.role) is str
            and event.role in ("coder", "reviewer")
        )
    return (
        type(event.exit_class) is str and event.exit_class in _EXIT_CLASSES
        and (event.verdict is None or (
            type(event.verdict) is str and event.verdict in ("GO", "CHANGES")
        ))
    )


def apply(facts: Facts, event: object) -> Accepted | Rejected:
    if not _valid(event):
        return Rejected(Rejection.malformed, facts)
    if not facts.started and type(event) is not Started:
        return Rejected(Rejection.not_started, facts)
    if facts.started and type(event) is Started:
        return Rejected(Rejection.already_started, facts)
    if facts.last_at is not None and event.at < facts.last_at:
        return Rejected(Rejection.time_regression, facts)
    if type(event) is Started:
        return Accepted(_replace(
            facts, started=True, increment=event.increment,
            config_digest=event.config_digest, last_at=event.at,
        ))

    opened = facts.open_assignment
    steps = facts.steps
    if type(event) is Assigned:
        if opened is not None:
            return Rejected(Rejection.assignment_open, facts)
        if event.assignment != facts.next_assignment:
            return Rejected(Rejection.assignment_sequence, facts)
        if event.step not in (facts.current_step, facts.current_step + 1):
            return Rejected(Rejection.step_sequence, facts)
        if event.step == facts.current_step:
            step = steps[-1]
            if step.role != event.role:
                return Rejected(Rejection.step_role, facts)
            if step.completed:
                return Rejected(Rejection.step_completed, facts)
            steps = steps[:-1] + (
                _replace(step, assignments=step.assignments + (event.assignment,)),
            )
        else:
            steps += (StepFact(event.step, event.role, (event.assignment,), False),)
        coders = facts.coders
        if event.role == "coder" and event.provider not in coders:
            coders += (event.provider,)
        opened = OpenAssignment(event.assignment, event.step, event.role, event.provider)
        return Accepted(_replace(
            facts, last_at=event.at, open_assignment=opened,
            next_assignment=facts.next_assignment + 1,
            current_step=max(facts.current_step, event.step), steps=steps, coders=coders,
        ))

    if event.assignment >= facts.next_assignment:
        return Rejected(Rejection.unknown_assignment, facts)
    if opened is None or event.assignment != opened.assignment:
        return Rejected(Rejection.stale_outcome, facts)
    if event.provider != opened.provider:
        return Rejected(Rejection.provider_mismatch, facts)
    if opened.role == "reviewer" and event.exit_class == "ok" and event.verdict is None:
        return Rejected(Rejection.missing_verdict, facts)
    if event.verdict is not None and (opened.role == "coder" or event.exit_class != "ok"):
        return Rejected(Rejection.unexpected_verdict, facts)

    outcome = OutcomeFact(event.assignment, event.provider, event.exit_class, event.verdict)
    verdicts = facts.verdicts
    if opened.role == "reviewer" and event.verdict is not None:
        verdicts += (VerdictFact(
            opened.step, opened.assignment, opened.provider, event.verdict,
        ),)
    if (opened.role == "coder" and event.exit_class == "ok") or (
        opened.role == "reviewer" and event.verdict is not None
    ):
        steps = steps[:-1] + (_replace(steps[-1], completed=True),)
    return Accepted(_replace(
        facts, last_at=event.at, open_assignment=None, steps=steps,
        outcomes=facts.outcomes + (outcome,), verdicts=verdicts,
    ))


def encode(event: object) -> bytes:
    if not _valid(event):
        raise MalformedEvent()
    obj = {field.name: getattr(event, field.name) for field in _fields(event)}
    obj["type"] = event.type
    obj["at"] = event.at.strftime(_TIME_FORMAT)
    return _json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    ).encode("utf-8")


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise MalformedEvent()
        obj[key] = value
    return obj


def _reject_number(token):
    raise MalformedEvent()


def _parse_integer(token):
    if not (
        1 <= len(token) <= 10 and token[0] in "123456789"
        and all(c in "0123456789" for c in token)
        and (len(token) < 10 or token <= "2147483647")
    ):
        raise MalformedEvent()
    return int(token, 10)


def decode(data: bytes) -> Started | Assigned | Outcome | Rejection:
    if type(data) is not bytes:
        return Rejection.malformed
    try:
        text = data.decode("utf-8", errors="strict")
        obj = _json.loads(
            text, object_pairs_hook=_unique_object, parse_float=_reject_number,
            parse_constant=_reject_number, parse_int=_parse_integer,
        )
        if type(obj) is not dict or type(obj.get("type")) is not str:
            return Rejection.malformed
        cls = _EVENTS.get(obj.pop("type"))
        if cls is None or obj.keys() != {field.name for field in _fields(cls)}:
            return Rejection.malformed
        at = obj["at"]
        if type(at) is not str or len(at) != 27:
            return Rejection.malformed
        obj["at"] = _datetime.strptime(at, _TIME_FORMAT).replace(tzinfo=_timezone.utc)
        event = cls(**obj)
        if not _valid(event) or encode(event) != data:
            return Rejection.malformed
        return event
    except (ValueError, TypeError, OverflowError, RecursionError):
        return Rejection.malformed


@_dataclass(frozen=True)
class Record:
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


def verify_internal(log: tuple[Record, ...]) -> IntegrityOk | IntegrityError:
    """Check internal consistency only.

    Cannot detect a removed tail, an extension or a wholesale rewrite
    with recomputed digests.
    """
    head = GENESIS
    for i, record in enumerate(log):
        if (
            type(record) is not Record or type(record.seq) is not int
            or not _hex_digest(record.prev) or not _hex_digest(record.digest)
            or type(record.payload) is not bytes
        ):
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
    facts = fold(log)
    result = apply(facts, event)
    if isinstance(result, Rejected):
        return result
    seq = len(log)
    prev = log[-1].digest if log else GENESIS
    payload = encode(event)
    record = Record(seq, prev, payload, _digest(seq, prev, payload))
    return log + (record,), result.facts
