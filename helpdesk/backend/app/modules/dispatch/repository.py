"""Explicit cross-module snapshot read adapter over the shared registry.

The caller owns every connection/transaction, including atomic commit writes.
"""
from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import case, exists, insert, select, update
from sqlalchemy.engine import Connection

from app.models import (analyses, assignments, categories, idempotency, now, policies, required_skills,
                        reviews, runs, skills, state, technician_skills, technicians,
                        tickets, user_roles, users)
from app.schemas.enums import Priority
from app.platform.transactions import lock_resources


def dispatch_version(connection: Connection) -> int:
    return connection.execute(select(state.c.version).where(state.c.id == 1)).scalar_one()


def queue(connection: Connection) -> list[Mapping[str, Any]]:
    priority_order = case({p.value: n for n, p in enumerate(Priority)}, value=tickets.c.priority, else_=99)
    query = select(tickets, categories.c.code.label('category_code')).outerjoin(
        categories, categories.c.id == tickets.c.category_id).where(
        tickets.c.ticket_status == 'OPEN', tickets.c.dispatch_status.in_(('READY', 'QUEUED')),
        ~exists(select(assignments.c.id).where(assignments.c.ticket_id == tickets.c.id,
                                              assignments.c.ended_at.is_(None))))
    return list(connection.execute(query.order_by(
        priority_order, tickets.c.due_at, tickets.c.created_at, tickets.c.id)).mappings())


def policy_rows(connection: Connection) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(policies).where(
        policies.c.status.in_(('ACTIVE', 'RETIRED'))).order_by(policies.c.id)).mappings())


def requirements(connection: Connection, ticket_ids: Sequence[int]) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(required_skills, skills.c.code.label('skill_code'),
        skills.c.is_active.label('skill_active')).join(skills, skills.c.id == required_skills.c.skill_id)
        .where(required_skills.c.ticket_id.in_(ticket_ids))
        .order_by(required_skills.c.ticket_id, required_skills.c.skill_id)).mappings())


def analysis_rows(connection: Connection, ids: Sequence[int]) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(analyses).where(analyses.c.id.in_(ids))).mappings())


def review_rows(connection: Connection, ticket_ids: Sequence[int]) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(reviews).where(reviews.c.ticket_id.in_(ticket_ids),
        reviews.c.status.in_(('OPEN', 'IN_REVIEW'))).order_by(reviews.c.id)).mappings())


def resource_rows(connection: Connection, department_id: int) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(technicians, users.c.is_active.label('account_active')).join(
        users, users.c.id == technicians.c.user_id).where(
        technicians.c.department_id == department_id).order_by(technicians.c.id)).mappings())


def role_rows(connection: Connection, user_ids: Sequence[int]) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(user_roles).where(user_roles.c.user_id.in_(user_ids))
        .order_by(user_roles.c.user_id, user_roles.c.role_code)).mappings())


def technician_skill_rows(connection: Connection, ids: Sequence[int]) -> list[Mapping[str, Any]]:
    return list(connection.execute(select(technician_skills, skills.c.code.label('skill_code')).join(
        skills, skills.c.id == technician_skills.c.skill_id).where(
        technician_skills.c.technician_id.in_(ids), skills.c.is_active.is_(True))
        .order_by(technician_skills.c.technician_id, technician_skills.c.skill_id)).mappings())


def existing_assignments(connection: Connection, department_id: int) -> list[Mapping[str, Any]]:
    pending_reopen = exists(select(reviews.c.id).where(reviews.c.ticket_id == tickets.c.id,
        reviews.c.reason_code == 'REOPEN_REQUEST', reviews.c.status.in_(('OPEN', 'IN_REVIEW'))))
    return list(connection.execute(select(assignments.c.id.label('assignment_id'),
        assignments.c.ticket_id, assignments.c.technician_id, assignments.c.assigned_at,
        tickets.c.ticket_status, tickets.c.remaining_minutes, tickets.c.due_at, tickets.c.priority,
        pending_reopen.label('pending_reopen')).join(tickets, tickets.c.id == assignments.c.ticket_id)
        .join(technicians, technicians.c.id == assignments.c.technician_id).where(
            assignments.c.ended_at.is_(None), technicians.c.department_id == department_id)
        .order_by(assignments.c.id)).mappings())


def find_run(connection: Connection, run_id: str) -> Mapping[str, Any] | None:
    return connection.execute(select(runs).where(runs.c.id == run_id)).mappings().first()


def append_run(connection: Connection, values: Mapping[str, Any]) -> None:
    connection.execute(insert(runs).values(**values))


def lock_state(connection: Connection) -> int:
    return connection.execute(select(state.c.version).where(state.c.id == 1)
                              .with_for_update()).scalar_one()


def locked_run(connection: Connection, run_id: str):
    return connection.execute(select(runs).where(runs.c.id == run_id)
                              .with_for_update()).mappings().one()


def commit_inputs(connection: Connection, snapshot, policy_id: int) -> dict:
    """Explicit cross-domain adapter. Caller already owns dispatch_state.

    Discover existing workload tickets under the singleton, then lock ALL of
    those tickets before technicians and assignments. Current reads below use
    FOR UPDATE, never a previous consistent-read view.
    """
    tech_ids = list(connection.execute(select(technicians.c.id).where(
        technicians.c.department_id == snapshot.department_id).order_by(technicians.c.id)).scalars())
    tech_ids = sorted(set(tech_ids) | {t.technician_id for t in snapshot.technicians})
    decision_ids = [t.ticket_id for t in snapshot.tickets]
    old_ids = list(connection.execute(select(assignments.c.ticket_id).where(
        assignments.c.technician_id.in_(tech_ids), assignments.c.ended_at.is_(None))).scalars())
    lock_resources(connection, tuple(sorted(set(decision_ids + old_ids))), tuple(tech_ids))

    def rows(query):
        return list(connection.execute(query.with_for_update()).mappings())

    ticket_rows = rows(select(tickets, categories.c.code.label('category_code'),
        categories.c.is_active.label('category_active')).outerjoin(categories,
        categories.c.id == tickets.c.category_id).where(tickets.c.id.in_(decision_ids)).order_by(tickets.c.id))
    resource_rows = rows(select(technicians, users.c.is_active.label('account_active')).join(
        users, users.c.id == technicians.c.user_id).where(technicians.c.id.in_(tech_ids)).order_by(technicians.c.id))
    uids = [t['user_id'] for t in resource_rows]
    return {'tickets': ticket_rows, 'resources': resource_rows,
        'policy': connection.execute(select(policies).where(policies.c.id == policy_id)
                                     .with_for_update()).mappings().one(),
        'requirements': rows(select(required_skills, skills.c.code.label('skill_code'),
            skills.c.is_active.label('skill_active')).join(skills, skills.c.id == required_skills.c.skill_id)
            .where(required_skills.c.ticket_id.in_(decision_ids)).order_by(required_skills.c.ticket_id, required_skills.c.skill_id)),
        'analyses': rows(select(analyses).where(analyses.c.id.in_(
            [t['current_analysis_id'] for t in ticket_rows if t['current_analysis_id'] is not None]))),
        'reviews': rows(select(reviews).where(reviews.c.ticket_id.in_(decision_ids),
            reviews.c.status.in_(('OPEN', 'IN_REVIEW'))).order_by(reviews.c.id)),
        'roles': rows(select(user_roles).where(user_roles.c.user_id.in_(uids))
            .order_by(user_roles.c.user_id, user_roles.c.role_code)),
        'skills': rows(select(technician_skills, skills.c.code.label('skill_code')).join(
            skills, skills.c.id == technician_skills.c.skill_id).where(
            technician_skills.c.technician_id.in_(tech_ids), skills.c.is_active.is_(True))
            .order_by(technician_skills.c.technician_id, technician_skills.c.skill_id)),
        'assignments': rows(select(assignments).where(assignments.c.ended_at.is_(None),
            assignments.c.ticket_id.in_(decision_ids + old_ids)).order_by(assignments.c.id)),
        'workload': existing_assignments(connection, snapshot.department_id)}


def append_assignment(connection: Connection, values: Mapping[str, Any]) -> int:
    return connection.execute(insert(assignments).values(**values)).inserted_primary_key[0]


def assign_ticket(connection: Connection, ticket_id: int, minutes: int, at, *, reopening: bool = False) -> None:
    attempt = dict(attempt_no=tickets.c.attempt_no + 1, resolved_at=None, solution=None) if reopening else {}
    connection.execute(update(tickets).where(tickets.c.id == ticket_id).values(
        ticket_status='ASSIGNED', dispatch_status='ASSIGNED', remaining_minutes=minutes,
        row_version=tickets.c.row_version + 1, updated_at=at, **attempt))


def finish_run(connection: Connection, run_id: str, status: str, metadata: Mapping[str, Any]) -> None:
    connection.execute(update(runs).where(runs.c.id == run_id).values(run_status=status, metadata_json=metadata))


def bump_state(connection: Connection, version: int, at) -> None:
    connection.execute(update(state).where(state.c.id == 1).values(version=version + 1, updated_at=at))


def run_assignments(connection: Connection, run_id: str):
    return list(connection.execute(select(assignments).where(assignments.c.run_id == run_id)
        .order_by(assignments.c.id).with_for_update()).mappings())


def committed_for_key(connection: Connection, key: str):
    # Timer IDs use the base key. Jobs may have any of 1..10 claims and
    # 0..3 retries, including earlier worker settings. Keep the JSON binding.
    import re
    from uuid import NAMESPACE_URL, uuid5

    query = select(runs).where(runs.c.run_status == 'COMMITTED',
        runs.c.metadata_json['dispatch_key'].as_string() == key)
    if re.fullmatch(r'(?:job|batch-window|resource-rescan-window):[0-9]+', key):
        names = [key]
        if key.startswith('job:'):
            names.extend(f'{key}:claim:{i}' for i in range(11))
        variants = [name + suffix for name in names for suffix in ('', ':retry:1', ':retry:2', ':retry:3')]
        ids = [str(uuid5(NAMESPACE_URL, connection.engine.url.database + ':' + name)) for name in variants]
        query = query.where(runs.c.id.in_(ids))
    return connection.execute(query.order_by(runs.c.created_at, runs.c.id).limit(1)).mappings().first()


def queue_ticket(connection: Connection, ticket_id: int, dispatch_status: str, at) -> None:
    # The caller already locked/revalidated the entire batch. Repeated scans do
    # not change the ticket version merely because it is still waiting.
    connection.execute(update(tickets).where(tickets.c.id == ticket_id,
        tickets.c.ticket_status == 'OPEN', tickets.c.dispatch_status != dispatch_status).values(
        dispatch_status=dispatch_status, row_version=tickets.c.row_version+1, updated_at=at))


def candidate_ticket(connection: Connection, ticket_id: int, access_clause):
    """Explicit read adapter for Supervisor; never widen the caller's scope."""
    return connection.execute(select(tickets, categories.c.code.label('category_code'),
        categories.c.is_active.label('category_active')).outerjoin(categories,
        categories.c.id == tickets.c.category_id).where(tickets.c.id == ticket_id, access_clause)).mappings().first()


def candidate_policy(connection: Connection, policy_id: int):
    return connection.execute(select(policies).where(policies.c.id == policy_id)).mappings().first()


def candidate_owner(connection: Connection, ticket_id: int):
    return connection.execute(select(assignments.c.id, assignments.c.technician_id,
        assignments.c.source, assignments.c.run_id, assignments.c.assigned_at,
        assignments.c.accepted_at, runs.c.run_status).outerjoin(runs, runs.c.id == assignments.c.run_id)
        .where(assignments.c.ticket_id == ticket_id, assignments.c.ended_at.is_(None))).mappings().first()


def manual_inputs(connection: Connection, ticket_id: int, policy_id: int):
    from types import SimpleNamespace
    # Only the identity list is needed by the shared current-read/lock adapter.
    identity = SimpleNamespace(department_id=1, technicians=(), tickets=(SimpleNamespace(ticket_id=ticket_id),))
    result = commit_inputs(connection, identity, policy_id)
    result['version'] = dispatch_version(connection)
    return result


def reassignment_receipt(connection: Connection, uid: int, operation: str, key: str):
    """Current receipt owner used by authorization BEFORE execute can replay."""
    return connection.execute(select(idempotency.c.response_json).where(
        idempotency.c.user_id == uid, idempotency.c.operation == operation,
        idempotency.c.key == key, idempotency.c.state == 'DONE', idempotency.c.expires_at >= now())
        .with_for_update()).scalar_one_or_none()


def end_reassigned(connection: Connection, assignment_id: int, at):
    connection.execute(update(assignments).where(assignments.c.id == assignment_id,
        assignments.c.ended_at.is_(None)).values(ended_at=at, end_reason='REASSIGNED'))


def form_catalog(connection: Connection):
    return dict(categories=[dict(id=r.id, code=r.code, name=r.name) for r in connection.execute(
        select(categories.c.id, categories.c.code, categories.c.name).where(categories.c.is_active.is_(True)).order_by(categories.c.id))],
        skills=[dict(id=r.id, code=r.code, name=r.name) for r in connection.execute(
        select(skills.c.id, skills.c.code, skills.c.name).where(skills.c.is_active.is_(True)).order_by(skills.c.id))])


def report_rows(connection: Connection, as_of):
    """Aggregate input only: never read text, comments, resolution or raw NLP JSON."""
    stamp = as_of.replace(tzinfo=None)
    ticket_rows = list(connection.execute(select(tickets.c.id, tickets.c.ticket_status, tickets.c.dispatch_status,
        tickets.c.created_at, tickets.c.due_at, tickets.c.resolved_at).where(tickets.c.created_at <= stamp)
        .order_by(tickets.c.id)).mappings())
    assignment_rows = list(connection.execute(select(assignments.c.id, assignments.c.ticket_id,
        assignments.c.source, assignments.c.run_id, assignments.c.assigned_at, assignments.c.ended_at,
        runs.c.run_status, runs.c.solver_status, technicians.c.department_id)
        .join(tickets, tickets.c.id == assignments.c.ticket_id).join(technicians, technicians.c.id == assignments.c.technician_id)
        .outerjoin(runs, runs.c.id == assignments.c.run_id)
        .where(tickets.c.created_at <= stamp, assignments.c.assigned_at <= stamp)
        .order_by(assignments.c.assigned_at, assignments.c.id)).mappings())
    review_rows = list(connection.execute(select(reviews.c.ticket_id, reviews.c.reason_code, reviews.c.status,
        reviews.c.dedupe_key, reviews.c.requested_at).join(tickets,tickets.c.id==reviews.c.ticket_id)
        .where(tickets.c.created_at<=stamp,reviews.c.created_at <= stamp,
        reviews.c.status.in_(('OPEN', 'IN_REVIEW')))).mappings())
    run_rows = list(connection.execute(select(runs.c.created_at, runs.c.run_status, runs.c.solver_status)
        .where(runs.c.created_at <= stamp)).mappings())
    return dict(tickets=ticket_rows, assignments=assignment_rows, reviews=review_rows, runs=run_rows)
