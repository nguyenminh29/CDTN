"""Ticket audit/list/access SQL over the shared registry; the caller owns the transaction."""
from typing import AbstractSet, Any, Iterable, Mapping

from sqlalchemy import Select, delete, exists, func, insert, or_, select, update
from sqlalchemy.engine import Connection
from sqlalchemy.sql.elements import ColumnElement

from app.models import (assignments, categories, comments, events, jobs, now, policies,
                        required_skills, reviews, technicians, tickets, user_roles, users)
from app.schemas.enums import Priority, TicketStatus


def insert_event(
    c: Connection, actor: int | None, event_type: str, correlation: str,
    ticket_id: int | None, before_after: dict[str, Any], reason: str | None,
    *, source: str = 'API',
) -> int:
    return c.execute(insert(events).values(
        ticket_id=ticket_id, actor_id=actor, type=event_type,
        before_after_json=before_after, reason=reason, correlation_id=correlation, source=source,
    )).inserted_primary_key[0]


def list_query(
    access_clause: ColumnElement[bool], user_id: int,
    status: TicketStatus | None, priority: Priority | None,
    mine: bool, assigned: bool,
) -> Select:
    """Read assignments/reviews through explicit adapters over the shared registry."""
    query = select(tickets).where(access_clause)
    if status:
        query = query.where(tickets.c.ticket_status == status.value)
    if priority:
        query = query.where(tickets.c.priority == priority.value)
    if mine:
        query = query.where(tickets.c.requester_id == user_id)
    if assigned:
        query = query.where(exists(
            select(assignments.c.id)
            .join(technicians, technicians.c.id == assignments.c.technician_id)
            .where(
                assignments.c.ticket_id == tickets.c.id,
                assignments.c.ended_at.is_(None), technicians.c.user_id == user_id,
            )
        ))
    return query


def with_search(query: Select, text: str, resolved_only: bool) -> Select:
    if resolved_only:
        query = query.where(tickets.c.ticket_status.in_(('RESOLVED', 'CLOSED')),
                            tickets.c.solution.is_not(None), func.trim(tickets.c.solution) != '')
    text = text.strip()
    if text:
        # Treat SQL wildcard characters as literal user input; keep bound parameters.
        query = query.where(or_(*(column.contains(text, autoescape=True) for column in
                                 (tickets.c.code, tickets.c.title, tickets.c.description, tickets.c.solution))))
    return query


def with_open_review(query: Select) -> Select:
    return query.where(exists(select(reviews.c.id).where(
        reviews.c.ticket_id == tickets.c.id,
        reviews.c.status.in_(("OPEN", "IN_REVIEW")),
    )))


def count_tickets(c: Connection, query: Select) -> int:
    return c.execute(select(func.count()).select_from(query.subquery())).scalar_one()


def ticket_page(
    c: Connection, query: Select, page: int, page_size: int,
) -> Iterable[Mapping[str, Any]]:
    return c.execute(
        query.order_by(tickets.c.created_at.desc(), tickets.c.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).mappings()


def ticket_scope(user_id: int, permissions: AbstractSet[str]) -> ColumnElement[bool]:
    clauses = []
    if "ticket.read_dept" in permissions:
        return tickets.c.id > 0
    if "ticket.read_own" in permissions:
        clauses.append(tickets.c.requester_id == user_id)
    if "ticket.read_assigned" in permissions:
        clauses.append(exists(
            select(assignments.c.id)
            .join(technicians, technicians.c.id == assignments.c.technician_id)
            .where(
                assignments.c.ticket_id == tickets.c.id,
                assignments.c.ended_at.is_(None), technicians.c.user_id == user_id,
            )
        ))
    return or_(*clauses) if clauses else tickets.c.id < 0


def visible_ticket(
    c: Connection, ticket_id: int, access_clause: ColumnElement[bool],
    lock: bool = False,
) -> Mapping[str, Any] | None:
    statement = select(tickets).where(tickets.c.id == ticket_id, access_clause)
    if lock:
        statement = statement.with_for_update()
    return c.execute(statement).mappings().first()


def has_active_assignment(c: Connection, ticket_id: int, user_id: int) -> bool:
    return c.execute(
        select(assignments.c.id)
        .join(technicians, technicians.c.id == assignments.c.technician_id)
        .where(
            assignments.c.ticket_id == ticket_id,
            assignments.c.ended_at.is_(None), technicians.c.user_id == user_id,
        )
    ).first() is not None


def analysis_ticket(c: Connection, ticket_id: int, *, lock: bool = False):
    statement = select(tickets).where(tickets.c.id == ticket_id)
    if lock:
        statement = statement.with_for_update()
    return c.execute(statement).mappings().first()


def analysis_policy(c: Connection, policy_id: int):
    return c.execute(select(policies).where(policies.c.id == policy_id)).mappings().first()


def analysis_has_owner(c: Connection, ticket_id: int) -> bool:
    return c.execute(select(assignments.c.id).where(
        assignments.c.ticket_id == ticket_id, assignments.c.ended_at.is_(None))).first() is not None


def analysis_category(c: Connection, code: str) -> int:
    return c.execute(select(categories.c.id).where(
        categories.c.code == code, categories.c.is_active.is_(True))).scalar_one()


def analysis_update(c: Connection, ticket_id: int, values: Mapping[str, Any]):
    c.execute(update(tickets).where(tickets.c.id == ticket_id).values(**values, updated_at=now()))


def apply_analysis(c: Connection, ticket_id: int, values: Mapping[str, Any], requirements, revision: int):
    c.execute(delete(required_skills).where(required_skills.c.ticket_id == ticket_id))
    for skill in requirements:
        item = skill.model_dump(mode='json')
        item.pop('code')
        c.execute(insert(required_skills).values(ticket_id=ticket_id, input_revision=revision, **item))
    analysis_update(c, ticket_id, values)


def analysis_failure_recorded(c: Connection, correlation: str) -> bool:
    return c.execute(select(events.c.id).where(
        events.c.correlation_id == correlation, events.c.type == 'ANALYSIS_FAILED')).first() is not None


def lifecycle_owner_ids(c: Connection, ticket_id: int) -> tuple[int, ...]:
    """Pre-read only; the command rechecks this hint under the singleton lock."""
    return tuple(c.execute(select(assignments.c.technician_id).where(
        assignments.c.ticket_id == ticket_id, assignments.c.ended_at.is_(None))).scalars())


def lifecycle_assignment(c: Connection, ticket_id: int):
    # platform.execute already locked ticket -> hinted technician -> assignment.
    row = c.execute(select(assignments).where(assignments.c.ticket_id == ticket_id,
        assignments.c.ended_at.is_(None)).with_for_update()).mappings().first()
    if row is None:
        return None
    owner = c.execute(select(technicians.c.user_id).where(technicians.c.id == row['technician_id'])).scalar_one()
    return {**dict(row), 'owner_user_id':owner}


def lifecycle_accept(c: Connection, assignment_id: int, at) -> None:
    c.execute(update(assignments).where(assignments.c.id == assignment_id).values(accepted_at=at))


def lifecycle_update(c: Connection, ticket_id: int, values: Mapping[str, Any], at) -> None:
    c.execute(update(tickets).where(tickets.c.id == ticket_id).values(
        **values, row_version=tickets.c.row_version+1, updated_at=at))


def lifecycle_end_assignment(c: Connection, assignment_id: int, at) -> None:
    c.execute(update(assignments).where(assignments.c.id == assignment_id).values(ended_at=at, end_reason='CLOSED'))


def lifecycle_question(c: Connection, ticket_id: int, uid: int, body: str, at) -> int:
    return c.execute(insert(comments).values(ticket_id=ticket_id,author_id=uid,body=body,
        visibility='PUBLIC_TO_REQUESTER',created_at=at)).inserted_primary_key[0]


def lifecycle_pending_reopen(c: Connection, ticket_id: int) -> bool:
    return c.execute(select(reviews.c.id).where(reviews.c.ticket_id == ticket_id,
        reviews.c.reason_code == 'REOPEN_REQUEST',reviews.c.status.in_(('OPEN','IN_REVIEW')))
        .order_by(reviews.c.id).with_for_update()).first() is not None


def public_reopen_request(c: Connection, ticket_id: int, requester_id: int):
    """Only the Requester's own reason tied to this exact pending case is public."""
    return c.execute(select(reviews.c.id.label('review_case_id'), reviews.c.requested_at,
        events.c.reason).join(events, (events.c.ticket_id == reviews.c.ticket_id)
        & (events.c.before_after_json['after']['review_case_id'].as_integer() == reviews.c.id))
        .where(reviews.c.ticket_id == ticket_id, reviews.c.reason_code == 'REOPEN_REQUEST',
            reviews.c.status.in_(('OPEN', 'IN_REVIEW')), reviews.c.requested_at.is_not(None),
            events.c.actor_id == requester_id, events.c.type == 'REOPEN_REQUESTED',
            events.c.source == 'API').order_by(reviews.c.id.desc(), events.c.id.desc())
        .limit(1)).mappings().first()


def resolution_started_at(c: Connection, ticket_id: int, attempt_no: int):
    """Attempt boundaries come from persisted lifecycle events, never the clock."""
    row = c.execute(select(events.c.created_at, events.c.before_after_json).where(
        events.c.ticket_id == ticket_id, events.c.type.in_(('STARTED', 'RESUME_REOPEN', 'REASSIGNED')))
        .order_by(events.c.id.desc())).mappings()
    for item in row:
        after = item['before_after_json'].get('after', {})
        if after.get('attempt_no', 1) == attempt_no:
            return after.get('occurred_at') or item['created_at']
    return None


def lifecycle_wakeup(c: Connection, event_id: int) -> None:
    # Explicit ticket-command -> durable dispatch signal adapter, same transaction.
    c.execute(insert(jobs).values(type='DISPATCH_WAKEUP',dedupe_key=f'lifecycle-event:{event_id}'))


def lifecycle_supervisors(c: Connection):
    """Explicit recipient adapter; no identity role or permission mutation."""
    return c.execute(select(users.c.id).join(user_roles,user_roles.c.user_id == users.c.id).where(
        users.c.is_active.is_(True),user_roles.c.role_code == 'SUPERVISOR')).scalars().all()


def public_assignment(c: Connection, ticket_id: int):
    """Only persisted ownership; computed proposal/run JSON is never read here."""
    return c.execute(select(assignments.c.id, assignments.c.technician_id,
        assignments.c.assigned_at, assignments.c.accepted_at).where(
        assignments.c.ticket_id == ticket_id, assignments.c.ended_at.is_(None))).mappings().first()


def public_analysis_job(c: Connection, ticket_id: int, revision: int):
    return c.execute(select(jobs.c.input_revision, jobs.c.status, jobs.c.created_at,
        jobs.c.finished_at).where(jobs.c.type == 'NLP_ANALYZE', jobs.c.entity_id == ticket_id,
        jobs.c.input_revision == revision).order_by(jobs.c.id.desc()).limit(1)).mappings().first()


def public_open_reviews(c: Connection, ticket_id: int, revision: int):
    # Pending reopen blocks close even if a historical row has an older revision,
    # exactly as the lifecycle command checks it. Other stale reviews stay private.
    return c.execute(select(reviews.c.id, reviews.c.reason_code, reviews.c.status,
        reviews.c.created_at, reviews.c.requested_at).where(reviews.c.ticket_id == ticket_id,
        reviews.c.status.in_(('OPEN', 'IN_REVIEW')),
        or_(reviews.c.input_revision == revision, reviews.c.reason_code == 'REOPEN_REQUEST'))
        .order_by(reviews.c.id)).mappings().all()


def correction_catalog(c: Connection):
    from app.models import skills
    return {'categories': dict(c.execute(select(categories.c.code, categories.c.id).where(categories.c.is_active.is_(True))).all()),
        'skills': dict(c.execute(select(skills.c.id, skills.c.code).where(skills.c.is_active.is_(True))).all())}


def correction_requirements(c: Connection, ticket_id: int):
    from app.models import skills
    return c.execute(select(required_skills, skills.c.code.label('skill_code')).join(skills,
        skills.c.id == required_skills.c.skill_id).where(required_skills.c.ticket_id == ticket_id)
        .order_by(required_skills.c.skill_id).with_for_update()).mappings().all()


def correction_update(c: Connection, ticket_id: int, values, requirements, at):
    c.execute(delete(required_skills).where(required_skills.c.ticket_id == ticket_id))
    for skill in requirements:
        value = skill.model_dump(mode='json')
        value.pop('code')
        c.execute(insert(required_skills).values(ticket_id=ticket_id, input_revision=values['input_revision'], **value))
    lifecycle_update(c, ticket_id, values, at)


def correction_analyze(c: Connection, ticket_id: int, revision: int, policy_hash: str):
    from app.modules.analysis.configuration import analysis_hash
    digest = analysis_hash(policy_hash)
    c.execute(insert(jobs).values(type='NLP_ANALYZE', entity_id=ticket_id, input_revision=revision,
        dedupe_key=f'nlp:{ticket_id}:{revision}:{digest}'))


def sla_lock_state(c):
    from app.models import state
    return c.execute(select(state.c.version).where(state.c.id == 1).with_for_update()).scalar_one()


def sla_bump_state(c, version, at):
    from app.models import state
    c.execute(update(state).where(state.c.id == 1).values(version=version + 1, updated_at=at))


def sla_candidate_ids(c):
    monitoring = exists(select(reviews.c.id).where(reviews.c.ticket_id == tickets.c.id,
        reviews.c.dedupe_key.like('sla-monitor:v1:%'), reviews.c.status.in_(('OPEN', 'IN_REVIEW'))))
    demand = or_(tickets.c.ticket_status.notin_(('RESOLVED', 'CLOSED')), exists(select(reviews.c.id).where(
        reviews.c.ticket_id == tickets.c.id, reviews.c.reason_code == 'REOPEN_REQUEST',
        reviews.c.status.in_(('OPEN', 'IN_REVIEW')))))
    return list(c.execute(select(tickets.c.id).where(or_(monitoring,
        demand & tickets.c.due_at.is_not(None))).order_by(tickets.c.id)).scalars())


def sla_technician_ids(c, ticket_ids):
    return list(c.execute(select(assignments.c.technician_id).where(assignments.c.ticket_id.in_(ticket_ids),
        assignments.c.ended_at.is_(None)).order_by(assignments.c.technician_id)).scalars())


def sla_rows(c, ticket_ids):
    pending = exists(select(reviews.c.id).where(reviews.c.ticket_id == tickets.c.id,
        reviews.c.reason_code == 'REOPEN_REQUEST', reviews.c.status.in_(('OPEN', 'IN_REVIEW'))))
    pending_at = select(func.min(reviews.c.requested_at)).where(reviews.c.ticket_id == tickets.c.id,
        reviews.c.reason_code == 'REOPEN_REQUEST', reviews.c.status.in_(('OPEN', 'IN_REVIEW'))).scalar_subquery()
    return list(c.execute(select(tickets, pending.label('pending_reopen'), pending_at.label('reopen_requested_at'),
        assignments.c.id.label('owner_assignment_id'), assignments.c.technician_id,
        technicians.c.user_id.label('owner_user_id'), technicians.c.department_id.label('owner_department_id'))
        .outerjoin(assignments, (assignments.c.ticket_id == tickets.c.id) & assignments.c.ended_at.is_(None))
        .outerjoin(technicians, technicians.c.id == assignments.c.technician_id)
        .where(tickets.c.id.in_(ticket_ids)).order_by(tickets.c.id).with_for_update()).mappings())


def sla_receipt(c, key):
    value = c.execute(select(events.c.before_after_json).where(events.c.type == 'SLA_SCAN_COMPLETED',
        events.c.correlation_id == key).order_by(events.c.id).limit(1).with_for_update()).scalar_one_or_none()
    return value['after'] if value else None


def sla_failure_recorded(c, key):
    return c.execute(select(events.c.id).where(events.c.type == 'SLA_SCAN_FAILED',
        events.c.correlation_id == key).with_for_update()).first() is not None


def resolved_team_history_query(text: str) -> Select:
    # Deliberately excludes requester/owner identity, comments, events and review data.
    query = select(*(tickets.c[name] for name in (
        'id', 'code', 'title', 'description', 'solution', 'ticket_status', 'resolved_at')))
    return with_search(query, text, resolved_only=True)


def similar_resolved_rows(c: Connection, source_id: int, terms: tuple[str, ...], limit: int,
                          source: Mapping[str, Any] | None = None):
    from heapq import nlargest
    from app.modules.tickets.similarity import relevance
    if not terms:
        return []
    source = source if source is not None else {'title': ' '.join(terms), 'description': ''}
    query = resolved_team_history_query('').add_columns(tickets.c.category_id).where(tickets.c.id != source_id)
    # Stream all completed candidates so an arbitrary recent-ticket cutoff cannot hide a good match.
    rows = c.execute(query.execution_options(yield_per=200)).mappings()
    def ranked():
        for row in rows:
            rank = relevance(source, row)
            if rank is not None:
                yield rank, row
    try:
        best = nlargest(limit, ranked(), key=lambda pair: (*pair[0], str(pair[1]['resolved_at'] or ''), pair[1]['id']))
    finally:
        rows.close()
    return [{key: value for key, value in row.items() if key != 'category_id'} for _, row in best]


def service_filtered_page(c: Connection, query: Select, service, page: int, page_size: int):
    from app.modules.tickets.service_filter import matches_service
    # Filter before counting/paging; never filter just the first SQL page.
    rows = c.execute(query.order_by(tickets.c.created_at.desc(), tickets.c.id.desc())
                     .execution_options(yield_per=200)).mappings()
    total, items = 0, []
    offset = (page - 1) * page_size
    try:
        for row in rows:
            if matches_service(row['title'], row['description'], service):
                if offset <= total < offset + page_size:
                    items.append(dict(row))
                total += 1
    finally:
        rows.close()
    return total, items
