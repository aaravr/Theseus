"""Acceptance tests P1-P12 for 009b, the deterministic execution policy.

Written before the implementation. Static review only: no agent runs them.

Fixtures are ledger projections built as literals by ``projection``, except
P9, which uses a separately named synthetic boundary state. No test calls
the ledger's fold, append, apply or codec.
"""

import ast
from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timezone
from pathlib import Path

import pytest

import drafts.assurance.ledger.ledger as ledger
from drafts.assurance.policy.policy import (
    LEDGER_MAX,
    REPAIR_LIMIT,
    BlockReason,
    Blocked,
    Done,
    Evaluation,
    FailoverGrant,
    Launch,
    PauseRequested,
    PolicyConfig,
    Rejected,
    RejectReason,
    Resumed,
    Role,
    Wait,
    WaitReason,
    decide,
    evaluate,
)

AT = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
DIGEST = "a" * 64
CONFIG = PolicyConfig(2, 3)
VERDICTS = ("GO", "CHANGES")

CODER = Role.coder
REVIEWER = Role.reviewer
PAUSE = (PauseRequested(),)
PAUSE_RESUME = (PauseRequested(), Resumed())


class _Int(int):
    pass


class _Pause(PauseRequested):
    pass


# --- Fixtures -------------------------------------------------------------


def _result(result):
    """Map a literal history result to (exit_class, verdict)."""
    if result in VERDICTS:
        return "ok", result
    return result, None


def _closes(role, exit_class, verdict):
    return (role == "coder" and exit_class == "ok") or verdict is not None


def projection(*steps, providers=("p1",)):
    """Ledger projection of a literal history, field for field.

    Each step is ``(role, result, ...)``. A result is an exit class, a
    reviewer verdict ("GO" or "CHANGES", meaning exit class "ok"), or
    ``None`` for the final, still open assignment. Assignments are numbered
    in order and providers cycle through ``providers``.
    """
    number, opened = 0, None
    step_facts, outcomes, verdicts, coders = [], [], [], []
    for index, (role, *results) in enumerate(steps, start=1):
        assignments, completed = [], False
        for result in results:
            number += 1
            provider = providers[(number - 1) % len(providers)]
            assignments.append(number)
            if role == "coder" and provider not in coders:
                coders.append(provider)
            if result is None:
                opened = ledger.OpenAssignment(number, index, role, provider)
                continue
            exit_class, verdict = _result(result)
            outcomes.append(ledger.OutcomeFact(number, provider, exit_class, verdict))
            if verdict is not None:
                verdicts.append(ledger.VerdictFact(index, number, provider, verdict))
            completed = _closes(role, exit_class, verdict)
        step_facts.append(ledger.StepFact(index, role, tuple(assignments), completed))
    return ledger.Facts(
        started=True, increment="009b-acceptance", config_digest=DIGEST,
        last_at=AT, next_assignment=number + 1, open_assignment=opened,
        current_step=len(steps), steps=tuple(step_facts),
        outcomes=tuple(outcomes), coders=tuple(coders), verdicts=tuple(verdicts),
    )


def synthetic_capacity_state(next_assignment):
    """Synthetic boundary state for P9 only.

    A completed coder step 1 whose ``next_assignment`` is overridden
    without materialising the preceding history.
    """
    return replace(projection(("coder", "ok")), next_assignment=next_assignment)


def counts(evaluation):
    return (
        evaluation.repair_used, evaluation.failover_used,
        evaluation.attempts_in_step,
    )


def assert_rejected(controls, reason, index, config=CONFIG):
    expected = Rejected(reason, index)
    assert evaluate(projection(), controls, config) == expected
    assert decide(projection(), controls, config) == expected


REVIEWED = (("coder", "ok"), ("reviewer", "CHANGES"))
TWO_CHANGES = REVIEWED + REVIEWED
THREE_FAILOVERS = ("coder", "quota", "auth", "quota")


# --- P1 lifecycle ---------------------------------------------------------


def test_p1_lifecycle():
    sequence = [
        decide(ledger.EMPTY, (), CONFIG),
        decide(projection(), (), CONFIG),
        decide(projection(("coder", "ok")), (), CONFIG),
        decide(projection(("coder", "ok"), ("reviewer", "GO")), (), CONFIG),
    ]
    assert sequence == [
        Wait(WaitReason.not_started),
        Launch(CODER, 1),
        Launch(REVIEWER, 2),
        Done(),
    ]


# --- P2 repair ------------------------------------------------------------


def test_p2_repair_within_limit():
    facts = projection(*REVIEWED)
    assert decide(facts, (), CONFIG) == Launch(CODER, 3)
    assert evaluate(facts, (), CONFIG).repair_used == 1
    assert decide(projection(("coder", "semantic_failure")), (), CONFIG) == (
        Launch(CODER, 2)
    )
    assert REPAIR_LIMIT == 2


@pytest.mark.parametrize("steps", [
    TWO_CHANGES,
    (("coder", "semantic_failure"),) + REVIEWED,
    REVIEWED + (("coder", "semantic_failure"),),
    TWO_CHANGES + (("coder", "ok"), ("reviewer", "GO")),
])
def test_p2_repair_exhausted(steps):
    assert decide(projection(*steps), (), CONFIG) == (
        Blocked(BlockReason.repair_exhausted)
    )


# --- P3 attempts ----------------------------------------------------------


def test_p3_attempts_within_bound():
    assert decide(projection(("coder", "timeout")), (), CONFIG) == Launch(CODER, 1)
    approved = projection(("coder", "timeout", "ok"), ("reviewer", "GO"))
    assert decide(approved, (), CONFIG) == Done()
    later = evaluate(projection(("coder", "timeout", "ok"), ("reviewer", None)), (), CONFIG)
    assert (later.attempts_in_step, later.max_step_attempts) == (0, 1)


def test_p3_attempts_exhausted():
    exhausted = Blocked(BlockReason.attempt_exhausted)
    assert decide(projection(("coder", "timeout", "crash")), (), CONFIG) == exhausted
    assert decide(projection(("coder", "timeout")), (), PolicyConfig(1, 3)) == exhausted
    historical = projection(("coder", "timeout", "timeout", "ok"), ("reviewer", "GO"))
    assert decide(historical, (), CONFIG) == exhausted


# --- P4 failover ----------------------------------------------------------


def test_p4_failover_charges_only_failover():
    facts = projection(("coder", "quota"))
    assert decide(facts, (), CONFIG) == Launch(CODER, 1)
    assert counts(evaluate(facts, (), CONFIG)) == (0, 1, 0)


def test_p4_grants_release_failover_hold():
    three = projection(THREE_FAILOVERS)
    four = projection(THREE_FAILOVERS + ("quota",))
    one, two = (FailoverGrant(1),), (FailoverGrant(1), FailoverGrant(1))
    assert decide(three, one, CONFIG) == Launch(CODER, 1)
    assert decide(four, one, CONFIG) == Wait(WaitReason.failover_exhausted)
    assert decide(four, two, CONFIG) == Launch(CODER, 1)
    wide = evaluate(projection(), (FailoverGrant(5),), PolicyConfig(2, 5))
    assert type(wide) is Evaluation and wide.failover_limit == 10


@pytest.mark.parametrize("controls", [(), PAUSE_RESUME])
def test_p4_failover_exhausted(controls):
    assert decide(projection(THREE_FAILOVERS), controls, CONFIG) == (
        Wait(WaitReason.failover_exhausted)
    )


# --- P5 pause -------------------------------------------------------------

PAUSE_STATES = [
    (ledger.EMPTY, Wait(WaitReason.not_started)),
    (projection(), Launch(CODER, 1)),
    (projection(("coder", None)), Wait(WaitReason.outcome_pending)),
    (projection(("coder", "timeout")), Launch(CODER, 1)),
    (projection(("coder", "ok"), ("reviewer", "GO")), Done()),
    (projection(*TWO_CHANGES), Blocked(BlockReason.repair_exhausted)),
    (projection(THREE_FAILOVERS), Wait(WaitReason.failover_exhausted)),
]


@pytest.mark.parametrize(("facts", "unpaused"), PAUSE_STATES)
def test_p5_pause_and_resume(facts, unpaused):
    assert decide(facts, PAUSE, CONFIG) == Wait(WaitReason.z0_pause)
    assert decide(facts, PAUSE_RESUME, CONFIG) == unpaused
    assert decide(facts, (), CONFIG) == unpaused


@pytest.mark.parametrize(("facts", "unpaused"), PAUSE_STATES)
def test_p5_pause_leaves_counts_unchanged(facts, unpaused):
    paused = evaluate(facts, PAUSE, CONFIG)
    assert paused.paused is True
    assert replace(paused, paused=False) == evaluate(facts, (), CONFIG)


# --- P6 controls ----------------------------------------------------------


def test_p6_valid_control_sequence():
    controls = (PauseRequested(), Resumed(), PauseRequested())
    assert evaluate(projection(), controls, CONFIG).paused is True
    assert decide(projection(), controls, CONFIG) == Wait(WaitReason.z0_pause)


@pytest.mark.parametrize(("controls", "reason", "index"), [
    ((Resumed(),), RejectReason.not_paused, 0),
    ((PauseRequested(), PauseRequested()), RejectReason.already_paused, 1),
    ((FailoverGrant(0),), RejectReason.invalid_grant, 0),
    ((FailoverGrant(4),), RejectReason.invalid_grant, 0),
    ((FailoverGrant(True),), RejectReason.invalid_grant, 0),
    ((FailoverGrant(1.0),), RejectReason.invalid_grant, 0),
    ((FailoverGrant(_Int(1)),), RejectReason.invalid_grant, 0),
    ((object(),), RejectReason.unknown_control, 0),
    ((_Pause(),), RejectReason.unknown_control, 0),
    ((PauseRequested(), Resumed(), Resumed(), object()), RejectReason.not_paused, 2),
])
def test_p6_rejected_controls(controls, reason, index):
    assert_rejected(controls, reason, index)


# --- P7 overlap -----------------------------------------------------------

THREE_QUOTA = ("coder", "quota", "quota", "quota")
OVERLAPS = [
    (projection(THREE_QUOTA + (None,)), (), Wait(WaitReason.outcome_pending)),
    (projection(THREE_QUOTA), (FailoverGrant(1),), Launch(CODER, 1)),
    (
        projection(*TWO_CHANGES, ("coder", None)), (),
        Blocked(BlockReason.repair_exhausted),
    ),
    (projection(THREE_QUOTA + ("ok",), ("reviewer", "GO")), (), Done()),
    (
        projection(THREE_QUOTA + ("ok",), ("reviewer", "GO")),
        (FailoverGrant(1),), Done(),
    ),
]


@pytest.mark.parametrize(("facts", "controls", "expected"), OVERLAPS)
def test_p7_overlapping_conditions(facts, controls, expected):
    assert decide(facts, controls, CONFIG) == expected
    assert decide(facts, controls + PAUSE, CONFIG) == Wait(WaitReason.z0_pause)
    assert decide(facts, controls + PAUSE_RESUME, CONFIG) == expected


# --- P8 counts ------------------------------------------------------------

DELTAS = [
    ("coder", "ok", (0, 0, 0)),
    ("coder", "semantic_failure", (1, 0, 0)),
    ("coder", "quota", (0, 1, 0)),
    ("coder", "auth", (0, 1, 0)),
    ("coder", "timeout", (0, 0, 1)),
    ("coder", "crash", (0, 0, 1)),
    ("reviewer", "GO", (0, 0, 0)),
    ("reviewer", "CHANGES", (1, 0, 0)),
    ("reviewer", "semantic_failure", (0, 0, 1)),
    ("reviewer", "quota", (0, 1, 0)),
    ("reviewer", "auth", (0, 1, 0)),
    ("reviewer", "timeout", (0, 0, 1)),
    ("reviewer", "crash", (0, 0, 1)),
]


def _before_after(role, result):
    prefix = () if role == "coder" else (("coder", "ok"),)
    return (
        projection(*prefix, (role, None)),
        projection(*prefix, (role, result)),
    )


@pytest.mark.parametrize(("role", "result", "delta"), DELTAS)
def test_p8_outcome_deltas(role, result, delta):
    before, after = _before_after(role, result)
    old = counts(evaluate(before, (), CONFIG))
    new = counts(evaluate(after, (), CONFIG))
    changed = tuple(n - o for n, o in zip(new, old))
    assert changed == delta
    assert sum(1 for change in changed if change) <= 1


def test_p8_counts_survive_step_provider_and_pause():
    steps = (("coder", "quota", "ok"), ("reviewer", "CHANGES"), ("coder", None))
    expected = (1, 1, 0)
    assert counts(evaluate(projection(*steps), (), CONFIG)) == expected
    changed = projection(*steps, providers=("p1", "p2"))
    assert counts(evaluate(changed, (), CONFIG)) == expected
    assert counts(evaluate(projection(*steps), PAUSE_RESUME, CONFIG)) == expected


# --- P9 capacity (synthetic boundary state) -------------------------------


def test_p9_capacity_boundary():
    assert LEDGER_MAX == 2147483647
    below = synthetic_capacity_state(2147483647)
    above = synthetic_capacity_state(2147483648)
    assert decide(below, (), CONFIG) == Launch(REVIEWER, 2)
    assert decide(above, (), CONFIG) == Blocked(BlockReason.capacity_exhausted)


# --- P10 config -----------------------------------------------------------


def test_p10_config_accepts_bounds_and_is_frozen():
    for low, high in ((1, 1), (100, 100)):
        config = PolicyConfig(low, high)
        assert (config.attempt_bound, config.failover_bound) == (low, high)
    with pytest.raises(FrozenInstanceError):
        PolicyConfig(1, 1).attempt_bound = 2


@pytest.mark.parametrize("bad", [0, 101, True, 2.0, _Int(1)])
def test_p10_config_rejects_values(bad):
    with pytest.raises(ValueError):
        PolicyConfig(bad, 1)
    with pytest.raises(ValueError):
        PolicyConfig(1, bad)


# --- P11 imports ----------------------------------------------------------

PRODUCTION_ALLOWLIST = frozenset((
    "__future__",
    "dataclasses",
    "enum",
    "typing",
    "collections.abc",
    "drafts.assurance.ledger.ledger",
))


def import_findings(source):
    findings = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            findings += [
                (node.lineno, alias.name) for alias in node.names
                if alias.name not in PRODUCTION_ALLOWLIST
            ]
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module not in PRODUCTION_ALLOWLIST:
                findings.append((node.lineno, "." * node.level + (node.module or "")))
        elif (
            isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "__import__"
        ):
            findings.append((node.lineno, "__import__"))
    return tuple(sorted(findings))


def test_p11_production_imports_are_allowlisted():
    sources = sorted(Path(__file__).resolve().parents[1].glob("*.py"))
    assert sources
    for path in sources:
        text = path.read_text(encoding="utf-8")
        assert text.strip()
        assert import_findings(text) == ()
    assert import_findings("import dataclasses\n") == ()


@pytest.mark.parametrize("source", [
    "import subprocess\n",
    "import os\n",
    "from drafts.assurance.routing import x\n",
    "import anthropic\n",
    "from theseus import coordinator\n",
    '__import__("os")\n',
])
def test_p11_forbidden_imports_are_flagged(source):
    assert import_findings(source) != ()


# --- P12 determinism ------------------------------------------------------


def test_p12_same_inputs_same_result_and_no_mutation():
    facts = projection(*REVIEWED)
    controls = (FailoverGrant(1),)
    expected = Evaluation(
        paused=False, repair_used=1, failover_used=0, failover_limit=4,
        attempts_in_step=0, max_step_attempts=0,
    )
    assert decide(facts, controls, CONFIG) == Launch(CODER, 3)
    assert decide(facts, controls, CONFIG) == Launch(CODER, 3)
    assert evaluate(facts, controls, CONFIG) == expected
    assert evaluate(facts, controls, CONFIG) == expected
    assert facts == projection(*REVIEWED)
    assert controls == (FailoverGrant(1),)
    assert CONFIG == PolicyConfig(2, 3)


def test_p12_provider_independence_and_contrast():
    steps = (("coder", "quota", "ok"), ("reviewer", "CHANGES"), ("coder", "timeout"))
    original = projection(*steps, providers=("p1", "p2"))
    renamed = projection(*steps, providers=("q9", "r8"))
    assert decide(original, (), CONFIG) == Launch(CODER, 3)
    assert decide(renamed, (), CONFIG) == Launch(CODER, 3)
    assert decide(projection(("coder", "ok")), (), CONFIG) == Launch(REVIEWER, 2)
    assert decide(projection(("coder", "timeout")), (), CONFIG) == Launch(CODER, 1)


# --- P13 controls container (009-R2, PO-1) --------------------------------


class _HostileControls(tuple):
    """A tuple subclass that hides a pause and records any read."""

    read = False

    def __iter__(self):
        type(self).read = True
        return iter(())

    def __len__(self):
        type(self).read = True
        return 0

    def __getitem__(self, index):
        type(self).read = True
        raise IndexError(index)


def test_p13_exact_tuple_pause_holds_at_the_policy_boundary():
    facts = projection()
    controls = (PauseRequested(),)
    for _ in range(2):
        assert decide(facts, controls, CONFIG) == Wait(WaitReason.z0_pause)
        assert evaluate(facts, controls, CONFIG).paused is True


@pytest.mark.parametrize("function", [evaluate, decide])
def test_p13_unstable_controls_raise_before_reading(function):
    facts = projection()
    generator = (control for control in (PauseRequested(),))
    iterator = iter((PauseRequested(),))
    for controls in (generator, iterator, [PauseRequested()]):
        with pytest.raises(TypeError):
            function(facts, controls, CONFIG)
    assert next(generator) == PauseRequested()
    assert next(iterator) == PauseRequested()
    _HostileControls.read = False
    hostile = _HostileControls((PauseRequested(),))
    with pytest.raises(TypeError):
        function(facts, hostile, CONFIG)
    assert _HostileControls.read is False
