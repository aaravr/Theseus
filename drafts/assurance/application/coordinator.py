"""Next-step use case of the deterministic governance kernel (009d).

Application ring. Composes the accepted ledger, execution policy and
provider routing through their public contracts only, and answers: what
happens next, and which ledger event would record it? It performs
nothing: no I/O, no clock, no provider invocation and no appending.

Every rule lives in its component. This module adds no policy, no
eligibility rule and no ledger validation; it only threads typed results
from one component to the next.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import drafts.assurance.ledger.ledger as _ledger
import drafts.assurance.policy.policy as _policy
import drafts.assurance.routing.routing as _routing


@dataclass(frozen=True)
class CoordinatorConfig:
    """The governance configuration of one increment.

    The operating envelope fixed when the increment starts: execution
    budgets (``policy``) and the provider roster and cooldown
    (``routing``). Each half is validated once, by its own constructor;
    this record only refuses subclasses, which could skip that
    validation, and raises ``TypeError`` for them.

    Residual (RT-3): a config mutated after construction through
    ``object.__setattr__`` defeats any frozen value object. Callers build
    configurations only through the constructors and never mutate them.
    """

    policy: _policy.PolicyConfig
    routing: _routing.RoutingConfig

    def __post_init__(self) -> None:
        if type(self.policy) is not _policy.PolicyConfig:
            raise TypeError("policy must be an exact PolicyConfig")
        if type(self.routing) is not _routing.RoutingConfig:
            raise TypeError("routing must be an exact RoutingConfig")


PolicyHold = _policy.Wait | _policy.Blocked | _policy.Done | _policy.Rejected
RouteHold = _routing.Wait | _routing.Rejected


@dataclass(frozen=True)
class Hold:
    """Nothing is launched; ``reason`` is the component's own result."""

    reason: PolicyHold | RouteHold


@dataclass(frozen=True)
class Proposed:
    """The ``Assigned`` event that would record the next launch.

    The caller decides whether to append it. It is accepted by
    ``ledger.apply`` on the same facts provided ``event.at`` (the supplied
    ``now``) is no earlier than the ledger's last event, which is a caller
    precondition.
    """

    event: _ledger.Assigned


NextStep = Hold | Proposed


def next_step(
    log: tuple[_ledger.Record, ...],
    controls: tuple[object, ...],
    routing_history: tuple[object, ...],
    config: CoordinatorConfig,
    now: datetime,
) -> NextStep:
    """Fold the log, ask the policy, and route a launch.

    Raises ``TypeError``, before reading any element, unless ``controls``
    is an exact tuple and ``config`` an exact ``CoordinatorConfig``. The
    policy does not check its controls container (FP-001, obligation
    PO-1), so this boundary does: an exhausted or hostile collection
    could otherwise hide a Z0 pause. ``log`` and ``routing_history`` must
    also be exact tuples; the ledger and the router enforce that
    themselves (``routing_history`` only when a launch reaches routing).
    Ledger errors (``TypeError``, ``IntegrityError``,
    ``LedgerRejection``) propagate unchanged, so a corrupt log never
    becomes a decision. Every other outcome is a typed ``Hold`` or
    ``Proposed``.
    """
    if type(controls) is not tuple:
        raise TypeError("controls must be an exact tuple")
    if type(config) is not CoordinatorConfig:
        raise TypeError("config must be an exact CoordinatorConfig")
    facts = _ledger.fold(log)
    decision = _policy.decide(facts, controls, config.policy)
    if not isinstance(decision, _policy.Launch):
        return Hold(decision)
    return _route(facts, decision, routing_history, config.routing, now)


def _route(
    facts: _ledger.Facts,
    launch: _policy.Launch,
    history: tuple[object, ...],
    config: _routing.RoutingConfig,
    now: datetime,
) -> NextStep:
    """Choose the provider for a policy launch and propose its event."""
    role = _routing.Role(launch.role.value)  # the single role conversion
    route = _routing.choose(role, facts.coders, history, config, now)
    if not isinstance(route, _routing.Chosen):
        return Hold(route)
    return Proposed(_ledger.Assigned(
        now, facts.next_assignment, launch.step, launch.role.value, route.provider,
    ))
