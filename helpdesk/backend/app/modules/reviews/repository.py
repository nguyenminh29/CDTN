"""Review SQL and an explicit recipient adapter over the shared identity registry."""
from sqlalchemy import func, insert, select, update

from app.models import events, reviews, tickets, user_roles, users


def open_blockers(c, ticket_id):
    return tuple(c.execute(select(reviews.c.reason_code).where(reviews.c.ticket_id == ticket_id,
        reviews.c.blocker.is_(True), reviews.c.status.in_(('OPEN', 'IN_REVIEW')))).scalars())


def get(c, key):
    return c.execute(select(reviews.c.id).where(reviews.c.dedupe_key == key)).scalar_one_or_none()


def append(c, ticket_id, revision, reason, blocker, key):
    return c.execute(insert(reviews).values(ticket_id=ticket_id, input_revision=revision,
        reason_code=reason, blocker=blocker, dedupe_key=key)).inserted_primary_key[0]


def supervisors(c):
    return c.execute(select(users.c.id).join(user_roles, user_roles.c.user_id == users.c.id).where(
        users.c.is_active.is_(True), user_roles.c.role_code == 'SUPERVISOR')).scalars().all()


def close_resources(c, ticket_id, revision, resource_reasons, *, resolution, at):
    ids = c.execute(select(reviews.c.id).where(reviews.c.ticket_id == ticket_id,
        reviews.c.input_revision == revision, reviews.c.reason_code.in_(resource_reasons),
        reviews.c.blocker.is_(False), reviews.c.status.in_(('OPEN','IN_REVIEW')))
        .order_by(reviews.c.id).with_for_update()).scalars().all()
    if ids:
        c.execute(update(reviews).where(reviews.c.id.in_(ids)).values(
            status='RESOLVED', resolution_json=resolution, resolved_at=at))
    return ids


def read_page(c, access_clause, page, page_size, status=None, ticket_id=None):
    """Supervisor projection only; caller supplies the current resource scope."""
    query = select(reviews.c.id, reviews.c.ticket_id, reviews.c.input_revision,
        reviews.c.reason_code, reviews.c.blocker, reviews.c.status,
        reviews.c.created_at, reviews.c.requested_at, reviews.c.resolved_at,
        tickets.c.code, tickets.c.title, tickets.c.ticket_status,
        tickets.c.dispatch_status, tickets.c.row_version, tickets.c.priority,
        tickets.c.due_at).join(tickets, tickets.c.id == reviews.c.ticket_id).where(access_clause)
    query = query.where(reviews.c.status == status) if status else query.where(reviews.c.status.in_(('OPEN', 'IN_REVIEW')))
    if ticket_id is not None:
        query = query.where(reviews.c.ticket_id == ticket_id)
    total = c.execute(select(func.count()).select_from(query.subquery())).scalar_one()
    rows = c.execute(query.order_by(reviews.c.blocker.desc(), tickets.c.priority_rank,
        tickets.c.due_at, reviews.c.created_at, reviews.c.id).offset((page - 1) * page_size)
        .limit(page_size)).mappings().all()
    return total, rows


def current_cases(c, ticket_id):
    return list(c.execute(select(reviews).where(reviews.c.ticket_id == ticket_id,
        reviews.c.status.in_(('OPEN', 'IN_REVIEW'))).order_by(reviews.c.id).with_for_update()).mappings())


def resolve_cases(c, cases, reasons, *, action, actor_id, event_id, revision, effective_hash, policy, at):
    ids = []
    for row in cases:
        if row['reason_code'] not in reasons:
            continue
        resolution = dict(action=action, reason_code=row['reason_code'], actor_id=actor_id, event_id=event_id,
            input_revision=revision, effective_data_hash=effective_hash, policy_version_id=policy['id'],
            policy_version=policy['version'], policy_hash=policy['config_hash'])
        c.execute(update(reviews).where(reviews.c.id == row['id']).values(status='RESOLVED',
            owner_supervisor_id=actor_id, resolution_json=resolution, resolved_at=at))
        ids.append(row['id'])
    return ids


def closed_case(c, review_id):
    return c.execute(select(reviews).where(reviews.c.id == review_id, reviews.c.status == 'RESOLVED')
        .with_for_update()).mappings().first()


def reopen_case(c, review_id, blocker):
    c.execute(update(reviews).where(reviews.c.id == review_id).values(status='OPEN', blocker=blocker,
        owner_supervisor_id=None, resolution_json=None, resolved_at=None))


def triggering_event(c, event_id):
    return c.execute(select(events.c.actor_id, events.c.source, events.c.correlation_id)
        .where(events.c.id == event_id)).mappings().one()


def supervise_escalation(c, cases, actor_id):
    """Escalation assigns supervision; blocker/status and prior resolution stay."""
    ids = [row['id'] for row in cases]
    if ids:
        c.execute(update(reviews).where(reviews.c.id.in_(ids)).values(owner_supervisor_id=actor_id))
    return ids


def append_reopen(c, ticket_id, revision, attempt_no, at):
    """A distinct case per resolution attempt; retry never resets requested_at."""
    return c.execute(insert(reviews).values(ticket_id=ticket_id, input_revision=revision,
        reason_code='REOPEN_REQUEST', blocker=True, status='OPEN', created_at=at, requested_at=at,
        dedupe_key=f'ticket:{ticket_id}:reopen:attempt:{attempt_no}')).inserted_primary_key[0]


def sla_case(c, key):
    return c.execute(select(reviews).where(reviews.c.dedupe_key == key).with_for_update()).mappings().first()


def append_sla(c, ticket_id, revision, reason, blocker, key, at):
    return c.execute(insert(reviews).values(ticket_id=ticket_id, input_revision=revision,
        reason_code=reason, blocker=blocker, dedupe_key=key, created_at=at)).inserted_primary_key[0]


def sla_origin(c, ticket_id, correlation):
    return c.execute(select(events.c.id).where(events.c.ticket_id == ticket_id,
        events.c.type.in_(('SLA_DEADLINE_WARNING', 'SLA_DEADLINE_BREACHED')),
        events.c.correlation_id == correlation).order_by(events.c.id).with_for_update()).scalar_one_or_none()


def clear_sla(c, ticket_id, keep_key, resolution, at):
    query = select(reviews).where(reviews.c.ticket_id == ticket_id,
        reviews.c.dedupe_key.like('sla-monitor:v1:%'), reviews.c.status.in_(('OPEN', 'IN_REVIEW')))
    if keep_key is not None:
        query = query.where(reviews.c.dedupe_key != keep_key)
    rows = list(c.execute(query.order_by(reviews.c.id).with_for_update()).mappings())
    if rows:
        c.execute(update(reviews).where(reviews.c.id.in_([r['id'] for r in rows])).values(
            status='RESOLVED', resolution_json=resolution, resolved_at=at))
    return rows
