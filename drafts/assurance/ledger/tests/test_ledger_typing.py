"""Exact event classes remain mandatory at the validation boundary."""

from datetime import datetime, timezone

import pytest

from drafts.assurance.ledger.ledger import (
    EMPTY,
    Accepted,
    Assigned,
    Facts,
    MalformedEvent,
    OpenAssignment,
    Outcome,
    OutcomeFact,
    Rejected,
    Rejection,
    Started,
    StepFact,
    apply,
    encode,
)


class DerivedStarted(Started):
    pass


class DerivedAssigned(Assigned):
    pass


class DerivedOutcome(Outcome):
    pass


AT = datetime(2026, 12, 28, tzinfo=timezone.utc)
DIGEST = "a" * 64
STARTED = Facts(
    started=True, increment="demo", config_digest=DIGEST, last_at=AT,
)
ASSIGNED = Facts(
    started=True, increment="demo", config_digest=DIGEST, last_at=AT,
    next_assignment=2,
    open_assignment=OpenAssignment(1, 1, "coder", "codex"),
    current_step=1,
    steps=(StepFact(1, "coder", (1,), False),),
    coders=("codex",),
)
CLOSED = Facts(
    started=True, increment="demo", config_digest=DIGEST, last_at=AT,
    next_assignment=2,
    current_step=1,
    steps=(StepFact(1, "coder", (1,), True),),
    outcomes=(OutcomeFact(1, "codex", "ok", None),),
    coders=("codex",),
)


@pytest.mark.parametrize(
    ("facts", "event", "derived", "expected"),
    (
        (
            EMPTY,
            Started(AT, "demo", DIGEST),
            DerivedStarted(AT, "demo", DIGEST),
            STARTED,
        ),
        (
            STARTED,
            Assigned(AT, 1, 1, "coder", "codex"),
            DerivedAssigned(AT, 1, 1, "coder", "codex"),
            ASSIGNED,
        ),
        (
            ASSIGNED,
            Outcome(AT, 1, "codex", "ok", None),
            DerivedOutcome(AT, 1, "codex", "ok", None),
            CLOSED,
        ),
    ),
)
def test_exact_event_classes(
    facts: Facts, event: object, derived: object, expected: Facts,
) -> None:
    assert apply(facts, event) == Accepted(expected)
    assert type(encode(event)) is bytes

    result = apply(facts, derived)
    assert result == Rejected(Rejection.malformed, facts)
    assert result.facts is facts
    with pytest.raises(MalformedEvent):
        encode(derived)
