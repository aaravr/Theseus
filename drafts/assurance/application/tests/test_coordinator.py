"""Acceptance tests C1-C8 for 009d, the next-step use case.

Written before the implementation. Static review only: no agent runs them.

Logs are built from literal events through the accepted ledger's public
``append``, which applies the ledger's digest rule. Expected results are
literals. Provider names are configuration data only.
"""

import ast
from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

import drafts.assurance.ledger.ledger as ledger
import drafts.assurance.policy.policy as policy
import drafts.assurance.routing.routing as routing
from drafts.assurance.application.coordinator import (
    CoordinatorConfig,
    Hold,
    Proposed,
    next_step,
)

T = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
HOUR = timedelta(hours=1)
DIGEST = "b" * 64
ROSTER = ("alpha", "beta", "gamma")
POLICY = policy.PolicyConfig(2, 3)
ROUTING = routing.RoutingConfig(ROSTER, HOUR)
CONFIG = CoordinatorConfig(POLICY, ROUTING)
BAD_HISTORY = (object(),)

START = ledger.Started(T, "009d-acceptance", DIGEST)


def assigned(number, step, role, provider):
    return ledger.Assigned(T, number, step, role, provider)


def outcome(number, provider, exit_class, verdict=None):
    return ledger.Outcome(T, number, provider, exit_class, verdict)


def log_of(*events):
    """An exact-tuple ledger log of literal events, via ledger.append."""
    log = ()
    for event in events:
        result = ledger.append(log, event)
        assert type(result) is tuple
        log = result[0]
    return log


def step(log, controls=(), history=(), config=CONFIG, now=T):
    return next_step(log, controls, history, config, now)


def proposal(at, number, step_number, role, provider):
    return Proposed(ledger.Assigned(at, number, step_number, role, provider))


CODED = (START, assigned(1, 1, "coder", "alpha"), outcome(1, "alpha", "ok"))
APPROVED = CODED + (
    assigned(2, 2, "reviewer", "beta"), outcome(2, "beta", "ok", "GO"),
)


# --- C1 lifecycle ---------------------------------------------------------


def test_c1_lifecycle():
    sequence = [
        step(()),
        step(log_of(START)),
        step(log_of(*CODED)),
        step(log_of(*APPROVED)),
    ]
    assert sequence == [
        Hold(policy.Wait(policy.WaitReason.not_started)),
        proposal(T, 1, 1, "coder", "alpha"),
        proposal(T, 2, 2, "reviewer", "beta"),
        Hold(policy.Done()),
    ]


# --- C2 author exclusion end to end ---------------------------------------


def test_c2_reviewer_excludes_every_former_coder():
    log = log_of(
        START,
        assigned(1, 1, "coder", "alpha"), outcome(1, "alpha", "quota"),
        assigned(2, 1, "coder", "beta"), outcome(2, "beta", "ok"),
    )
    assert step(log) == proposal(T, 3, 2, "reviewer", "gamma")


def test_c2_no_eligible_reviewer_waits_never_self_reviews():
    log = log_of(
        START,
        assigned(1, 1, "coder", "alpha"), outcome(1, "alpha", "quota"),
        assigned(2, 1, "coder", "beta"), outcome(2, "beta", "quota"),
        assigned(3, 1, "coder", "gamma"), outcome(3, "gamma", "ok"),
    )
    result = step(log)
    assert result == Hold(routing.Wait(routing.WaitReason.no_eligible_provider))
    assert type(result) is not Proposed


# --- C3 holds pass through ------------------------------------------------

TWO_CHANGES = CODED + (
    assigned(2, 2, "reviewer", "beta"), outcome(2, "beta", "ok", "CHANGES"),
    assigned(3, 3, "coder", "alpha"), outcome(3, "alpha", "ok"),
    assigned(4, 4, "reviewer", "beta"), outcome(4, "beta", "ok", "CHANGES"),
)
THREE_FAILOVERS = (
    START,
    assigned(1, 1, "coder", "alpha"), outcome(1, "alpha", "quota"),
    assigned(2, 1, "coder", "alpha"), outcome(2, "alpha", "quota"),
    assigned(3, 1, "coder", "alpha"), outcome(3, "alpha", "quota"),
)
TWO_TIMEOUTS = (
    START,
    assigned(1, 1, "coder", "alpha"), outcome(1, "alpha", "timeout"),
    assigned(2, 1, "coder", "alpha"), outcome(2, "alpha", "timeout"),
)

POLICY_HOLDS = [
    ((), (), policy.Wait(policy.WaitReason.not_started)),
    ((START,), (policy.PauseRequested(),), policy.Wait(policy.WaitReason.z0_pause)),
    (
        (START, assigned(1, 1, "coder", "alpha")), (),
        policy.Wait(policy.WaitReason.outcome_pending),
    ),
    (THREE_FAILOVERS, (), policy.Wait(policy.WaitReason.failover_exhausted)),
    (TWO_CHANGES, (), policy.Blocked(policy.BlockReason.repair_exhausted)),
    (TWO_TIMEOUTS, (), policy.Blocked(policy.BlockReason.attempt_exhausted)),
    (APPROVED, (), policy.Done()),
    ((START,), (policy.Resumed(),), policy.Rejected(policy.RejectReason.not_paused, 0)),
]


@pytest.mark.parametrize(("events", "controls", "held"), POLICY_HOLDS)
def test_c3_policy_holds_pass_through_without_routing(events, controls, held):
    result = step(log_of(*events), controls=controls, history=BAD_HISTORY)
    assert result == Hold(held)


def test_c3_routing_rejection_under_launch():
    assert step(log_of(START), history=BAD_HISTORY) == Hold(
        routing.Rejected(routing.RejectReason.unknown_control, 0)
    )


# --- C4 role conversion ---------------------------------------------------


def test_c4_reviewer_launch_routes_and_records_reviewer():
    result = step(log_of(*CODED))
    assert type(result) is Proposed
    assert result.event.role == "reviewer"
    assert result == proposal(T, 2, 2, "reviewer", "beta")


def _role_calls(source):
    count = 0
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
            count += name == "Role"
    return count


def test_c4_single_role_conversion():
    source = (MODULE_DIR / "coordinator.py").read_text(encoding="utf-8")
    assert _role_calls(source) == 1
    assert _role_calls("a = Role(x)\nb = routing.Role(y)\n") == 2


# --- C5 boundary types ----------------------------------------------------


class _PolicyConfig(policy.PolicyConfig):
    pass


class _RoutingConfig(routing.RoutingConfig):
    pass


class _CoordinatorConfig(CoordinatorConfig):
    pass


def test_c5_exact_inputs_accepted_and_config_frozen():
    assert step(log_of(START)) == proposal(T, 1, 1, "coder", "alpha")
    assert (CONFIG.policy, CONFIG.routing) == (POLICY, ROUTING)
    with pytest.raises(FrozenInstanceError):
        CONFIG.policy = policy.PolicyConfig(1, 1)


@pytest.mark.parametrize("log", [
    list(log_of(START)),
    (record for record in log_of(START)),
])
def test_c5_unstable_log_raises(log):
    with pytest.raises(TypeError):
        step(log)


@pytest.mark.parametrize(("policy_config", "routing_config"), [
    (_PolicyConfig(2, 3), ROUTING),
    (POLICY, _RoutingConfig(ROSTER, HOUR)),
])
def test_c5_config_subclasses_refused_at_construction(policy_config, routing_config):
    with pytest.raises(TypeError):
        CoordinatorConfig(policy_config, routing_config)


@pytest.mark.parametrize("config", [_CoordinatorConfig(POLICY, ROUTING), POLICY])
def test_c5_wrong_config_type_raises(config):
    with pytest.raises(TypeError):
        step(log_of(START), config=config)


class _HostileControls(tuple):
    """A tuple subclass that hides a pause and records any read."""

    read = False

    def __iter__(self):
        type(self).read = True
        return iter(())

    def __len__(self):
        type(self).read = True
        return 0


def test_c5_unstable_controls_cannot_hide_a_pause():
    log = log_of(START)
    paused = Hold(policy.Wait(policy.WaitReason.z0_pause))
    assert step(log, controls=(policy.PauseRequested(),)) == paused
    generator = (control for control in (policy.PauseRequested(),))
    iterator = iter((policy.PauseRequested(),))
    for controls in (generator, iterator, [policy.PauseRequested()]):
        with pytest.raises(TypeError):
            step(log, controls=controls)
    assert next(generator) == policy.PauseRequested()
    assert next(iterator) == policy.PauseRequested()
    hostile = _HostileControls((policy.PauseRequested(),))
    with pytest.raises(TypeError):
        step(log, controls=hostile)
    assert _HostileControls.read is False


def test_c5_integrity_broken_log_raises():
    log = log_of(START, assigned(1, 1, "coder", "alpha"))
    broken = (log[0], replace(log[1], payload=log[1].payload + b" "))
    with pytest.raises(ledger.IntegrityError):
        step(broken)


# --- C6 cooldown ----------------------------------------------------------


def test_c6_cooldown_through_composition():
    history = (routing.CooldownStarted("alpha", T),)
    assert step(log_of(START), history=history) == proposal(T, 1, 1, "coder", "beta")
    later = T + HOUR
    assert step(log_of(START), history=history, now=later) == (
        proposal(later, 1, 1, "coder", "alpha")
    )


@pytest.mark.parametrize("now", [T, T + 2 * HOUR])
def test_c6_quarantine_is_permanent(now):
    history = (routing.Quarantined("alpha", T, "z0"),)
    assert step(log_of(START), history=history, now=now) == (
        proposal(now, 1, 1, "coder", "beta")
    )


# --- C7 imports -----------------------------------------------------------

MODULE_DIR = Path(__file__).resolve().parents[1]
PRODUCTION_ALLOWLIST = frozenset((
    "__future__",
    "dataclasses",
    "datetime",
    "typing",
    "drafts.assurance.ledger.ledger",
    "drafts.assurance.policy.policy",
    "drafts.assurance.routing.routing",
))


def _from_findings(node):
    if node.level or node.module not in PRODUCTION_ALLOWLIST:
        return [(node.lineno, "." * node.level + (node.module or ""))]
    return [(node.lineno, alias.name) for alias in node.names if alias.name.startswith("_")]


def import_findings(source):
    findings = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            findings += [
                (node.lineno, alias.name) for alias in node.names
                if alias.name not in PRODUCTION_ALLOWLIST
            ]
        elif isinstance(node, ast.ImportFrom):
            findings += _from_findings(node)
        elif (
            isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == "__import__"
        ):
            findings.append((node.lineno, "__import__"))
    return tuple(sorted(findings))


def test_c7_production_imports_are_allowlisted():
    sources = [p for p in sorted(MODULE_DIR.glob("*.py")) if p.read_text(encoding="utf-8").strip()]
    assert sources
    for path in sources:
        assert import_findings(path.read_text(encoding="utf-8")) == ()
    assert import_findings("import drafts.assurance.routing.routing as r\n") == ()


@pytest.mark.parametrize("source", [
    "from theseus import coordinator\n",
    "import subprocess\n",
    "import os\n",
    "import anthropic\n",
    "from drafts.assurance.routing.routing import _valid_id\n",
    '__import__("os")\n',
])
def test_c7_forbidden_imports_are_flagged(source):
    assert import_findings(source) != ()


# --- C8 determinism -------------------------------------------------------


def test_c8_same_inputs_same_result_and_no_mutation():
    log = log_of(*CODED)
    history = (routing.CooldownStarted("gamma", T),)
    expected = proposal(T, 2, 2, "reviewer", "beta")
    assert step(log, history=history) == expected
    assert step(log, history=history) == expected
    assert log == log_of(*CODED)
    assert history == (routing.CooldownStarted("gamma", T),)
    assert CONFIG == CoordinatorConfig(policy.PolicyConfig(2, 3), routing.RoutingConfig(ROSTER, HOUR))


def test_c8_contrasting_outcome_changes_result():
    history = (routing.CooldownStarted("gamma", T),)
    retry = log_of(START, assigned(1, 1, "coder", "alpha"), outcome(1, "alpha", "timeout"))
    assert step(retry, history=history) == proposal(T, 2, 1, "coder", "alpha")
