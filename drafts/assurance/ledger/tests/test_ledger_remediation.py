"""Regression tests X1–X11 for the 009a-R ledger remediation."""

import hashlib
from dataclasses import replace
from datetime import datetime, timedelta, timezone, tzinfo

import pytest

from drafts.assurance.ledger.ledger import (
    EMPTY,
    Accepted,
    AnchorOk,
    Assigned,
    Facts,
    IntegrityOk,
    MalformedEvent,
    OpenAssignment,
    Outcome,
    OutcomeFact,
    Record,
    Rejected,
    Rejection,
    Started,
    StepFact,
    VerdictFact,
    append,
    apply,
    decode,
    encode,
    fold,
    verify_anchored,
    verify_internal,
)


def T(second):
    return datetime(2026, 12, 28, 0, 0, second, tzinfo=timezone.utc)


DIGEST = "a" * 64
STAMP = b"2026-12-28T00:00:00.000000Z"


def started_payload(stamp=STAMP, increment=b"009a-demo", digest=b"a" * 64):
    return (
        b'{"at":"' + stamp
        + b'","config_digest":"' + digest
        + b'","increment":"' + increment
        + b'","type":"Started"}'
    )


def assigned_payload(role):
    return (
        b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z",'
        b'"provider":"codex","role":"' + role + b'","step":1,"type":"Assigned"}'
    )


def outcome_payload(exit_class, verdict):
    return (
        b'{"assignment":1,"at":"2026-12-28T00:00:02.000000Z",'
        b'"exit_class":"' + exit_class
        + b'","provider":"codex","type":"Outcome","verdict":' + verdict + b"}"
    )


def rechain(payloads):
    records = []
    prev = "0" * 64
    for seq, payload in enumerate(payloads):
        preimage = (
            b"theseus-009a-event-v1\n"
            + str(seq).encode("ascii")
            + b"\n"
            + prev.encode("ascii")
            + b"\n"
            + payload
        )
        digest = hashlib.sha256(preimage).hexdigest()
        records.append(Record(seq, prev, payload, digest))
        prev = digest
    return tuple(records)


STARTED = Facts(
    started=True,
    increment="009a-demo",
    config_digest=DIGEST,
    last_at=T(0),
    next_assignment=1,
    open_assignment=None,
    current_step=0,
    steps=(),
    outcomes=(),
    coders=(),
    verdicts=(),
)
CODING = replace(
    STARTED,
    last_at=T(1),
    next_assignment=2,
    open_assignment=OpenAssignment(1, 1, "coder", "codex"),
    current_step=1,
    steps=(StepFact(1, "coder", (1,), False),),
    coders=("codex",),
)
REVIEWING = replace(
    CODING,
    open_assignment=OpenAssignment(1, 1, "reviewer", "codex"),
    steps=(StepFact(1, "reviewer", (1,), False),),
    coders=(),
)
START_LOG = rechain((started_payload(),))
ASSIGNMENT = Assigned(T(1), 1, 1, "coder", "codex")


def assert_rejected(facts, event, reason):
    result = apply(facts, event)
    assert result == Rejected(reason, facts)
    assert result.facts is facts


def assert_valid(facts, event, payload, expected):
    assert encode(event) == payload
    assert decode(payload) == event
    assert apply(facts, event) == Accepted(expected)


def assert_malformed(facts, event, payload):
    assert_rejected(facts, event, Rejection.malformed)
    with pytest.raises(MalformedEvent):
        encode(event)
    assert decode(payload) is Rejection.malformed


def anchored_start(log):
    return verify_anchored(log, START_LOG[0].digest, 1)


def append_assignment(log):
    return append(log, ASSIGNMENT)


LOG_OPERATIONS = (fold, verify_internal, anchored_start, append_assignment)


@pytest.mark.parametrize("operation", LOG_OPERATIONS)
def test_x1_iterator_exhaustion(operation):
    log = START_LOG
    head = log[0].digest
    assert fold(log) == STARTED
    assert verify_internal(log) == IntegrityOk(1, head)
    assert verify_anchored(log, head, 1) == AnchorOk(1, head)
    assert append(log, ASSIGNMENT) == (
        rechain((started_payload(), assigned_payload(b"coder"))),
        CODING,
    )

    iterator = iter(log)
    with pytest.raises(TypeError):
        operation(iterator)
    assert next(iterator) == log[0]

    generator = (record for record in log)
    with pytest.raises(TypeError):
        operation(generator)
    assert next(generator) == log[0]


class PlainTuple(tuple):
    pass


class HostileTuple(tuple):
    def __iter__(self):
        self.iterated = True
        yield from rechain((started_payload(increment=b"other"),))


@pytest.mark.parametrize("operation", LOG_OPERATIONS)
def test_x2_exact_tuple_required(operation):
    log = START_LOG
    assert type(log) is tuple
    assert fold(log) == STARTED

    hostile = HostileTuple(log)
    assert hostile[0] == log[0]
    alternate = tuple(iter(hostile))
    assert alternate != log
    assert fold(alternate) == replace(STARTED, increment="other")

    hostile.iterated = False
    with pytest.raises(TypeError):
        operation(hostile)
    assert hostile.iterated is False

    for invalid in (PlainTuple(log), list(log), None):
        with pytest.raises(TypeError):
            operation(invalid)


class ZeroOffset(tzinfo):
    def utcoffset(self, dt):
        return timedelta(0)

    def dst(self, dt):
        return timedelta(0)


class VaryingOffset(ZeroOffset):
    def __init__(self):
        self.calls = 0

    def utcoffset(self, dt):
        self.calls += 1
        if self.calls == 1:
            return timedelta(0)
        return timedelta(hours=-1)


@pytest.mark.parametrize("zone_type", (ZeroOffset, VaryingOffset))
def test_x3_unsupported_timezone(zone_type):
    payload = assigned_payload(b"coder")
    for zone in (timezone.utc, timezone(timedelta(0))):
        event = replace(ASSIGNMENT, at=T(1).replace(tzinfo=zone))
        assert_valid(STARTED, event, payload, CODING)
        assert append(START_LOG, event) == (
            rechain((started_payload(), payload)),
            CODING,
        )

    # Before R2, the first zero offset passed validation. The later -01:00
    # offset made 23:59:59 compare as 00:59:59 UTC on the following day,
    # bypassing time_regression against midnight. The stored wall time
    # would instead replay as 23:59:59 UTC on the preceding day.
    earlier = datetime(2026, 12, 27, 23, 59, 59, tzinfo=timezone.utc)
    regression = replace(ASSIGNMENT, at=earlier)
    assert_rejected(STARTED, regression, Rejection.time_regression)
    assert append(START_LOG, regression) == Rejected(
        Rejection.time_regression, STARTED
    )

    # Give each entry point a fresh zone so its first offset is always zero.
    def unsupported(at):
        return replace(ASSIGNMENT, at=at.replace(tzinfo=zone_type()))

    for at in (T(1), earlier):
        with pytest.raises(MalformedEvent):
            encode(unsupported(at))
        assert_rejected(STARTED, unsupported(at), Rejection.malformed)
        assert append(START_LOG, unsupported(at)) == Rejected(
            Rejection.malformed, STARTED
        )
    assert START_LOG == rechain((started_payload(),))


def test_x4_append_equals_replay_at_every_prefix():
    # A named zero-offset timezone is valid but distinct from timezone.utc.
    # Datetime equality alone would conceal a retained caller timezone.
    zone = timezone(timedelta(0), "ledger-zero")
    assert zone is not timezone.utc
    events = (
        Started(T(0), "009a-demo", DIGEST),
        ASSIGNMENT,
        Outcome(T(2), 1, "codex", "ok", None),
        Assigned(T(3), 2, 2, "reviewer", "gemini"),
        Outcome(T(4), 2, "gemini", "ok", "GO"),
    )
    payloads = (
        started_payload(),
        assigned_payload(b"coder"),
        outcome_payload(b"ok", b"null"),
        (
            b'{"assignment":2,"at":"2026-12-28T00:00:03.000000Z",'
            b'"provider":"gemini","role":"reviewer","step":2,"type":"Assigned"}'
        ),
        (
            b'{"assignment":2,"at":"2026-12-28T00:00:04.000000Z",'
            b'"exit_class":"ok","provider":"gemini","type":"Outcome","verdict":"GO"}'
        ),
    )
    coded = replace(
        CODING,
        last_at=T(2),
        open_assignment=None,
        steps=(StepFact(1, "coder", (1,), True),),
        outcomes=(OutcomeFact(1, "codex", "ok", None),),
    )
    reviewing = replace(
        coded,
        last_at=T(3),
        next_assignment=3,
        open_assignment=OpenAssignment(2, 2, "reviewer", "gemini"),
        current_step=2,
        steps=coded.steps + (StepFact(2, "reviewer", (2,), False),),
    )
    reviewed = replace(
        reviewing,
        last_at=T(4),
        open_assignment=None,
        steps=coded.steps + (StepFact(2, "reviewer", (2,), True),),
        outcomes=coded.outcomes + (OutcomeFact(2, "gemini", "ok", "GO"),),
        verdicts=(VerdictFact(2, 2, "gemini", "GO"),),
    )
    expected = (STARTED, CODING, coded, reviewing, reviewed)
    expected_log = rechain(payloads)

    log = ()
    for index, event in enumerate(events):
        supplied = replace(event, at=event.at.replace(tzinfo=zone))
        log, facts = append(log, supplied)
        assert type(log) is tuple
        assert log == expected_log[:index + 1]
        replayed = fold(log)
        assert facts == expected[index]
        assert replayed == expected[index]
        assert facts == replayed
        assert facts.last_at.tzinfo is timezone.utc
        assert replayed.last_at.tzinfo is timezone.utc


@pytest.mark.parametrize(
    ("year", "stamp"),
    (
        (2000, b"2000-01-01T00:00:00.000000Z"),
        (9999, b"9999-01-01T00:00:00.000000Z"),
    ),
)
def test_x5_year_bounds(year, stamp):
    at = datetime(year, 1, 1, tzinfo=timezone.utc)
    assert_valid(
        EMPTY,
        Started(at, "009a-demo", DIGEST),
        started_payload(stamp),
        replace(STARTED, last_at=at),
    )

    too_early = datetime(1999, 12, 31, 23, 59, 59, 999999, timezone.utc)
    assert_malformed(
        EMPTY,
        Started(too_early, "009a-demo", DIGEST),
        started_payload(b"1999-12-31T23:59:59.999999Z"),
    )
    # datetime cannot represent year 10000. Its raw JSON remains testable.
    with pytest.raises(ValueError):
        datetime(10000, 1, 1, tzinfo=timezone.utc)
    assert decode(
        started_payload(b"10000-01-01T00:00:00.000000Z")
    ) is Rejection.malformed


@pytest.mark.parametrize(
    ("role", "expected"),
    (("coder", CODING), ("reviewer", REVIEWING)),
)
def test_x6_role_vocabulary(role, expected):
    assert_valid(
        STARTED,
        replace(ASSIGNMENT, role=role),
        assigned_payload(role.encode("ascii")),
        expected,
    )
    for invalid in ("Coder", ""):
        assert_malformed(
            STARTED,
            replace(ASSIGNMENT, role=invalid),
            assigned_payload(invalid.encode("ascii")),
        )


@pytest.mark.parametrize(
    ("exit_class", "completed"),
    (
        ("ok", True),
        ("semantic_failure", False),
        ("quota", False),
        ("auth", False),
        ("timeout", False),
        ("crash", False),
    ),
)
def test_x7_exit_class_vocabulary(exit_class, completed):
    expected = replace(
        CODING,
        last_at=T(2),
        open_assignment=None,
        steps=(StepFact(1, "coder", (1,), completed),),
        outcomes=(OutcomeFact(1, "codex", exit_class, None),),
    )
    assert_valid(
        CODING,
        Outcome(T(2), 1, "codex", exit_class, None),
        outcome_payload(exit_class.encode("ascii"), b"null"),
        expected,
    )
    for invalid in ("OK", "quota "):
        assert_malformed(
            CODING,
            Outcome(T(2), 1, "codex", invalid, None),
            outcome_payload(invalid.encode("ascii"), b"null"),
        )


@pytest.mark.parametrize(
    ("verdict", "token"),
    (("GO", b'"GO"'), ("CHANGES", b'"CHANGES"'), (None, b"null")),
)
def test_x8_verdict_vocabulary(verdict, token):
    if verdict is None:
        facts = CODING
        role = "coder"
        verdicts = ()
    else:
        facts = REVIEWING
        role = "reviewer"
        verdicts = (VerdictFact(1, 1, "codex", verdict),)
    expected = replace(
        facts,
        last_at=T(2),
        open_assignment=None,
        steps=(StepFact(1, role, (1,), True),),
        outcomes=(OutcomeFact(1, "codex", "ok", verdict),),
        verdicts=verdicts,
    )
    assert_valid(
        facts,
        Outcome(T(2), 1, "codex", "ok", verdict),
        outcome_payload(b"ok", token),
        expected,
    )
    for invalid, raw in (("go", b'"go"'), ("", b'""')):
        assert_malformed(
            REVIEWING,
            Outcome(T(2), 1, "codex", "ok", invalid),
            outcome_payload(b"ok", raw),
        )


@pytest.mark.parametrize("invalid", ("a" * 63, "a" * 65, "A" * 64))
def test_x9_config_digest(invalid):
    digest = "0123456789abcdef" * 4
    assert_valid(
        EMPTY,
        Started(T(0), "009a-demo", digest),
        started_payload(digest=b"0123456789abcdef" * 4),
        replace(STARTED, config_digest=digest),
    )
    assert_malformed(
        EMPTY,
        Started(T(0), "009a-demo", invalid),
        started_payload(digest=invalid.encode("ascii")),
    )


def test_x10_increment_length():
    assert_valid(
        EMPTY,
        Started(T(0), "x", DIGEST),
        started_payload(increment=b"x"),
        replace(STARTED, increment="x"),
    )
    assert_malformed(
        EMPTY,
        Started(T(0), "", DIGEST),
        started_payload(increment=b""),
    )


@pytest.mark.parametrize(
    "invalid_stamp",
    (
        b"2026-12-28t00:00:00.000000Z",
        b"2026-12-28T00:00:00.000000z",
        "٢٠٢٦-12-28T00:00:00.000000Z".encode("utf-8"),
        b"2026-12-28T00:00:00Z",
        b"2026-13-28T00:00:00.000000Z",
        b"2026-02-30T00:00:00.000000Z",
    ),
)
def test_x11_time_codec(invalid_stamp):
    boundaries = (
        (
            datetime(2000, 1, 1, 0, 0, 0, 0, timezone.utc),
            b"2000-01-01T00:00:00.000000Z",
        ),
        (
            datetime(9999, 12, 31, 23, 59, 59, 999999, timezone.utc),
            b"9999-12-31T23:59:59.999999Z",
        ),
    )
    for at, stamp in boundaries:
        assert len(stamp) == 27
        event = Started(at, "009a-demo", DIGEST)
        payload = started_payload(stamp)
        assert encode(event) == payload
        decoded = decode(payload)
        assert decoded == event
        assert decoded.at.tzinfo is timezone.utc

    raw = (
        b'{"at":"' + invalid_stamp
        + b'","config_digest":"' + b"a" * 64
        + b'","increment":"009a-demo","type":"Started"}'
    )
    assert decode(raw) is Rejection.malformed
