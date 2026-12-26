"""Ticket-owned analysis reads/apply. Caller holds state, ticket and claim locks."""
from app.modules.tickets import repository
from app.schemas.enums import Priority


def snapshot(c, ticket_id, *, lock=False):
    return repository.analysis_ticket(c, ticket_id, lock=lock)


def policy(c, policy_id):
    return repository.analysis_policy(c, policy_id)


def protected(c, ticket):
    return (ticket['ticket_status'] != 'OPEN'
            or ticket['information_source'] in ('MANUAL', 'MANUAL_VALIDATED')
            or ticket['validated_by'] is not None
            or ticket['validated_revision'] is not None
            or repository.analysis_has_owner(c, ticket['id']))


def apply(c, ticket, analysis_id, result, dispatch_status):
    effective = result.policy_result.effective_data
    values = dict(current_analysis_id=analysis_id, dispatch_status=dispatch_status,
                  row_version=ticket['row_version'] + 1,
                  validated_revision=None, validated_by=None, validated_at=None)
    if effective is not None:
        values.update(category_id=repository.analysis_category(c, effective.category),
            priority=effective.priority.value, priority_rank=list(Priority).index(effective.priority),
            information_source=effective.information_source, estimated_minutes=effective.estimated_minutes,
            remaining_minutes=effective.estimated_minutes,
            due_at=effective.due_at.replace(tzinfo=None), effective_data_hash=effective.effective_data_hash)
        requirements = effective.required_skills
    else:
        values.update(category_id=repository.analysis_category(c, result.analysis.category),
            information_source='NLP_POLICY', effective_data_hash=None)
        requirements = ()
        # Never demote an immediate Critical hint or extend its original deadline.
    repository.apply_analysis(c, ticket['id'], values, requirements, ticket['input_revision'])


def fail(c, ticket):
    if not protected(c, ticket):
        repository.analysis_update(c, ticket['id'], dict(dispatch_status='REVIEW_REQUIRED',
            row_version=ticket['row_version'] + 1))
