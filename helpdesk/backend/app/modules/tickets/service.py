from app.modules.analysis.intake.contracts import allowed_database
"""Authorized lifecycle commands using the existing lock/version/idempotency boundary."""
from datetime import timezone
import re

from app.models import now
from app.modules.identity.authorization import require
from app.modules.notifications.service import notify
from app.modules.resources.queries import workload
from app.modules.reviews.service import ensure as ensure_review
from app.modules.tickets import repository
from app.modules.tickets.access import get_ticket
from app.modules.tickets.audit import event
from app.platform.transactions import execute, expected
from app.shared.errors import DomainError

TECHNICIAN_ACTIONS = frozenset(('accept','start','progress','resolve','confirm-information','unable'))
EVENTS = {'accept':'ACCEPTED','start':'STARTED','progress':'PROGRESS_UPDATED',
          'request-info':'INFORMATION_REQUESTED','resolve':'RESOLVED',
          'confirm-close':'CLOSED','confirm-information':'INFORMATION_CONFIRMED','unable':'TECHNICIAN_UNABLE',
          'reopen':'REOPEN_REQUESTED'}


def check_transition(action, ticket, assignment):
    status = ticket['ticket_status']
    accepted = assignment is not None and assignment['accepted_at'] is not None
    allowed = {
        'accept': status == 'ASSIGNED' and assignment is not None and not accepted,
        'start': status == 'ASSIGNED' and accepted,
        'progress': status in ('IN_PROGRESS','WAITING_REQUESTER') and accepted,
        'request-info': (status == 'OPEN' and assignment is None) or (status == 'IN_PROGRESS' and accepted),
        'resolve': status == 'IN_PROGRESS' and accepted,
        'confirm-information': status == 'WAITING_REQUESTER' and accepted,
        'confirm-close': status == 'RESOLVED' and assignment is not None,
        'reopen': status == 'RESOLVED' and assignment is not None,
        'unable': status in ('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER') and assignment is not None,
    }
    if not allowed.get(action,False):
        raise DomainError(409,'INVALID_TICKET_TRANSITION')


def _timestamp(value):
    return value.replace(tzinfo=timezone.utc).isoformat() if value is not None and value.tzinfo is None else value.isoformat() if value is not None else None


def _response(ticket, assignment, *, warnings=(), comment_id=None):
    return {'id':ticket['id'],'ticket_status':ticket['ticket_status'],'dispatch_status':ticket['dispatch_status'],
        'row_version':ticket['row_version'],'input_revision':ticket['input_revision'],
        'assignment_id':assignment['id'] if assignment else None,
        'accepted_at':_timestamp(assignment['accepted_at']) if assignment else None,
        'remaining_minutes':ticket['remaining_minutes'],'due_at':_timestamp(ticket['due_at']),
        'resolved_at':_timestamp(ticket['resolved_at']),'closed_at':_timestamp(ticket['closed_at']),
        'warnings':list(warnings),'comment_id':comment_id}


class LifecycleService:
    def __init__(self, engine, settings, *, clock=now):
        # This delivery is authorized only on exact run-owned test schemas.
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)):
            raise DomainError(503,'LIFECYCLE_TEST_DATABASE_REQUIRED')
        self.engine, self.settings, self.clock = engine, settings, clock

    def command(self, uid, ticket_id, action, key, payload, correlation):
        if action not in EVENTS:
            raise DomainError(422,'INVALID_LIFECYCLE_ACTION')
        with self.engine.connect() as connection:
            hinted_ids = repository.lifecycle_owner_ids(connection,ticket_id)

        def authorize(connection, principal):
            ticket = get_ticket(connection,principal,ticket_id,lock=True)
            assignment = repository.lifecycle_assignment(connection,ticket_id)
            current_ids = (assignment['technician_id'],) if assignment else ()
            if current_ids != hinted_ids:
                # Never acquire a new technician after assignment locks. The
                # client can retry with fresh state using the existing protocol.
                raise DomainError(409,'OWNER_CHANGED')
            if action in TECHNICIAN_ACTIONS:
                require(principal,'ticket.read_assigned')
                if assignment is None or assignment['owner_user_id'] != principal.id:
                    raise DomainError(403,'NOT_CURRENT_TECHNICIAN_OWNER')
            elif action in ('confirm-close', 'reopen'):
                require(principal,'ticket.supplement_own')
                if ticket['requester_id'] != principal.id:
                    raise DomainError(403,'NOT_REQUESTER')
            elif action == 'request-info':
                supervisor = 'dispatch.review' in principal.permissions
                owner = ('ticket.read_assigned' in principal.permissions and assignment is not None
                         and assignment['owner_user_id'] == principal.id)
                if not (supervisor or owner):
                    raise DomainError(403,'FORBIDDEN')
                if assignment is None and not supervisor:
                    raise DomainError(403,'FORBIDDEN')
            return ticket, assignment

        def mutate(connection, principal, context):
            ticket, assignment = context
            expected(ticket,payload.expected_version)
            check_transition(action,ticket,assignment)
            if action in ('confirm-close', 'reopen') and repository.lifecycle_pending_reopen(connection,ticket_id):
                raise DomainError(409,'PENDING_REOPEN')
            at = self.clock()
            if at.tzinfo is not None:
                at = at.astimezone(timezone.utc).replace(tzinfo=None)
            if action == 'reopen':
                from app.modules.reviews import repository as reviews
                review_id = reviews.append_reopen(connection,ticket_id,ticket['input_revision'],ticket['attempt_no'],at)
                repository.lifecycle_update(connection,ticket_id,{},at)
                eid = event(connection,principal.id,'REOPEN_REQUESTED',correlation,ticket_id,
                    before={'ticket_status':'RESOLVED','row_version':ticket['row_version'],'attempt_no':ticket['attempt_no']},
                    after={'review_case_id':review_id,'requested_at':_timestamp(at),'ticket_status':'RESOLVED',
                        'row_version':ticket['row_version']+1,'attempt_no':ticket['attempt_no']},reason=payload.reason)
                for recipient in repository.lifecycle_supervisors(connection):
                    notify(connection,recipient,ticket_id,eid,'REOPEN_REQUEST','Yêu cầu cần xác minh để xử lý lại.')
                return 202, {**_response({**ticket,'row_version':ticket['row_version']+1},assignment),
                    'display_status':'PENDING_REOPEN','review_case_id':review_id,'review_reason':'REOPEN_REQUEST',
                    'requested_at':_timestamp(at),'can_confirm_close':False}
            values, warnings, comment_id = {}, (), None
            before_load = None
            if action == 'progress':
                before_load = next(r for r in workload(connection,at) if r['technician_id'] == assignment['technician_id'])
            if action == 'accept':
                repository.lifecycle_accept(connection,assignment['id'],at)
                assignment = {**assignment,'accepted_at':at}
            elif action == 'start' or action == 'confirm-information':
                values['ticket_status'] = 'IN_PROGRESS'
            elif action == 'progress':
                values['remaining_minutes'] = payload.remaining_minutes
            elif action == 'request-info':
                comment_id = repository.lifecycle_question(connection,ticket_id,principal.id,payload.question,at)
                if ticket['ticket_status'] == 'OPEN':
                    values['dispatch_status'] = 'REVIEW_REQUIRED'
                else:
                    values['ticket_status'] = 'WAITING_REQUESTER'
            elif action == 'resolve':
                values.update(ticket_status='RESOLVED',solution=payload.solution,resolved_at=at,remaining_minutes=0)
            elif action == 'confirm-close':
                values.update(ticket_status='CLOSED',dispatch_status='FINISHED',closed_at=at)
                repository.lifecycle_end_assignment(connection,assignment['id'],at)
            repository.lifecycle_update(connection,ticket_id,values,at)
            updated = {**ticket,**values,'row_version':ticket['row_version']+1,'updated_at':at}
            after_load = None
            if action == 'progress':
                after_load = next(r for r in workload(connection,at) if r['technician_id'] == assignment['technician_id'])
                if after_load['overloaded']:
                    warnings = ('OVERLOAD',)
            after = {'ticket_status':updated['ticket_status'],'dispatch_status':updated['dispatch_status'],
                'row_version':updated['row_version'],'remaining_minutes':updated['remaining_minutes'],
                'assignment_id':assignment['id'] if assignment else None,
                'accepted_at':_timestamp(assignment['accepted_at']) if assignment else None,
                'occurred_at':_timestamp(at),'warnings':list(warnings)}
            if action == 'resolve':
                after['resolution_attempt'] = {'attempt_no':ticket['attempt_no'],'resolved_at':_timestamp(at),
                                              'solution':payload.solution}
            if action == 'start':
                after['attempt_no'] = ticket['attempt_no']
            if action == 'request-info':
                after['public_question_comment_id'] = comment_id
            if action == 'unable':
                after['technician_id'] = assignment['technician_id']
                after['owner_user_id'] = assignment['owner_user_id']
                after['reservation_retained'] = True
            reason = getattr(payload,'reason',None) or getattr(payload,'note',None)
            eid = event(connection,principal.id,EVENTS[action],correlation,ticket_id,
                before={'ticket_status':ticket['ticket_status'],'dispatch_status':ticket['dispatch_status'],
                        'row_version':ticket['row_version'],'remaining_minutes':ticket['remaining_minutes']},
                after=after,reason=reason)
            if action == 'unable':
                ensure_review(connection,ticket_id,ticket['input_revision'],'TECHNICIAN_UNABLE',blocker=True,event_id=eid)
            elif action == 'request-info':
                notify(connection,ticket['requester_id'],ticket_id,eid,'REQUEST_INFO','Yêu cầu cần bổ sung thông tin.')
                if ticket['ticket_status'] == 'OPEN':
                    ensure_review(connection,ticket_id,ticket['input_revision'],'INCOMPLETE_INFO',blocker=True,event_id=eid)
            elif action in ('resolve','start','confirm-information'):
                notify(connection,ticket['requester_id'],ticket_id,eid,EVENTS[action],'Trạng thái yêu cầu đã được cập nhật.')
            elif action == 'confirm-close':
                notify(connection,assignment['owner_user_id'],ticket_id,eid,'CLOSED','Yêu cầu đã được xác nhận đóng.')
            if after_load is not None and after_load['overloaded'] and not before_load['overloaded']:
                recipients = set(repository.lifecycle_supervisors(connection)) | {assignment['owner_user_id']}
                for recipient in sorted(recipients):
                    notify(connection,recipient,ticket_id,eid,'OVERLOAD','Nguồn lực đang vượt tải; cần xem xét.')
            if action == 'resolve' or (action == 'progress' and payload.remaining_minutes < ticket['remaining_minutes']):
                repository.lifecycle_wakeup(connection,eid)
            return 200,_response(updated,assignment,warnings=warnings,comment_id=comment_id)

        return execute(self.engine,self.settings,uid,f'tickets:{ticket_id}:{action}',key,
            payload.model_dump(mode='json'),authorize,mutate,resource=True,
            ticket_ids=(ticket_id,),technician_ids=hinted_ids)


def archive_reopen_attempt(c, ticket, pending, actor_id, correlation, at):
    """Public adapter shared by resume and reassign in their existing transaction."""
    if ticket['resolved_at'] is None or not ticket['solution'] or pending['requested_at'] is None:
        raise DomainError(409, 'RESOLUTION_HISTORY_INCOMPLETE')
    started = repository.resolution_started_at(c,ticket['id'],ticket['attempt_no'])
    event(c,actor_id,'RESOLUTION_ATTEMPT_ARCHIVED',correlation,ticket['id'],after={
        'attempt_no':ticket['attempt_no'], 'started_at':_timestamp(started) if not isinstance(started,str) else started,
        'resolved_at':_timestamp(ticket['resolved_at']),'solution':ticket['solution'],
        'reopen_requested_at':_timestamp(pending['requested_at']),'review_case_id':pending['id']})
