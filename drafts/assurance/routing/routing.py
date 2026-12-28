"""Deterministic provider routing for one increment (009c).

The caller supplies a fixed configuration, complete coder assignments,
ordered routing inputs and an explicit instant. The caller owns provider
identity binding, history completeness and authentication of controls.

Routing chooses a provider independently of execution policy and performs
no I/O. All replay state is local to one decision.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import TypeGuard

__all__ = (
    "Chosen",
    "CooldownStarted",
    "ProviderReturned",
    "Quarantined",
    "Rejected",
    "RejectReason",
    "Role",
    "RoutingConfig",
    "Wait",
    "WaitReason",
    "choose",
)


class Role(Enum):
    """Routing role. Callers convert the ledger role string with Role(value)."""

    coder = "coder"
    reviewer = "reviewer"


class WaitReason(Enum):
    """Why no provider can be chosen for a valid routing request."""

    no_eligible_provider = "no_eligible_provider"


class RejectReason(Enum):
    """Rejection reasons in check order within each input."""

    invalid_now = "invalid_now"
    invalid_coder = "invalid_coder"
    unknown_control = "unknown_control"
    invalid_provider = "invalid_provider"
    invalid_time = "invalid_time"
    time_regression = "time_regression"
    future_event = "future_event"
    unauthorised = "unauthorised"
    stale_return = "stale_return"


def _valid_id(value: object) -> bool:
    """Provider identities are exact ASCII strings, compared unchanged."""
    return (
        type(value) is str
        and re.fullmatch(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*", value) is not None
    )


@dataclass(frozen=True)
class RoutingConfig:
    """Distinct providers in selection order and a positive cooldown.

    Construction raises ValueError unless roster is a non-empty exact tuple
    of distinct identifiers and cooldown is a strictly positive exact timedelta.
    Each identifier must be an exact str fully matching the ASCII pattern
    [a-z][a-z0-9]*(?:-[a-z0-9]+)* without normalisation.
    """

    roster: tuple[str, ...]
    cooldown: timedelta

    def __post_init__(self) -> None:
        if type(self.roster) is not tuple or not self.roster:
            raise ValueError("roster must be a non-empty exact tuple")
        if not all(_valid_id(provider) for provider in self.roster):
            raise ValueError("invalid roster identifier")
        if len(set(self.roster)) != len(self.roster):
            raise ValueError("duplicate roster identifier")
        if type(self.cooldown) is not timedelta or self.cooldown <= timedelta(0):
            raise ValueError("cooldown must be a positive exact timedelta")


@dataclass(frozen=True)
class CooldownStarted:
    """An accepted quota or auth outcome at its original instant.

    Construction performs no validation. choose rejects invalid entries.
    """

    provider: str
    at: datetime


@dataclass(frozen=True)
class ProviderReturned:
    """An early return from an active cooldown.

    Construction performs no validation. choose rejects invalid entries.
    """

    provider: str
    at: datetime


@dataclass(frozen=True)
class Quarantined:
    """Permanent exclusion for the remainder of this increment.

    Construction performs no validation. choose rejects invalid entries.
    """

    provider: str
    at: datetime
    by: str


@dataclass(frozen=True)
class Chosen:
    """The first roster provider eligible for the requested role."""

    provider: str


@dataclass(frozen=True)
class Wait:
    """A valid request with no eligible provider for the requested role."""

    reason: WaitReason


@dataclass(frozen=True)
class Rejected:
    """First invalid input, indexed within its tuple or None for now."""

    reason: RejectReason
    index: int | None


_Control = CooldownStarted | ProviderReturned | Quarantined


# --- Validation -----------------------------------------------------------


def _valid_instant(value: object) -> bool:
    return (
        type(value) is datetime
        and value.tzinfo is timezone.utc
        and 2000 <= value.year <= 9999
    )


def _on_roster(provider: object, config: RoutingConfig) -> bool:
    return _valid_id(provider) and provider in config.roster


def _request_error(
    now: datetime, coders: tuple[str, ...], config: RoutingConfig,
) -> Rejected | None:
    if not _valid_instant(now):
        return Rejected(RejectReason.invalid_now, None)
    for index, provider in enumerate(coders):
        if not _on_roster(provider, config):
            return Rejected(RejectReason.invalid_coder, index)
    return None


def _is_control(entry: object) -> TypeGuard[_Control]:
    return (
        type(entry) is CooldownStarted
        or type(entry) is ProviderReturned
        or type(entry) is Quarantined
    )


def _control_error(
    entry: _Control,
    previous: datetime | None,
    now: datetime,
    config: RoutingConfig,
) -> RejectReason | None:
    if not _on_roster(entry.provider, config):
        return RejectReason.invalid_provider
    if not _valid_instant(entry.at):
        return RejectReason.invalid_time
    if previous is not None and entry.at < previous:
        return RejectReason.time_regression
    if entry.at > now:
        return RejectReason.future_event
    return None


# --- Replay ---------------------------------------------------------------


def _active(start: datetime | None, at: datetime, cooldown: timedelta) -> bool:
    """Elapsed time keeps inclusive expiry safe even at datetime.max."""
    return start is not None and at - start < cooldown


def _apply(
    entry: _Control,
    starts: dict[str, datetime],
    quarantined: set[str],
    cooldown: timedelta,
) -> RejectReason | None:
    """Check the control-specific rule before changing local replay state."""
    provider = entry.provider
    if type(entry) is CooldownStarted:
        starts[provider] = entry.at
    elif type(entry) is ProviderReturned:
        if not _active(starts.get(provider), entry.at, cooldown):
            return RejectReason.stale_return
        del starts[provider]
    elif type(entry) is Quarantined:
        if type(entry.by) is not str or entry.by != "z0":
            return RejectReason.unauthorised
        quarantined.add(provider)
    return None


def _replay(
    history: tuple[object, ...], config: RoutingConfig, now: datetime,
) -> frozenset[str] | Rejected:
    """Replay in tuple order and report all exclusions effective at now."""
    starts: dict[str, datetime] = {}
    quarantined: set[str] = set()
    previous: datetime | None = None
    for index, entry in enumerate(history):
        if not _is_control(entry):
            return Rejected(RejectReason.unknown_control, index)
        reason = _control_error(entry, previous, now, config)
        if reason is not None:
            return Rejected(reason, index)
        reason = _apply(entry, starts, quarantined, config.cooldown)
        if reason is not None:
            return Rejected(reason, index)
        previous = entry.at

    cooling = frozenset(
        provider for provider, start in starts.items()
        if _active(start, now, config.cooldown)
    )
    return cooling.union(quarantined)


# --- Selection ------------------------------------------------------------


def _select(
    role: Role,
    coders: tuple[str, ...],
    roster: tuple[str, ...],
    excluded: frozenset[str],
) -> Chosen | Wait:
    for provider in roster:
        if provider in excluded:
            continue
        if role is Role.coder or provider not in coders:
            return Chosen(provider)
    return Wait(WaitReason.no_eligible_provider)


def choose(
    role: Role,
    coders: tuple[str, ...],
    history: tuple[object, ...],
    config: RoutingConfig,
    now: datetime,
) -> Chosen | Wait | Rejected:
    """Choose the first eligible provider or return a typed wait or rejection.

    Require an exact Role and exact tuples before reading any element.
    A boundary violation raises TypeError. Validate now, then every coder,
    then replay history in order, stopping at the first invalid input.

    Coders must include every assignment across all rounds and outcomes.
    Reviewer exclusion uses that same tuple throughout the increment.
    """
    if type(role) is not Role:
        raise TypeError("role must be an exact Role")
    if type(coders) is not tuple or type(history) is not tuple:
        raise TypeError("coders and history must be exact tuples")

    error = _request_error(now, coders, config)
    if error is not None:
        return error
    excluded = _replay(history, config, now)
    if isinstance(excluded, Rejected):
        return excluded
    return _select(role, coders, config.roster, excluded)
