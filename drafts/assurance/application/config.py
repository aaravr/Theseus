"""Configuration boundary and canonical increment binding (009e, RT-3).

Only primitive immutable values survive loading. Each use constructs
fresh component configurations through their public constructors.
"""

import hashlib
import json
from dataclasses import dataclass
from datetime import timedelta

from drafts.assurance.application.coordinator import CoordinatorConfig
from drafts.assurance.policy.policy import PolicyConfig
from drafts.assurance.routing.routing import RoutingConfig

COOLDOWN_SECONDS_MAX = 252_455_616_000
"""Smallest whole-second duration exceeding the valid instant span."""

_FIELDS = frozenset((
    "attempt_bound", "failover_bound", "roster", "cooldown_seconds",
))


@dataclass(frozen=True)
class ConfigError:
    """The field that failed validation, or raw for a schema failure."""

    field: str


@dataclass(frozen=True)
class ConfigSnapshot:
    """Values captured at loading, revalidated independently at each use."""

    attempt_bound: int
    failover_bound: int
    roster: tuple[str, ...]
    cooldown_seconds: int


def _numbers(
    attempt: object, failover: object, seconds: object,
) -> tuple[int, int, int] | ConfigError:
    """Check primitive types and the duration domain before conversion."""
    if type(attempt) is not int:
        return ConfigError("attempt_bound")
    if type(failover) is not int:
        return ConfigError("failover_bound")
    if type(seconds) is not int:
        return ConfigError("cooldown_seconds")
    if not 1 <= seconds <= COOLDOWN_SECONDS_MAX:
        return ConfigError("cooldown_seconds")
    return attempt, failover, seconds


def _load_fields(raw: dict[object, object]) -> ConfigSnapshot | ConfigError:
    """Read the exact dictionary and detach its roster before item checks."""
    if any(type(key) is not str for key in raw):
        return ConfigError("raw")
    if raw.keys() != _FIELDS:
        return ConfigError("raw")
    numbers = _numbers(
        raw["attempt_bound"], raw["failover_bound"], raw["cooldown_seconds"],
    )
    if type(numbers) is ConfigError:
        return numbers
    roster = raw["roster"]
    if type(roster) is not list:
        return ConfigError("roster")
    attempt, failover, seconds = numbers
    return ConfigSnapshot(attempt, failover, tuple(roster), seconds)


def load_config(raw: object) -> ConfigSnapshot | ConfigError:
    """Accept only the exact external schema and validate its snapshot."""
    if type(raw) is dict:
        snapshot = _load_fields(raw)
    else:
        return ConfigError("raw")
    if type(snapshot) is ConfigError:
        return snapshot
    config = build(snapshot)
    if type(config) is ConfigError:
        return config
    return snapshot


def _policy_error(attempt: int) -> ConfigError:
    """Identify the rejected bound using the policy's own domain check.

    PolicyConfig reports both fields with one exception. Its two bounds
    share a domain, so testing the first in both positions isolates it.
    """
    try:
        PolicyConfig(attempt, attempt)
    except (ValueError, TypeError):
        return ConfigError("attempt_bound")
    return ConfigError("failover_bound")


def build(snapshot: ConfigSnapshot) -> CoordinatorConfig | ConfigError:
    """Revalidate the snapshot and construct a private configuration."""
    if type(snapshot) is not ConfigSnapshot:
        return ConfigError("raw")
    numbers = _numbers(
        snapshot.attempt_bound, snapshot.failover_bound, snapshot.cooldown_seconds,
    )
    if type(numbers) is ConfigError:
        return numbers
    roster = snapshot.roster
    if type(roster) is not tuple:
        return ConfigError("roster")
    if any(type(provider) is not str for provider in roster):
        return ConfigError("roster")
    attempt, failover, seconds = numbers
    try:
        policy = PolicyConfig(attempt, failover)
    except (ValueError, TypeError):
        return _policy_error(attempt)
    try:
        routing = RoutingConfig(roster, timedelta(seconds=seconds))
        return CoordinatorConfig(policy, routing)
    except (ValueError, TypeError):
        return ConfigError("roster")


def digest(config: CoordinatorConfig) -> str:
    """Bind exact integer values and roster order to canonical UTF-8 bytes."""
    duration = config.routing.cooldown
    microseconds = (
        (duration.days * 86400 + duration.seconds) * 1_000_000
        + duration.microseconds
    )
    values = {
        "attempt_bound": config.policy.attempt_bound,
        "cooldown_microseconds": microseconds,
        "failover_bound": config.policy.failover_bound,
        "roster": list(config.routing.roster),
    }
    encoded = json.dumps(
        values, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
