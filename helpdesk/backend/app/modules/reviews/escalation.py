from app.modules.analysis.intake.contracts import allowed_database
"""Escalation records responsibility without changing technician ownership."""
import re

from app.models import now
from app.modules.identity.authorization import require
from app.modules.notifications.service import notify
from app.modules.reviews import repository
from app.modules.tickets import repository as tickets
from app.modules.tickets.access import get_ticket
from app.modules.tickets.audit import event
from app.modules.tickets.corrections import utc
from app.platform.transactions import execute, expected
from app.shared.errors import DomainError


class EscalationService:
    def __init__(self, engine, settings, *, clock=now):
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)):
            raise DomainError(503, 'ESCALATION_TEST_DATABASE_REQUIRED')
        self.engine, self.settings, self.clock = engine, settings, clock

    def command(self, uid, ticket_id, key, payload, correlation):
        if str(payload.action) != 'ESCALATE' or payload.resolved_reasons:
            raise DomainError(422, 'ESCALATION_ACTION_REQUIRED')
        with self.engine.connect() as c:
            owner_ids = tickets.lifecycle_owner_ids(c, ticket_id)

        def authorize(c, p):
            require(p, 'dispatch.review')
            ticket = get_ticket(c, p, ticket_id, lock=True)
            owner = tickets.lifecycle_assignment(c, ticket_id)
            if ((owner['technician_id'],) if owner else ()) != owner_ids:
                raise DomainError(409, 'OWNER_CHANGED')
            return ticket, owner

        def mutate(c, p, context):
            ticket, owner = context
            expected(ticket, payload.expected_version)
            if ticket['ticket_status'] == 'CLOSED':
                raise DomainError(409, 'INVALID_TICKET_TRANSITION')
            at = utc(self.clock())
            cases = repository.current_cases(c, ticket_id)
            ids = repository.supervise_escalation(c, cases, p.id)
            stamp = at.replace(tzinfo=None)
            tickets.lifecycle_update(c, ticket_id, {}, stamp)
            decision = dict(action='ESCALATE', target=payload.escalation_target, reason=payload.reason,
                assignment_id=owner['id'] if owner else None,
                technician_id=owner['technician_id'] if owner else None,
                owner_user_id=owner['owner_user_id'] if owner else None,
                owner_at_decision=dict(assignment_id=owner['id'], technician_id=owner['technician_id'],
                    user_id=owner['owner_user_id']) if owner else None,
                review_ids=ids, occurred_at=at.isoformat(), row_version=ticket['row_version'] + 1)
            eid = event(c, p.id, 'ESCALATED', correlation, ticket_id,
                before=dict(ticket_status=ticket['ticket_status'], row_version=ticket['row_version']),
                after=decision, reason=payload.reason)
            recipients = set(repository.supervisors(c))
            if owner:
                recipients.add(owner['owner_user_id'])
            for recipient in sorted(recipients):
                notify(c, recipient, ticket_id, eid, 'ESCALATED', 'Yêu cầu cần tăng mức giám sát và xử lý.')
            return 200, dict(id=ticket_id, ticket_status=ticket['ticket_status'],
                dispatch_status=ticket['dispatch_status'], row_version=ticket['row_version'] + 1,
                action='ESCALATE', escalation_target=payload.escalation_target,
                assignment_id=decision['assignment_id'], event_id=eid)

        # Both HTTP routes share one operation/key namespace and receipt.
        return execute(self.engine, self.settings, uid, f'tickets:{ticket_id}:escalate', key,
            payload.model_dump(mode='json'), authorize, mutate,
            ticket_ids=(ticket_id,), technician_ids=owner_ids)
