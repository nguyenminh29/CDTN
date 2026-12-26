"""Queue outcomes inside the existing atomic commit; wakeups are only signals."""
from app.modules.dispatch import repository
from app.modules.dispatch.contracts import DispatchFailure
from app.modules.reviews import service as review_service
from app.schemas.enums import Reason

RESOURCE_REASONS = frozenset((Reason.NO_SKILL_CANDIDATE, Reason.NO_AVAILABLE_TECH,
    Reason.NO_CAPACITY, Reason.NO_ACTIVE_SLOT, Reason.DEFERRED_BY_BATCH))
SLA_REASONS = frozenset((Reason.SLA_RISK, Reason.SLA_BREACHED))


def classify(reasons):
    values = frozenset(Reason(r) for r in reasons)
    if not values or not values <= RESOURCE_REASONS | SLA_REASONS:
        raise DispatchFailure('DATA_INVALID')
    return 'REVIEW_REQUIRED' if values & SLA_REASONS else 'QUEUED'


def persist_unassigned(connection, proposal, ticket_rows, *, at, run_id):
    outcomes = []
    for item in sorted(proposal.unassigned, key=lambda value: value.ticket_id):
        status = classify(item.reasons)
        ticket = ticket_rows[item.ticket_id]
        repository.queue_ticket(connection, item.ticket_id, status, at)
        for reason in item.reasons:
            review_service.ensure_dispatch(connection, item.ticket_id, ticket['input_revision'], reason,
                blocker=reason in SLA_REASONS, run_id=run_id)
        outcomes.append({'ticket_id':item.ticket_id, 'dispatch_status':status,
                         'reasons':[str(r) for r in item.reasons]})
    return outcomes


def close_assigned(connection, ticket, *, event_id, run_id, at):
    return review_service.close_resources(connection, ticket['id'], ticket['input_revision'],
        event_id=event_id, run_id=run_id, at=at)
