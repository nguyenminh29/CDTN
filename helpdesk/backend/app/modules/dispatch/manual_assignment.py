from app.modules.analysis.intake.contracts import allowed_database
"""Manual assignment shares the singleton lock and atomic command receipt protocol."""
from datetime import timedelta
import re

from app.assignment.sla import project
from app.models import now
from app.modules.dispatch import repository, snapshot_builder
from app.modules.dispatch.queries import assess_resource
from app.modules.identity.authorization import require
from app.modules.notifications.service import notify
from app.modules.reviews.service import RESOURCE_REASONS, resolve_selected
from app.modules.tickets.access import get_ticket
from app.modules.tickets.audit import event
from app.modules.tickets.corrections import EXCEPTION_REASONS, utc
from app.platform.transactions import execute, expected
from app.schemas.configuration import Policy, Taxonomy
from app.schemas.contracts import DispatchSnapshot, ExistingAssignment, ProposedAssignment, SnapshotTicket
from app.platform.config import APP_ROOT
from app.shared.errors import DomainError
from app.shared.hashing import canonical_hash


def eligible(data, technician_id, at, *, remaining_minutes=None, released_ticket_id=None, handled_reasons=()):
    """Fresh data only; candidate GET responses are never accepted as authority."""
    ticket, row = data['tickets'][0], data['policy']
    if row['status'] not in ('ACTIVE', 'RETIRED') or canonical_hash(row['config_json']) != row['config_hash']:
        raise DomainError(409, 'POLICY_BINDING_INVALID')
    try:
        policy = Policy.model_validate(row['config_json'])
        taxonomy = Taxonomy.model_validate_json((APP_ROOT / 'configs/taxonomy-v1.json').read_text(encoding='utf-8'))
    except ValueError:
        raise DomainError(409, 'POLICY_BINDING_INVALID') from None
    if policy.version != row['version'] or policy.taxonomy_version != taxonomy.version:
        raise DomainError(409, 'POLICY_BINDING_INVALID')
    try:
        effective = snapshot_builder.effective_data(ticket, data['requirements'], policy)
    except (ValueError, TypeError, KeyError):
        raise DomainError(422, 'MANUAL_VALIDATION_REQUIRED') from None
    catalog = {s.code: s.id for s in taxonomy.skills}
    if (effective.information_source != 'MANUAL_VALIDATED' or not ticket['category_active']
            or not any(s.mandatory for s in effective.required_skills)
            or any(catalog.get(s.code) != s.skill_id for s in effective.required_skills)):
        raise DomainError(422, 'MANUAL_VALIDATION_REQUIRED')
    priority = policy.priority_matrix[effective.impact][effective.urgency]
    if (effective.priority != priority or effective.due_at > utc(ticket['created_at'])
            + timedelta(minutes=policy.resolution_sla_minutes[priority])):
        raise DomainError(409, 'POLICY_EFFECTIVE_DATA_STALE')
    unhandled = [r['reason_code'] for r in data['reviews']
        if r['blocker'] and r['reason_code'] not in EXCEPTION_REASONS and r['reason_code'] not in handled_reasons]
    if unhandled:
        raise DomainError(409, 'UNRESOLVED_REVIEW_BLOCKERS', reasons=tuple(sorted(set(unhandled))))
    tech = next((r for r in data['resources'] if r['id'] == technician_id), None)
    if tech is None:
        raise DomainError(422, 'TECHNICIAN_INELIGIBLE', reasons=('NO_AVAILABLE_TECH',))
    roles = [r['role_code'] for r in data['roles'] if r['user_id'] == tech['user_id']]
    skills = [r for r in data['skills'] if r['technician_id'] == technician_id]
    # Reassignment replaces this reservation. All OTHER work remains, including
    # unknown remaining and overload. This is a calculation, never an early write.
    workload = [r for r in data['workload'] if r['technician_id'] == technician_id
        and r['ticket_id'] != released_ticket_id]
    minutes = effective.estimated_minutes if remaining_minutes is None else remaining_minutes
    assessed = assess_resource({**dict(tech), 'ticket_minutes': minutes}, roles,
        skills, workload, data['requirements'], policy, at, ())
    if not assessed.resource_eligible:
        raise DomainError(422, 'TECHNICIAN_INELIGIBLE', reasons=assessed.exclusion_reasons)
    resource = snapshot_builder.resource(tech, roles, skills, at, policy.horizon_minutes)
    existing = tuple(ExistingAssignment(**{**dict(a), 'assigned_at': utc(a['assigned_at']),
        'due_at': utc(a['due_at'])}) for a in workload)
    decisions = (SnapshotTicket(ticket_id=ticket['id'], created_at=utc(ticket['created_at']),
        dispatch_status=ticket['dispatch_status'], effective=effective),)
    proposals = (ProposedAssignment(ticket_id=ticket['id'], technician_id=technician_id),)
    if remaining_minutes is not None:
        # Project the replacement as confirmed reservation work. It has the new
        # assigned time and ASSIGNED queue order; the validated effective DTO is
        # unchanged, and no synthetic validation marker/fingerprint is created.
        previous = next(a for a in data['assignments'] if a['ticket_id'] == released_ticket_id)
        existing += (ExistingAssignment(assignment_id=previous['id'], ticket_id=ticket['id'],
            technician_id=technician_id, ticket_status='ASSIGNED', remaining_minutes=minutes,
            assigned_at=at, due_at=effective.due_at, priority=effective.priority),)
        decisions, proposals = (), ()
    snapshot = DispatchSnapshot(snapshot_id='manual-current', department_id=tech['department_id'], as_of=at,
        horizon_end=at + timedelta(minutes=policy.horizon_minutes), dispatch_version=data['version'],
        policy_version=policy.version, config_hash=row['config_hash'],
        tickets=decisions, technicians=(resource,), existing_assignments=existing)
    projection = project(snapshot, proposals)
    if remaining_minutes is not None:
        projection = [{**r, 'existing': False} if r['ticket_id'] == ticket['id'] else r for r in projection]
    exception = set(r['reason_code'] for r in data['reviews'] if r['reason_code'] in EXCEPTION_REASONS)
    if effective.priority == 'P1_CRITICAL':
        exception.add('CRITICAL')
    if effective.due_at <= at:
        exception.add('SLA_BREACHED')
    elif any(r['risk'] for r in projection):
        exception.add('SLA_RISK')
    return effective, tech, tuple(sorted(exception)), projection


class ManualAssignmentService:
    def __init__(self, engine, settings, *, clock=now):
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)):
            raise DomainError(503, 'MANUAL_TEST_DATABASE_REQUIRED')
        self.engine, self.settings, self.clock = engine, settings, clock

    def command(self, uid, ticket_id, key, payload, correlation):
        def authorize(c, p):
            require(p, 'dispatch.override')
            # Current permission/scope is checked even when execute returns a receipt.
            ticket = get_ticket(c, p, ticket_id)
            return ticket

        def mutate(c, p, ticket):
            data = repository.manual_inputs(c, ticket_id, ticket['policy_version_id'])
            if not data['tickets']:
                raise DomainError(404, 'TICKET_NOT_FOUND')
            ticket = data['tickets'][0]
            expected(ticket, payload.expected_version)
            if ticket['ticket_status'] != 'OPEN' or any(a['ticket_id'] == ticket_id for a in data['assignments']):
                raise DomainError(409, 'MANUAL_ASSIGN_REQUIRES_UNOWNED_OPEN')
            at = utc(self.clock())  # Read time AFTER all lock waits.
            effective, tech, exceptions, projection = eligible(data, payload.technician_id, at)
            if exceptions and not payload.risk_acknowledged:
                raise DomainError(422, 'RISK_ACKNOWLEDGEMENT_REQUIRED', reasons=exceptions)
            stamp = at.replace(tzinfo=None)
            aid = repository.append_assignment(c, dict(ticket_id=ticket_id, technician_id=tech['id'],
                source='MANUAL', assigned_by=p.id, reason=payload.reason, run_id=None,
                policy_version_id=data['policy']['id'], input_revision=ticket['input_revision'],
                resource_version=tech['resource_version'], assigned_at=stamp))
            repository.assign_ticket(c, ticket_id, effective.estimated_minutes, stamp)
            eid = event(c, p.id, 'MANUAL_ASSIGNED', correlation, ticket_id,
                before=dict(ticket_status='OPEN', row_version=ticket['row_version']),
                after=dict(assignment_id=aid, technician_id=tech['id'], ticket_status='ASSIGNED',
                    row_version=ticket['row_version'] + 1, input_revision=ticket['input_revision'],
                    effective_data_hash=effective.effective_data_hash, policy_version_id=data['policy']['id'],
                    policy_version=effective.policy_version, policy_hash=data['policy']['config_hash'],
                    resource_version=tech['resource_version'], exception_reasons=list(exceptions),
                    risk_acknowledged=payload.risk_acknowledged, projection=projection), reason=payload.reason)
            resolved = resolve_selected(c, data['reviews'], set(RESOURCE_REASONS) | set(EXCEPTION_REASONS),
                action='MANUAL_ASSIGNED', actor_id=p.id, event_id=eid, revision=ticket['input_revision'],
                effective_hash=effective.effective_data_hash, policy=data['policy'], at=stamp)
            for recipient in sorted({ticket['requester_id'], tech['user_id']}):
                notify(c, recipient, ticket_id, eid, 'MANUAL_ASSIGNED', 'Yêu cầu đã được giao xử lý.')
            return 200, dict(id=ticket_id, assignment_id=aid, technician_id=tech['id'], source='MANUAL',
                ticket_status='ASSIGNED', dispatch_status='ASSIGNED', input_revision=ticket['input_revision'],
                row_version=ticket['row_version'] + 1, remaining_minutes=effective.estimated_minutes,
                due_at=effective.due_at.isoformat(), resolved_review_ids=resolved, exception_reasons=list(exceptions), event_id=eid)

        # mutate discovers workload tickets under state, then locks all tickets,
        # technicians and assignments in the same order as the auto commit adapter.
        return execute(self.engine, self.settings, uid, f'tickets:{ticket_id}:manual-assign', key,
            payload.model_dump(mode='json'), authorize, mutate)
