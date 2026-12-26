from app.modules.analysis.intake.contracts import allowed_database
"""Atomic reassignment; old ownership is retained until all checks succeed."""
import re

from app.models import now
from app.modules.dispatch import repository
from app.modules.dispatch.manual_assignment import eligible
from app.modules.identity.authorization import require
from app.modules.notifications.service import notify
from app.modules.reviews.service import RESOURCE_REASONS, resolve_selected
from app.modules.tickets.access import get_ticket
from app.modules.tickets.audit import event
from app.modules.tickets.corrections import EXCEPTION_REASONS, utc
from app.platform.transactions import execute, expected
from app.shared.errors import DomainError

REASSIGN_REASONS = frozenset(('TECHNICIAN_UNABLE', 'DATA_CHANGED_AFTER_ASSIGNMENT', 'OVERLOAD'))


class ReassignmentService:
    def __init__(self, engine, settings, *, clock=now):
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)):
            raise DomainError(503, 'REASSIGN_TEST_DATABASE_REQUIRED')
        self.engine, self.settings, self.clock = engine, settings, clock

    def command(self, uid, ticket_id, key, payload, correlation):
        operation = f'tickets:{ticket_id}:reassign'

        def authorize(c, p):
            require(p, 'dispatch.reassign')
            visible = get_ticket(c, p, ticket_id)
            # The singleton is already held. Discover and lock ALL workload
            # tickets before any technicians/assignments, as in auto commit.
            data = repository.manual_inputs(c, ticket_id, visible['policy_version_id'])
            owner = next((a for a in data['assignments'] if a['ticket_id'] == ticket_id), None)
            receipt = repository.reassignment_receipt(c, uid, operation, key)
            if receipt and (owner is None or owner['id'] != receipt['assignment_id']
                    or owner['technician_id'] != receipt['technician_id']):
                raise DomainError(409, 'OWNER_CHANGED')
            return data, owner

        def mutate(c, p, context):
            data, old = context
            ticket = data['tickets'][0]
            expected(ticket, payload.expected_version)
            pending = next((r for r in data['reviews'] if r['reason_code'] == 'REOPEN_REQUEST'), None)
            reopening = ticket['ticket_status'] == 'RESOLVED' and pending is not None
            if old is None or (not reopening and ticket['ticket_status'] not in ('ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER')):
                raise DomainError(409, 'REASSIGN_REQUIRES_ACTIVE_WORK')
            at = utc(self.clock())  # Time is read after every lock wait.
            effective, tech, exceptions, projection = eligible(data, payload.technician_id, at,
                remaining_minutes=payload.remaining_minutes, released_ticket_id=ticket_id,
                handled_reasons=REASSIGN_REASONS | ({'REOPEN_REQUEST'} if reopening else set()))
            if exceptions and not payload.risk_acknowledged:
                raise DomainError(422, 'RISK_ACKNOWLEDGEMENT_REQUIRED', reasons=exceptions)
            stamp = at.replace(tzinfo=None)
            old_user = next(r['user_id'] for r in data['resources'] if r['id'] == old['technician_id'])
            if reopening:
                from app.modules.tickets.service import archive_reopen_attempt
                archive_reopen_attempt(c,ticket,pending,p.id,correlation,stamp)
            repository.end_reassigned(c, old['id'], stamp)
            aid = repository.append_assignment(c, dict(ticket_id=ticket_id, technician_id=tech['id'],
                source='MANUAL', assigned_by=p.id, reason=payload.reason, run_id=None,
                policy_version_id=data['policy']['id'], input_revision=ticket['input_revision'],
                resource_version=tech['resource_version'], assigned_at=stamp))
            repository.assign_ticket(c, ticket_id, payload.remaining_minutes, stamp, reopening=reopening)
            old_summary = dict(id=old['id'], technician_id=old['technician_id'],
                accepted_at=utc(old['accepted_at']).isoformat() if old['accepted_at'] else None,
                ended_at=at.isoformat(), end_reason='REASSIGNED')
            new_summary = dict(id=aid, technician_id=tech['id'], accepted_at=None, ended_at=None,
                assigned_at=at.isoformat(), source='MANUAL')
            eid = event(c, p.id, 'REASSIGNED', correlation, ticket_id,
                before=dict(assignment_id=old['id'], technician_id=old['technician_id'], owner_user_id=old_user,
                    ticket_status=ticket['ticket_status'], remaining_minutes=ticket['remaining_minutes'],
                    row_version=ticket['row_version']),
                after=dict(old_assignment=old_summary, new_assignment=new_summary, ticket_status='ASSIGNED',
                    row_version=ticket['row_version'] + 1, remaining_minutes=payload.remaining_minutes,
                    attempt_no=ticket['attempt_no'] + int(reopening),
                    reopen_requested_at=utc(pending['requested_at']).isoformat() if reopening else None,
                    review_case_id=pending['id'] if reopening else None,
                    effective_data_hash=effective.effective_data_hash, input_revision=ticket['input_revision'],
                    policy_version_id=data['policy']['id'], policy_version=effective.policy_version,
                    policy_hash=data['policy']['config_hash'], due_at=effective.due_at.isoformat(),
                    resource_version=tech['resource_version'], risk_acknowledged=payload.risk_acknowledged,
                    exception_reasons=list(exceptions), projection=projection), reason=payload.reason)
            resolved = resolve_selected(c, data['reviews'], set(RESOURCE_REASONS) | set(EXCEPTION_REASONS) | REASSIGN_REASONS
                | ({'REOPEN_REQUEST'} if reopening else set()),
                action='REASSIGNED', actor_id=p.id, event_id=eid, revision=ticket['input_revision'],
                effective_hash=effective.effective_data_hash, policy=data['policy'], at=stamp)
            for recipient in sorted({ticket['requester_id'], old_user, tech['user_id']}):
                notify(c, recipient, ticket_id, eid, 'REASSIGNED', 'Yêu cầu đã được giao lại; nhân viên cần nhận việc.')
            return 200, dict(id=ticket_id, assignment_id=aid, old_assignment=old_summary, new_assignment=new_summary,
                technician_id=tech['id'], ticket_status='ASSIGNED', dispatch_status='ASSIGNED',
                row_version=ticket['row_version'] + 1, input_revision=ticket['input_revision'],
                remaining_minutes=payload.remaining_minutes, due_at=effective.due_at.isoformat(),
                attempt_no=ticket['attempt_no'] + int(reopening),
                requested_at=utc(pending['requested_at']).isoformat() if reopening else None,
                resolved_review_ids=resolved, event_id=eid)

        return execute(self.engine, self.settings, uid, operation, key,
            payload.model_dump(mode='json'), authorize, mutate)
