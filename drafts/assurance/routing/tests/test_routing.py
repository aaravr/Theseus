"""Acceptance tests R1-R12 for 009c, deterministic provider routing.

Written before the implementation. Static review only.
Coder tuples and routing histories are literal domain inputs.
"""

import ast
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from drafts.assurance.routing.routing import (
    Chosen,
    CooldownStarted,
    ProviderReturned,
    Quarantined,
    Rejected,
    RejectReason,
    Role,
    RoutingConfig,
    Wait,
    WaitReason,
    choose,
)

T = datetime(2026, 12, 28, 12, 0, 0, tzinfo=timezone.utc)
H = timedelta(hours=1)
MU = timedelta(microseconds=1)
ROSTER = ("codex", "gemini", "claude", "qwen-local")
CONFIG = RoutingConfig(ROSTER, H)
CODER = Role.coder
REVIEWER = Role.reviewer


class _Str(str):
    pass


class _Tuple(tuple):
    pass


class _Duration(timedelta):
    pass


class _Instant(datetime):
    pass


class _Start(CooldownStarted):
    pass


class _Return(ProviderReturned):
    pass


class _Quarantine(Quarantined):
    pass


def route(role=CODER, coders=(), history=(), config=CONFIG, now=T):
    return choose(role, coders, history, config, now)


# --- R1 roster order ------------------------------------------------------


def test_r1_first_eligible_provider_in_roster_order():
    assert route() == Chosen("codex")
    custom = RoutingConfig(("bravo", "alpha"), H)
    assert route(config=custom) == Chosen("bravo")
    assert route(
        config=custom,
        history=(Quarantined("bravo", T, "z0"),),
    ) == Chosen("alpha")


def test_r1_final_fallback_requires_all_earlier_providers_excluded():
    assert route(history=(
        Quarantined("codex", T, "z0"),
        Quarantined("gemini", T, "z0"),
        Quarantined("claude", T, "z0"),
    )) == Chosen("qwen-local")
    assert route(history=(
        Quarantined("codex", T, "z0"),
        Quarantined("gemini", T, "z0"),
    )) == Chosen("claude")


def test_r1_no_provider_outside_the_roster():
    assert route(
        config=RoutingConfig(("bravo", "alpha"), H),
        history=(
            Quarantined("bravo", T, "z0"),
            Quarantined("alpha", T, "z0"),
        ),
    ) == Wait(WaitReason.no_eligible_provider)


# --- R2 reviewer independence --------------------------------------------


def test_r2_all_assignments_exclude_reviewers_but_allow_repeat_coding():
    assert route(REVIEWER, ("codex",)) == Chosen("gemini")
    # Codex failed and Gemini succeeded. Both assignments remain in coders.
    coders = ("codex", "gemini")
    assert route(REVIEWER, coders) == Chosen("claude")
    assert route(CODER, coders) == Chosen("codex")
    assert route(REVIEWER, coders, (
        Quarantined("claude", T, "z0"),
    )) == Chosen("qwen-local")
    assert route(REVIEWER, coders, (
        Quarantined("claude", T, "z0"),
        Quarantined("qwen-local", T, "z0"),
    )) == Wait(WaitReason.no_eligible_provider)


def test_r2_expiry_does_not_restore_reviewer_eligibility():
    history = (CooldownStarted("codex", T),)
    assert route(CODER, ("codex",), history, now=T + H) == Chosen("codex")
    assert route(REVIEWER, ("codex",), history, now=T + H) == Chosen("gemini")


# --- R3 cooldown boundaries ----------------------------------------------


def test_r3_inclusive_expiry_to_the_microsecond():
    history = (CooldownStarted("codex", T),)
    assert route(history=history, now=T + H) == Chosen("codex")
    assert route(history=history, now=T + H + MU) == Chosen("codex")
    assert route(history=history, now=T + H - MU) == Chosen("gemini")


def test_r3_configured_duration_controls_expiry():
    config = RoutingConfig(ROSTER, timedelta(hours=2))
    history = (CooldownStarted("codex", T),)
    assert route(history=history, config=config, now=T + 2 * H) == Chosen("codex")
    assert route(history=history, config=config, now=T + H) == Chosen("gemini")


def test_r3_active_cooldown_at_maximum_instant_does_not_overflow():
    last = datetime.max.replace(tzinfo=timezone.utc)
    assert route(now=last) == Chosen("codex")
    assert route(
        history=(CooldownStarted("codex", last),),
        now=last,
    ) == Chosen("gemini")


# --- R4 cooldown replacement ---------------------------------------------


def test_r4_latest_start_replaces_only_that_providers_start():
    history = (
        CooldownStarted("codex", T),
        CooldownStarted("codex", T + timedelta(minutes=30)),
    )
    assert route(
        history=history, now=T + timedelta(minutes=90),
    ) == Chosen("codex")
    assert route(history=history, now=T + H) == Chosen("gemini")
    assert route(history=(
        CooldownStarted("codex", T),
        CooldownStarted("codex", T + timedelta(minutes=30)),
        CooldownStarted("gemini", T + timedelta(minutes=45)),
    ), now=T + H) == Chosen("claude")


# --- R5 returns ----------------------------------------------------------


def test_r5_equal_time_return_respects_order_and_author_exclusion():
    history = (
        CooldownStarted("codex", T),
        ProviderReturned("codex", T),
    )
    assert route(history=history) == Chosen("codex")
    assert route(REVIEWER, ("codex",), history) == Chosen("gemini")
    assert route(history=(
        ProviderReturned("codex", T),
        CooldownStarted("codex", T),
    )) == Rejected(RejectReason.stale_return, 0)


def test_r5_return_is_checked_at_its_own_instant():
    assert route(history=(
        CooldownStarted("codex", T),
        ProviderReturned("codex", T + H - MU),
    ), now=T + 2 * H) == Chosen("codex")
    assert route(history=(
        CooldownStarted("codex", T),
        ProviderReturned("codex", T + H),
    ), now=T + H) == Rejected(RejectReason.stale_return, 1)
    assert route(history=(
        CooldownStarted("codex", T),
        ProviderReturned("codex", T),
        ProviderReturned("codex", T),
    )) == Rejected(RejectReason.stale_return, 2)


def test_r5_return_requires_and_clears_only_its_own_cooldown():
    assert route(history=(
        CooldownStarted("codex", T),
        CooldownStarted("gemini", T),
        ProviderReturned("gemini", T),
    )) == Chosen("gemini")
    assert route(history=(
        CooldownStarted("codex", T),
        ProviderReturned("gemini", T),
    )) == Rejected(RejectReason.stale_return, 1)


# --- R6 quarantine -------------------------------------------------------


def test_r6_repeated_quarantine_is_idempotent_for_both_roles():
    history = (
        Quarantined("codex", T, "z0"),
        Quarantined("codex", T, "z0"),
    )
    assert route(history=history) == Chosen("gemini")
    assert route(REVIEWER, ("gemini",), history) == Chosen("claude")


def test_r6_return_clears_cooldown_without_lifting_quarantine():
    history = (
        CooldownStarted("codex", T),
        Quarantined("codex", T, "z0"),
        ProviderReturned("codex", T),
    )
    assert route(history=history) == Chosen("gemini")
    assert route(history=history, now=T + H + MU) == Chosen("gemini")
    assert route(history=(
        CooldownStarted("codex", T),
        Quarantined("codex", T, "z0"),
        ProviderReturned("codex", T),
        ProviderReturned("codex", T),
    )) == Rejected(RejectReason.stale_return, 3)


@pytest.mark.parametrize("by", ["other", _Str("z0")])
def test_r6_quarantine_requires_exact_z0_string(by):
    assert route(history=(
        Quarantined("codex", T, by),
    )) == Rejected(RejectReason.unauthorised, 0)


# --- R7 waiting ----------------------------------------------------------


def test_r7_reviewer_waits_for_independent_provider():
    config = RoutingConfig(("alpha", "beta"), H)
    history = (CooldownStarted("beta", T),)
    assert route(
        REVIEWER, ("alpha",), history, config, T + H,
    ) == Chosen("beta")
    assert route(REVIEWER, ("alpha",), (
        CooldownStarted("beta", T),
        ProviderReturned("beta", T + MU),
    ), config, T + MU) == Chosen("beta")
    assert route(
        REVIEWER, ("alpha",), history, config, T + H - MU,
    ) == Wait(WaitReason.no_eligible_provider)
    assert route(CODER, ("alpha",), history, config, T) == Chosen("alpha")


def test_r7_coder_waits_for_cooldowns_and_permanent_quarantines():
    config = RoutingConfig(("alpha", "beta"), H)
    cooling = (
        CooldownStarted("alpha", T),
        CooldownStarted("beta", T),
    )
    assert route(history=cooling, config=config) == Wait(
        WaitReason.no_eligible_provider,
    )
    assert route(history=cooling, config=config, now=T + H) == Chosen("alpha")
    assert route(history=(
        Quarantined("alpha", T, "z0"),
        Quarantined("beta", T, "z0"),
    ), config=config, now=T + 2 * H) == Wait(WaitReason.no_eligible_provider)


# --- R8 identity and configuration ---------------------------------------


BAD_IDENTIFIERS = (
    "",
    "Codex",
    " codex",
    "codex\n",
    "c\u043edex",  # Cyrillic small letter o.
    "a--b",
    "a-",
    "1a",
    42,
    _Str("codex"),
)


def test_r8_valid_identifiers_minimum_duration_and_frozen_config():
    config = RoutingConfig(("a", "b2", "c-3-d"), MU)
    assert config.roster == ("a", "b2", "c-3-d")
    assert config.cooldown == MU
    assert route(REVIEWER, ("a", "b2"), config=config) == Chosen("c-3-d")
    assert route(
        history=(CooldownStarted("a", T),), config=config, now=T + MU,
    ) == Chosen("a")
    with pytest.raises(FrozenInstanceError):
        config.roster = ("other",)
    with pytest.raises(FrozenInstanceError):
        config.cooldown = H


@pytest.mark.parametrize("roster", [
    (),
    ("codex", "codex"),
    ["codex"],
    _Tuple(("codex",)),
])
def test_r8_invalid_roster_shape_or_duplicates(roster):
    with pytest.raises(ValueError):
        RoutingConfig(roster, H)


@pytest.mark.parametrize("duration", [
    timedelta(0),
    -MU,
    _Duration(hours=1),
])
def test_r8_duration_must_be_exact_and_positive(duration):
    with pytest.raises(ValueError):
        RoutingConfig(ROSTER, duration)


@pytest.mark.parametrize("provider", BAD_IDENTIFIERS)
def test_r8_invalid_roster_identifier(provider):
    with pytest.raises(ValueError):
        RoutingConfig(("alpha", provider), H)


@pytest.mark.parametrize("provider", BAD_IDENTIFIERS + ("other",))
def test_r8_invalid_or_off_roster_identity_fails_closed(provider):
    assert route(REVIEWER, (provider,)) == Rejected(RejectReason.invalid_coder, 0)
    assert route(history=(
        CooldownStarted(provider, T),
    )) == Rejected(RejectReason.invalid_provider, 0)
    assert route(history=(
        ProviderReturned(provider, T),
    )) == Rejected(RejectReason.invalid_provider, 0)
    assert route(history=(
        Quarantined(provider, T, "z0"),
    )) == Rejected(RejectReason.invalid_provider, 0)


def test_r8_coder_validation_includes_later_positions_and_coder_role():
    assert route(CODER, ("codex", "other")) == Rejected(
        RejectReason.invalid_coder, 1,
    )


# --- R9 instants ---------------------------------------------------------


def test_r9_equal_instants_and_lower_year_boundary():
    assert route(history=(
        CooldownStarted("codex", T),
        ProviderReturned("codex", T),
    ), now=T) == Chosen("codex")
    first = datetime(2000, 1, 1, tzinfo=timezone.utc)
    assert route(
        history=(CooldownStarted("codex", first),), now=first,
    ) == Chosen("gemini")


@pytest.mark.parametrize("instant", [
    datetime(2026, 12, 28, 12),
    datetime(2026, 12, 28, 12, tzinfo=timezone(H)),
    datetime(2026, 12, 28, 12, tzinfo=timezone(timedelta(0), "UTC")),
    _Instant(2026, 12, 28, 12, tzinfo=timezone.utc),
    datetime(1999, 12, 31, 23, 59, 59, tzinfo=timezone.utc),
])
def test_r9_invalid_now_and_event_instants(instant):
    assert route(now=instant) == Rejected(RejectReason.invalid_now, None)
    assert route(history=(
        CooldownStarted("codex", instant),
    )) == Rejected(RejectReason.invalid_time, 0)
    assert route(history=(
        ProviderReturned("codex", instant),
    )) == Rejected(RejectReason.invalid_time, 0)
    assert route(history=(
        Quarantined("codex", instant, "z0"),
    )) == Rejected(RejectReason.invalid_time, 0)


def test_r9_regression_and_future_event():
    assert route(history=(
        CooldownStarted("codex", T),
        Quarantined("gemini", T - MU, "z0"),
    )) == Rejected(RejectReason.time_regression, 1)
    assert route(history=(
        CooldownStarted("codex", T + MU),
    )) == Rejected(RejectReason.future_event, 0)


# --- R10 validation order and deterministic replay ------------------------


def test_r10_repeated_mixed_replay_preserves_inputs():
    role = Role.reviewer
    coders = ("gemini",)
    history = (
        CooldownStarted("codex", T),
        CooldownStarted("claude", T),
        ProviderReturned("claude", T + MU),
        Quarantined("qwen-local", T + MU, "z0"),
    )
    config = RoutingConfig(("codex", "gemini", "claude", "qwen-local"), H)
    now = T + MU

    assert choose(role, coders, history, config, now) == Chosen("claude")
    assert choose(role, coders, history, config, now) == Chosen("claude")

    assert role is Role.reviewer
    assert coders == ("gemini",)
    assert history == (
        CooldownStarted("codex", T),
        CooldownStarted("claude", T),
        ProviderReturned("claude", T + MU),
        Quarantined("qwen-local", T + MU, "z0"),
    )
    assert config == RoutingConfig(
        ("codex", "gemini", "claude", "qwen-local"), timedelta(hours=1),
    )
    assert now == datetime(2026, 12, 28, 12, 0, 0, 1, tzinfo=timezone.utc)


@pytest.mark.parametrize("entry", [
    object(),
    _Start("codex", T),
    _Return("codex", T),
    _Quarantine("codex", T, "z0"),
])
def test_r10_only_exact_history_classes_are_recognised(entry):
    assert route(history=(entry,)) == Rejected(RejectReason.unknown_control, 0)


def test_r10_first_rejection_in_now_coders_then_history_order():
    history = (
        Quarantined("codex", T, "z0"),
        ProviderReturned("gemini", T),
        object(),
    )
    assert route(history=history) == Rejected(RejectReason.stale_return, 1)
    assert route(REVIEWER, ("other",), history) == Rejected(
        RejectReason.invalid_coder, 0,
    )
    assert route(
        REVIEWER, ("other",), history, now=datetime(2026, 12, 28, 12),
    ) == Rejected(RejectReason.invalid_now, None)


def test_r10_first_rejection_within_one_entry():
    assert route(history=(
        ProviderReturned("codex", T + 2 * H),
    )) == Rejected(RejectReason.future_event, 0)
    assert route(history=(
        Quarantined("Codex", T, "other"),
    )) == Rejected(RejectReason.invalid_provider, 0)
    assert route(history=(
        Quarantined("codex", T + MU, "other"),
    )) == Rejected(RejectReason.future_event, 0)
    assert route(history=(
        CooldownStarted("codex", T),
        ProviderReturned("gemini", T - MU),
    )) == Rejected(RejectReason.time_regression, 1)


def test_r10_invalid_provider_precedes_invalid_time():
    assert route(history=(
        CooldownStarted("codex", T),
    )) == Chosen("gemini")
    assert route(history=(
        CooldownStarted("Codex", datetime(2026, 12, 28, 12)),
    )) == Rejected(RejectReason.invalid_provider, 0)


def test_r10_second_instant_is_validated_before_regression_check():
    assert route(history=(
        CooldownStarted("codex", T),
        CooldownStarted("codex", T),
    )) == Chosen("gemini")
    assert route(history=(
        CooldownStarted("codex", T),
        CooldownStarted("codex", datetime(2026, 12, 28, 12)),
    )) == Rejected(RejectReason.invalid_time, 1)
    assert route(history=(
        CooldownStarted("codex", T),
        CooldownStarted("codex", datetime(1999, 12, 31, tzinfo=timezone.utc)),
    )) == Rejected(RejectReason.invalid_time, 1)


# --- R11 production import boundary --------------------------------------


PRODUCTION_ALLOWLIST = frozenset((
    "__future__",
    "dataclasses",
    "datetime",
    "enum",
    "re",
    "typing",
    "collections.abc",
))


def import_findings(source):
    findings = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            findings.extend(
                (node.lineno, alias.name) for alias in node.names
                if alias.name not in PRODUCTION_ALLOWLIST
            )
        elif isinstance(node, ast.ImportFrom):
            if node.level or node.module not in PRODUCTION_ALLOWLIST:
                findings.append((node.lineno, "." * node.level + (node.module or "")))
        elif (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "__import__"
        ):
            findings.append((node.lineno, "__import__"))
    return tuple(sorted(findings))


def test_r11_production_imports_are_allowlisted():
    sources = sorted(Path(__file__).resolve().parents[1].glob("*.py"))
    assert sources
    for path in sources:
        source = path.read_text(encoding="utf-8")
        assert source.strip()
        assert import_findings(source) == (), path
    assert import_findings("import datetime\n") == ()


@pytest.mark.parametrize(("source", "expected"), [
    ("import os\n", ((1, "os"),)),
    ("import subprocess\n", ((1, "subprocess"),)),
    ("import anthropic\n", ((1, "anthropic"),)),
    ("from theseus import coordinator\n", ((1, "theseus"),)),
    (
        "from drafts.assurance.policy.policy import decide\n",
        ((1, "drafts.assurance.policy.policy"),),
    ),
    (
        "from drafts.assurance.ledger.ledger import fold\n",
        ((1, "drafts.assurance.ledger.ledger"),),
    ),
    ("from ..policy import policy\n", ((1, "..policy"),)),
    ("import datetime, os as operating_system\n", ((1, "os"),)),
    ('__import__("os")\n', ((1, "__import__"),)),
])
def test_r11_forbidden_imports_are_flagged(source, expected):
    assert import_findings(source) == expected


# --- R12 exact boundary types and FP-001 ---------------------------------


class _HiddenCoders(tuple):
    iter_called = False
    contains_called = False

    def __iter__(self):
        self.iter_called = True
        return iter(())

    def __contains__(self, provider):
        self.contains_called = True
        return False


class _ChangedHistory(tuple):
    iter_called = False
    contains_called = False

    def __iter__(self):
        self.iter_called = True
        return iter((Quarantined("gemini", T, "z0"),))

    def __contains__(self, entry):
        self.contains_called = True
        return False


def test_r12_exact_role_and_tuples_preserve_author_exclusion():
    assert Role("reviewer") is Role.reviewer
    assert Role("coder") is Role.coder
    assert choose(Role.reviewer, ("codex",), (), CONFIG, T) == Chosen("gemini")


def test_r12_reject_coder_generator_and_iterator_before_consumption():
    generator = (p for p in ("codex",))
    with pytest.raises(TypeError):
        choose(Role.reviewer, generator, (), CONFIG, T)
    assert next(generator) == "codex"

    iterator = iter(("codex",))
    with pytest.raises(TypeError):
        choose(Role.reviewer, iterator, (), CONFIG, T)
    assert next(iterator) == "codex"


@pytest.mark.parametrize("coders", [
    ["codex"],
    _Tuple(("codex",)),
])
def test_r12_reject_coder_list_and_plain_tuple_subclass(coders):
    with pytest.raises(TypeError):
        choose(Role.reviewer, coders, (), CONFIG, T)


def test_r12_reject_hidden_coders_without_reading_them():
    coders = _HiddenCoders(("codex",))
    with pytest.raises(TypeError):
        choose(Role.reviewer, coders, (), CONFIG, T)
    assert coders.iter_called is False
    assert coders.contains_called is False


def test_r12_reject_history_list_generator_and_iterator_before_consumption():
    entry = Quarantined("gemini", T, "z0")
    with pytest.raises(TypeError):
        choose(Role.reviewer, ("codex",), [entry], CONFIG, T)

    generator = (event for event in (entry,))
    with pytest.raises(TypeError):
        choose(Role.reviewer, ("codex",), generator, CONFIG, T)
    assert next(generator) == Quarantined("gemini", T, "z0")

    iterator = iter((entry,))
    with pytest.raises(TypeError):
        choose(Role.reviewer, ("codex",), iterator, CONFIG, T)
    assert next(iterator) == Quarantined("gemini", T, "z0")


def test_r12_reject_changed_history_without_reading_it():
    history = _ChangedHistory((Quarantined("claude", T, "z0"),))
    with pytest.raises(TypeError):
        choose(Role.reviewer, ("codex",), history, CONFIG, T)
    assert history.iter_called is False
    assert history.contains_called is False


@pytest.mark.parametrize("role", ["reviewer", "coder"])
def test_r12_reject_role_strings(role):
    with pytest.raises(TypeError):
        choose(role, ("codex",), (), CONFIG, T)


def test_r12_boundary_checks_precede_element_validation():
    with pytest.raises(TypeError):
        choose(Role.reviewer, ("other",), [], CONFIG, T)
    with pytest.raises(TypeError):
        choose("reviewer", ("other",), (object(),), CONFIG, T)
    with pytest.raises(TypeError):
        choose(Role.reviewer, ["codex"], (object(),), CONFIG, T)
