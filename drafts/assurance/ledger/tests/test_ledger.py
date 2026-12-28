"""Acceptance tests for 009a-successor, including mandatory S1 in L13."""

import ast
import hashlib
from dataclasses import FrozenInstanceError, asdict, fields, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from drafts.assurance.ledger.ledger import (
    EMPTY,
    GENESIS,
    Accepted,
    AnchorError,
    AnchorOk,
    Assigned,
    Facts,
    IntegrityError,
    IntegrityOk,
    LedgerRejection,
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


def T(i):
    return datetime(2026, 12, 28, 0, 0, i, tzinfo=timezone.utc)


payload0 = (
    b'{"at":"2026-12-28T00:00:00.000000Z","config_digest":"'
    + b"a" * 64
    + b'","increment":"009a-demo","type":"Started"}'
)
payload1 = (
    b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z",'
    b'"provider":"codex","role":"coder","step":1,"type":"Assigned"}'
)
payload2 = (
    b'{"assignment":1,"at":"2026-12-28T00:00:02.000000Z",'
    b'"exit_class":"ok","provider":"codex","type":"Outcome","verdict":null}'
)
payload3 = (
    b'{"assignment":2,"at":"2026-12-28T00:00:03.000000Z",'
    b'"provider":"gemini","role":"reviewer","step":2,"type":"Assigned"}'
)
payload4 = (
    b'{"assignment":2,"at":"2026-12-28T00:00:04.000000Z",'
    b'"exit_class":"ok","provider":"gemini","type":"Outcome","verdict":"GO"}'
)
payload5 = (
    b'{"assignment":3,"at":"2026-12-28T00:00:05.000000Z",'
    b'"provider":"codex","role":"coder","step":3,"type":"Assigned"}'
)
G_PAYLOADS = (payload0, payload1, payload2, payload3, payload4)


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


def chain(events):
    return rechain(encode(event) for event in events)


def g_events():
    return (
        Started(T(0), "009a-demo", "a" * 64),
        Assigned(T(1), 1, 1, "coder", "codex"),
        Outcome(T(2), 1, "codex", "ok", None),
        Assigned(T(3), 2, 2, "reviewer", "gemini"),
        Outcome(T(4), 2, "gemini", "ok", "GO"),
    )


@pytest.fixture
def G():
    log = chain(g_events())
    assert log == rechain(G_PAYLOADS)
    return log


@pytest.fixture
def P6():
    return chain((
        Started(T(0), "009a-demo", "a" * 64),
        Assigned(T(1), 1, 1, "coder", "codex"),
        Outcome(T(2), 1, "codex", "timeout", None),
        Assigned(T(3), 2, 1, "coder", "codex"),
        Outcome(T(4), 2, "codex", "auth", None),
    ))


@pytest.fixture
def P7():
    return chain((
        Started(T(0), "009a-demo", "a" * 64),
        Assigned(T(1), 1, 1, "coder", "codex"),
        Outcome(T(2), 1, "codex", "crash", None),
    ))


@pytest.fixture
def F1():
    return Facts(
        started=True,
        increment="009a-demo",
        config_digest="a" * 64,
        last_at=T(0),
        next_assignment=1,
        open_assignment=None,
        current_step=0,
        steps=(),
        outcomes=(),
        coders=(),
        verdicts=(),
    )


@pytest.fixture
def F3():
    return Facts(
        started=True,
        increment="009a-demo",
        config_digest="a" * 64,
        last_at=T(2),
        next_assignment=2,
        open_assignment=None,
        current_step=1,
        steps=(StepFact(1, "coder", (1,), True),),
        outcomes=(OutcomeFact(1, "codex", "ok", None),),
        coders=("codex",),
        verdicts=(),
    )


@pytest.fixture
def F4():
    return Facts(
        started=True,
        increment="009a-demo",
        config_digest="a" * 64,
        last_at=T(3),
        next_assignment=3,
        open_assignment=OpenAssignment(2, 2, "reviewer", "gemini"),
        current_step=2,
        steps=(
            StepFact(1, "coder", (1,), True),
            StepFact(2, "reviewer", (2,), False),
        ),
        outcomes=(OutcomeFact(1, "codex", "ok", None),),
        coders=("codex",),
        verdicts=(),
    )


@pytest.fixture
def FG():
    return Facts(
        started=True,
        increment="009a-demo",
        config_digest="a" * 64,
        last_at=T(4),
        next_assignment=3,
        open_assignment=None,
        current_step=2,
        steps=(
            StepFact(1, "coder", (1,), True),
            StepFact(2, "reviewer", (2,), True),
        ),
        outcomes=(
            OutcomeFact(1, "codex", "ok", None),
            OutcomeFact(2, "gemini", "ok", "GO"),
        ),
        coders=("codex",),
        verdicts=(VerdictFact(2, 2, "gemini", "GO"),),
    )


@pytest.fixture
def FP6():
    return Facts(
        started=True,
        increment="009a-demo",
        config_digest="a" * 64,
        last_at=T(4),
        next_assignment=3,
        open_assignment=None,
        current_step=1,
        steps=(StepFact(1, "coder", (1, 2), False),),
        outcomes=(
            OutcomeFact(1, "codex", "timeout", None),
            OutcomeFact(2, "codex", "auth", None),
        ),
        coders=("codex",),
        verdicts=(),
    )


def assert_rejected(facts, event, reason):
    before = asdict(facts)
    result = apply(facts, event)
    assert result == Rejected(reason, facts)
    assert result.reason is reason
    assert result.facts is facts
    assert asdict(facts) == before


def assert_integrity_error(result, kind, seq):
    assert type(result) is IntegrityError
    assert result.kind == kind
    assert result.seq == seq


def assert_fold_rejection(log, reason, seq):
    with pytest.raises(LedgerRejection) as caught:
        fold(log)
    assert type(caught.value) is LedgerRejection
    assert caught.value.reason is reason
    assert caught.value.seq == seq


def assert_intact(payloads):
    log = rechain(payloads)
    head = log[-1].digest if log else "0" * 64
    assert verify_internal(log) == IntegrityOk(len(payloads), head)
    return log


def edit_payload_byte(log, index):
    record = log[index]
    payload = bytes((record.payload[0] ^ 1,)) + record.payload[1:]
    return log[:index] + (replace(record, payload=payload),) + log[index + 1:]


def test_l1_canonical_form(G):
    events = g_events()
    assert GENESIS == "0" * 64
    assert encode(events[0]) == payload0
    assert encode(events[1]) == payload1
    assert encode(events[2]) == payload2
    expected_digest = hashlib.sha256(
        b"theseus-009a-event-v1\n0\n" + b"0" * 64 + b"\n" + payload0
    ).hexdigest()
    assert G[0] == Record(0, "0" * 64, payload0, expected_digest)

    invalid = (
        Assigned(T(1), 1, 1.0, "coder", "codex"),
        Assigned(T(1), 1, True, "coder", "codex"),
        Assigned(T(1).replace(tzinfo=None), 1, 1, "coder", "codex"),
        Assigned(
            T(1).replace(tzinfo=timezone(timedelta(hours=1))),
            1, 1, "coder", "codex",
        ),
        Started(T(0), "009a-demo", "A" * 64),
        Assigned(T(1), 1, 1, "coder", ""),
    )
    for event in invalid:
        with pytest.raises(MalformedEvent):
            encode(event)


def test_l2_internal_integrity(G):
    head = rechain(G_PAYLOADS)[4].digest
    assert verify_internal(G) == IntegrityOk(5, head)
    assert verify_internal(()) == IntegrityOk(0, "0" * 64)

    cases = (
        (edit_payload_byte(G, 2), "digest", 2),
        (G[:2] + G[3:], "seq_gap", 2),
        (G[:2] + (G[3], G[2]) + G[4:], "seq_gap", 2),
        (G[:3] + (G[2],) + G[3:], "seq_gap", 3),
        ((replace(G[0], prev="1" * 64),) + G[1:], "prev_link", 0),
        (G[:1] + (replace(G[1], seq="1"),) + G[2:], "shape", 1),
    )
    for log, kind, seq in cases:
        assert_integrity_error(verify_internal(log), kind, seq)


def test_l3_anchored_integrity(G):
    head = rechain(G_PAYLOADS)[4].digest
    assert verify_anchored(G, head, 5) == AnchorOk(5, head)
    assert verify_anchored((), "0" * 64, 0) == AnchorOk(0, "0" * 64)

    truncated = G[:4]
    truncated_head = rechain(G_PAYLOADS[:4])[3].digest
    assert verify_internal(truncated) == IntegrityOk(4, truncated_head)
    assert verify_anchored(truncated, head, 5) == AnchorError("length", 5, 4)

    extended = chain(g_events() + (Assigned(T(5), 3, 3, "coder", "codex"),))
    extended_expected = rechain(G_PAYLOADS + (payload5,))
    assert extended == extended_expected
    assert verify_internal(extended) == IntegrityOk(6, extended_expected[5].digest)
    assert verify_anchored(extended, head, 5) == AnchorError("length", 5, 6)

    rewritten_payloads = (
        payload0,
        payload1,
        payload2,
        payload3.replace(b"gemini", b"claude"),
        payload4.replace(b"gemini", b"claude"),
    )
    H = rechain(rewritten_payloads)
    rewritten_head = H[4].digest
    assert verify_internal(H) == IntegrityOk(5, rewritten_head)
    assert verify_anchored(H, head, 5) == AnchorError(
        "head", head, rewritten_head
    )

    damaged = edit_payload_byte(G, 2)
    assert_integrity_error(verify_anchored(damaged, "1" * 64, 4), "digest", 2)
    with pytest.raises(ValueError):
        verify_anchored(G, head, -1)


def test_l4_immutability(G, P6, F3, F4, FG, FP6):
    prefix = G[:3]
    event = g_events()[3]
    new_log, new_facts = append(prefix, event)
    assert type(new_log) is tuple
    assert new_log is not prefix
    assert len(new_log) == 4
    assert new_log == rechain(G_PAYLOADS[:4])
    assert new_log == G[:4]
    assert new_facts == F4
    assert prefix == rechain(G_PAYLOADS[:3])

    original = fold(prefix)
    assert original == F3
    assert apply(original, event) == Accepted(F4)
    assert original == F3
    assert prefix == rechain(G_PAYLOADS[:3])

    projected = fold(G)
    assert projected == FG
    for collection in (
        projected.steps,
        projected.outcomes,
        projected.coders,
        projected.verdicts,
    ):
        assert type(collection) is tuple

    repeated = fold(P6)
    assert repeated == FP6
    for step, expected in (
        (projected.steps[0], (1,)),
        (projected.steps[1], (2,)),
        (repeated.steps[0], (1, 2)),
    ):
        assert type(step.assignments) is tuple
        assert step.assignments == expected
        assert all(type(value) is int for value in step.assignments)

    frozen_objects = g_events() + (
        G[0],
        projected,
        projected.steps[0],
        projected.outcomes[0],
        projected.verdicts[0],
        new_facts.open_assignment,
    )
    for obj in frozen_objects:
        for field in fields(obj):
            with pytest.raises(FrozenInstanceError):
                setattr(obj, field.name, getattr(obj, field.name))


def test_l5_replay(G, FG):
    assert fold(G) == FG
    assert fold(G) == FG

    swapped = assert_intact((payload0, payload2, payload1, payload3, payload4))
    assert_fold_rejection(swapped, Rejection.unknown_assignment, 1)


def test_l6_assignment_identity(P6, FP6):
    facts = fold(P6)
    assert facts == FP6
    expected = replace(
        FP6,
        last_at=T(5),
        next_assignment=4,
        open_assignment=OpenAssignment(3, 1, "coder", "gemini"),
        steps=(StepFact(1, "coder", (1, 2, 3), False),),
        coders=("codex", "gemini"),
    )
    assert apply(
        facts, Assigned(T(5), 3, 1, "coder", "gemini")
    ) == Accepted(expected)

    for number in (2, 4):
        assert_rejected(
            fold(P6),
            Assigned(T(5), number, 1, "coder", "gemini"),
            Rejection.assignment_sequence,
        )

    open_facts = fold(P6[:4])
    assert open_facts == replace(
        FP6,
        last_at=T(3),
        open_assignment=OpenAssignment(2, 1, "coder", "codex"),
        outcomes=(OutcomeFact(1, "codex", "timeout", None),),
    )
    assert_rejected(
        open_facts,
        Assigned(T(4), 3, 1, "coder", "gemini"),
        Rejection.assignment_open,
    )
    assert_rejected(
        open_facts,
        Outcome(T(4), 1, "codex", "timeout", None),
        Rejection.stale_outcome,
    )


def test_l7_step_structure(P7, G, F3):
    initial = replace(
        F3,
        steps=(StepFact(1, "coder", (1,), False),),
        outcomes=(OutcomeFact(1, "codex", "crash", None),),
    )
    assert fold(P7) == initial

    retry = Assigned(T(3), 2, 1, "coder", "codex")
    retry_facts = replace(
        initial,
        last_at=T(3),
        next_assignment=3,
        open_assignment=OpenAssignment(2, 1, "coder", "codex"),
        steps=(StepFact(1, "coder", (1, 2), False),),
    )
    assert apply(fold(P7), retry) == Accepted(retry_facts)

    advance = Assigned(T(3), 2, 2, "reviewer", "gemini")
    advanced_facts = replace(
        initial,
        last_at=T(3),
        next_assignment=3,
        open_assignment=OpenAssignment(2, 2, "reviewer", "gemini"),
        current_step=2,
        steps=(
            StepFact(1, "coder", (1,), False),
            StepFact(2, "reviewer", (2,), False),
        ),
    )
    advanced = apply(fold(P7), advance)
    assert advanced == Accepted(advanced_facts)

    assert_rejected(
        fold(P7),
        Assigned(T(3), 2, 1, "reviewer", "gemini"),
        Rejection.step_role,
    )
    assert_rejected(
        fold(P7),
        Assigned(T(3), 2, 3, "reviewer", "gemini"),
        Rejection.step_sequence,
    )

    closed = apply(
        advanced.facts, Outcome(T(4), 2, "gemini", "timeout", None)
    )
    assert closed == Accepted(replace(
        advanced_facts,
        last_at=T(4),
        open_assignment=None,
        outcomes=(
            OutcomeFact(1, "codex", "crash", None),
            OutcomeFact(2, "gemini", "timeout", None),
        ),
    ))
    for step in (1, 4):
        assert_rejected(
            closed.facts,
            Assigned(T(5), 3, step, "coder", "codex"),
            Rejection.step_sequence,
        )

    completed = fold(G[:3])
    assert completed == F3
    assert_rejected(completed, retry, Rejection.step_completed)


def test_l8_outcome_binding(G, F4, FG):
    assert fold(G[:4]) == F4
    assert apply(
        fold(G[:4]), Outcome(T(4), 2, "gemini", "ok", "GO")
    ) == Accepted(FG)

    changes = replace(
        FG,
        outcomes=(
            OutcomeFact(1, "codex", "ok", None),
            OutcomeFact(2, "gemini", "ok", "CHANGES"),
        ),
        verdicts=(VerdictFact(2, 2, "gemini", "CHANGES"),),
    )
    assert apply(
        fold(G[:4]), Outcome(T(4), 2, "gemini", "ok", "CHANGES")
    ) == Accepted(changes)

    timeout = replace(
        FG,
        steps=(
            StepFact(1, "coder", (1,), True),
            StepFact(2, "reviewer", (2,), False),
        ),
        outcomes=(
            OutcomeFact(1, "codex", "ok", None),
            OutcomeFact(2, "gemini", "timeout", None),
        ),
        verdicts=(),
    )
    assert apply(
        fold(G[:4]), Outcome(T(4), 2, "gemini", "timeout", None)
    ) == Accepted(timeout)

    cases = (
        (4, Outcome(T(4), 2, "claude", "ok", "GO"), Rejection.provider_mismatch),
        (4, Outcome(T(4), 2, "gemini", "ok", None), Rejection.missing_verdict),
        (4, Outcome(T(4), 2, "gemini", "timeout", "GO"), Rejection.unexpected_verdict),
        (4, Outcome(T(4), 9, "gemini", "ok", "GO"), Rejection.unknown_assignment),
        (2, Outcome(T(2), 1, "codex", "ok", "GO"), Rejection.unexpected_verdict),
    )
    for length, event, reason in cases:
        assert_rejected(fold(G[:length]), event, reason)


def test_l9_startup_time_and_precedence(G, P6, F1, FG, FP6):
    empty_expected = Facts(
        started=False,
        increment=None,
        config_digest=None,
        last_at=None,
        next_assignment=1,
        open_assignment=None,
        current_step=0,
        steps=(),
        outcomes=(),
        coders=(),
        verdicts=(),
    )
    assert EMPTY == empty_expected
    assert fold(()) == empty_expected
    assert apply(
        EMPTY, Started(T(0), "009a-demo", "a" * 64)
    ) == Accepted(F1)

    assert fold(G) == FG
    equal_time = Assigned(T(4), 3, 3, "coder", "codex")
    expected = replace(
        FG,
        next_assignment=4,
        open_assignment=OpenAssignment(3, 3, "coder", "codex"),
        current_step=3,
        steps=(
            StepFact(1, "coder", (1,), True),
            StepFact(2, "reviewer", (2,), True),
            StepFact(3, "coder", (3,), False),
        ),
    )
    assert apply(FG, equal_time) == Accepted(expected)

    open_facts = fold(P6[:4])
    assert open_facts == replace(
        FP6,
        last_at=T(3),
        open_assignment=OpenAssignment(2, 1, "coder", "codex"),
        outcomes=(OutcomeFact(1, "codex", "timeout", None),),
    )
    cases = (
        (
            (), EMPTY,
            Assigned(T(0).replace(tzinfo=None), 1, 1, "coder", "codex"),
            Rejection.malformed,
        ),
        (
            (), EMPTY,
            Assigned(T(0), 1, 1, "coder", "codex"),
            Rejection.not_started,
        ),
        (
            G, FG,
            Started(T(3), "009a-demo", "a" * 64),
            Rejection.already_started,
        ),
        (
            G, FG,
            Assigned(T(3), 3, 3, "coder", "codex"),
            Rejection.time_regression,
        ),
        (
            P6[:4], open_facts,
            Assigned(T(4), 2, 1, "reviewer", "x"),
            Rejection.assignment_open,
        ),
    )
    for log, facts, event, reason in cases:
        assert_rejected(facts, event, reason)
        before = tuple(asdict(record) for record in log)
        result = append(log, event)
        assert result == Rejected(reason, facts)
        assert result.reason is reason
        assert tuple(asdict(record) for record in log) == before


PRODUCTION_ALLOWLIST = frozenset((
    "__future__",
    "collections.abc",
    "dataclasses",
    "datetime",
    "enum",
    "hashlib",
    "json",
    "typing",
))


def import_findings(source):
    findings = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in PRODUCTION_ALLOWLIST:
                    findings.append((node.lineno, alias.name))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 1:
                continue
            if node.level or node.module not in PRODUCTION_ALLOWLIST:
                findings.append(
                    (node.lineno, "." * node.level + (node.module or ""))
                )
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "__import__"
        ):
            findings.append((node.lineno, "__import__"))
    return tuple(sorted(findings))


def test_l10_import_boundary():
    directory = Path(__file__).resolve().parents[1]
    production = tuple(sorted(directory.glob("*.py")))
    assert production
    assert directory / "ledger.py" in production
    for path in production:
        assert path.parent == directory
        assert import_findings(path.read_text(encoding="utf-8")) == (), path

    assert import_findings("import json") == ()
    for source, name in (
        ("import subprocess", "subprocess"),
        ("import os", "os"),
        ("import anthropic", "anthropic"),
        ("from theseus import coordinator", "theseus"),
        ('__import__("os")', "__import__"),
    ):
        assert import_findings(source) == ((1, name),)


def test_l11_strict_decoding(G, FG):
    for event in g_events():
        assert decode(encode(event)) == event
    assert fold(G) == FG

    replacements = (
        b"\xff",
        b"{",
        payload1[:-1] + b',"type":"Assigned"}',
        payload1.replace(b'"step":1', b'"step":1.0'),
        payload1.replace(b'"step":1', b'"step":true'),
        payload1.replace(b'"step":1', b'"step":NaN'),
        payload1.replace(
            b"2026-12-28T00:00:01.000000Z", b"2026-12-28T00:00:01Z"
        ),
        payload1.replace(b",", b", ", 1),
        payload1[:-1] + b',"x":1}',
        payload1.replace(b'"type":"Assigned"', b'"type":"Paused"'),
    )
    for payload in replacements:
        log = assert_intact((payload0, payload, payload2, payload3, payload4))
        assert decode(payload) is Rejection.malformed
        assert_fold_rejection(log, Rejection.malformed, 1)

    bad_step = payload1.replace(b'"step":1', b'"step":2')
    assert decode(bad_step) == Assigned(T(1), 1, 2, "coder", "codex")
    semantic_error = assert_intact(
        (payload0, bad_step, payload2, payload3, payload4)
    )
    assert_fold_rejection(semantic_error, Rejection.step_sequence, 1)

    damaged = edit_payload_byte(semantic_error, 4)
    with pytest.raises(IntegrityError) as caught:
        fold(damaged)
    assert_integrity_error(caught.value, "digest", 4)


def A(x):
    return (
        b'{"assignment":' + x
        + b',"at":"2026-12-28T00:00:01.000000Z","provider":"codex",'
        b'"role":"coder","step":1,"type":"Assigned"}'
    )


def S(x):
    return (
        b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z",'
        b'"provider":"codex","role":"coder","step":'
        + x + b',"type":"Assigned"}'
    )


def O(x):
    return (
        b'{"assignment":' + x
        + b',"at":"2026-12-28T00:00:01.000000Z","exit_class":"ok",'
        b'"provider":"codex","type":"Outcome","verdict":null}'
    )


def assert_malformed_domain_case(facts, event, prefix, payload):
    log = assert_intact(prefix + (payload,))
    assert_rejected(facts, event, Rejection.malformed)
    with pytest.raises(MalformedEvent):
        encode(event)
    assert decode(payload) is Rejection.malformed
    assert_fold_rejection(log, Rejection.malformed, len(prefix))


def test_l12_canonical_encoding_domain(F1):
    start = Started(T(0), "009a-demo", "a" * 64)
    assert apply(EMPTY, start) == Accepted(F1)
    assert encode(start) == payload0
    assert decode(payload0) == start
    assert fold(assert_intact((payload0,))) == F1

    surrogate_provider = (
        b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z",'
        b'"provider":"\\ud800","role":"coder","step":1,"type":"Assigned"}'
    )
    assert_malformed_domain_case(
        F1,
        Assigned(T(1), 1, 1, "coder", "\ud800"),
        (payload0,),
        surrogate_provider,
    )

    surrogate_increment = (
        b'{"at":"2026-12-28T00:00:00.000000Z","config_digest":"'
        + b"a" * 64
        + b'","increment":"\\ud800","type":"Started"}'
    )
    assert_malformed_domain_case(
        EMPTY,
        Started(T(0), "\ud800", "a" * 64),
        (),
        surrogate_increment,
    )

    maximum_cases = (
        (
            Assigned(T(1), 2147483647, 1, "coder", "codex"),
            A(b"2147483647"),
            Rejection.assignment_sequence,
        ),
        (
            Assigned(T(1), 1, 2147483647, "coder", "codex"),
            S(b"2147483647"),
            Rejection.step_sequence,
        ),
        (
            Outcome(T(1), 2147483647, "codex", "ok", None),
            O(b"2147483647"),
            Rejection.unknown_assignment,
        ),
    )
    for event, payload, reason in maximum_cases:
        log = assert_intact((payload0, payload))
        assert encode(event) == payload
        assert decode(payload) == event
        assert_rejected(F1, event, reason)
        assert_fold_rejection(log, reason, 1)

    above_bound_cases = (
        (
            Assigned(T(1), 2147483648, 1, "coder", "codex"),
            A(b"2147483648"),
        ),
        (
            Assigned(T(1), 1, 2147483648, "coder", "codex"),
            S(b"2147483648"),
        ),
        (
            Outcome(T(1), 2147483648, "codex", "ok", None),
            O(b"2147483648"),
        ),
    )
    for event, payload in above_bound_cases:
        assert_malformed_domain_case(F1, event, (payload0,), payload)

    oversized_event = Assigned(T(1), 1, 10**5000, "coder", "codex")
    oversized_payload = S(b"1" + b"0" * 5000)
    assert_malformed_domain_case(
        F1, oversized_event, (payload0,), oversized_payload
    )


def test_l13_s1_canonical_non_ascii_utf8(F1):
    event = Assigned(T(1), 1, 1, "coder", "é")
    canonical = (
        b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z",'
        b'"provider":"\xc3\xa9","role":"coder","step":1,"type":"Assigned"}'
    )
    escaped = (
        b'{"assignment":1,"at":"2026-12-28T00:00:01.000000Z",'
        b'"provider":"\\u00e9","role":"coder","step":1,"type":"Assigned"}'
    )
    expected = Facts(
        started=True,
        increment="009a-demo",
        config_digest="a" * 64,
        last_at=T(1),
        next_assignment=2,
        open_assignment=OpenAssignment(1, 1, "coder", "é"),
        current_step=1,
        steps=(StepFact(1, "coder", (1,), False),),
        outcomes=(),
        coders=("é",),
        verdicts=(),
    )

    assert apply(F1, event) == Accepted(expected)
    assert encode(event) == canonical
    assert decode(canonical) == event
    assert fold(assert_intact((payload0, canonical))) == expected

    escaped_log = assert_intact((payload0, escaped))
    assert decode(escaped) is Rejection.malformed
    assert_fold_rejection(escaped_log, Rejection.malformed, 1)
