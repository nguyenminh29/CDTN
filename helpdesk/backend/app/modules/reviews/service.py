from app.modules.analysis.intake.contracts import allowed_database
"""Deduplicated reviews/notifications in the command's transaction."""
from app.modules.notifications.service import notify
from app.modules.reviews import repository
from app.modules.tickets.audit import event

RESOURCE_REASONS = ('NO_SKILL_CANDIDATE','NO_AVAILABLE_TECH','NO_CAPACITY','NO_ACTIVE_SLOT','DEFERRED_BY_BATCH')


def ensure_sla_alert(c, ticket, key, level, identity, *, blocker, at):
    from datetime import timezone
    from app.shared.hashing import canonical_hash
    from app.shared.errors import DomainError
    correlation = 'sla-alert:' + canonical_hash(key)[:54]
    case = repository.sla_case(c, key)
    if case is not None:
        origin = repository.sla_origin(c, ticket['id'], correlation)
        if origin is None:
            raise DomainError(409, 'SLA_ALERT_RECEIPT_INVALID')
        if case['status'] == 'RESOLVED' and (case['resolution_json'] or {}).get('action') == 'SLA_MONITOR_CLEARED':
            event(c, None, 'SLA_REVIEW_REOPENED', correlation, ticket['id'],
                before={'review_case_id': case['id'], 'resolution': case['resolution_json']},
                after={'deadline_identity': identity, 'level': level}, source='WORKER')
            repository.reopen_case(c, case['id'], blocker)
            return case['id'], origin, True
        return case['id'], origin, False
    reason = 'SLA_BREACHED' if level == 'BREACHED' else 'SLA_RISK'
    rid = repository.append_sla(c, ticket['id'], ticket['input_revision'], reason, blocker, key, at)
    iso = lambda value: value.replace(tzinfo=timezone.utc).isoformat() if value else None
    eid = event(c, None, 'SLA_DEADLINE_' + ('BREACHED' if level == 'BREACHED' else 'WARNING'), correlation,
        ticket['id'], after=dict(review_case_id=rid, deadline_identity=identity, level=level,
            due_at=iso(ticket['due_at']), observed_at=iso(at), monitor_kind='DEADLINE_CLOCK',
            warning_minutes=ticket['warning_minutes'],
            pending_reopen=ticket['pending_reopen'], reopen_requested_at=iso(ticket['reopen_requested_at']),
            owner_assignment_id=ticket['owner_assignment_id'], owner_user_id=ticket['owner_user_id'], blocker=blocker), source='WORKER')
    return rid, eid, True


def clear_sla_alerts(c, ticket, *, keep_key, at, action):
    from datetime import timezone
    resolution = dict(action=action, reason='Deadline level changed or current demand ended',
        observed_at=at.replace(tzinfo=timezone.utc).isoformat())
    rows = repository.clear_sla(c, ticket['id'], keep_key, resolution, at)
    if rows:
        event(c, None, 'SLA_MONITOR_CLEARED', 'sla-clear:' + str(ticket['id']), ticket['id'],
            before={'review_case_ids': [r['id'] for r in rows]}, after=resolution, source='WORKER')
    return rows


def open_blockers(c, ticket_id):
    return repository.open_blockers(c, ticket_id)


def ensure(c, ticket_id, revision, reason, *, blocker, event_id):
    key = f'ticket:{ticket_id}:reason:{reason}:revision:{revision}'
    existing = repository.get(c, key)
    if existing is not None:
        closed = repository.closed_case(c, existing)
        if closed is None:
            return existing
        trigger = repository.triggering_event(c, event_id)
        event(c, trigger['actor_id'], 'REVIEW_REOPENED', trigger['correlation_id'], ticket_id,
            before={'review_id': existing, 'resolution': closed['resolution_json']},
            after={'reason_code': str(reason), 'trigger_event_id': event_id}, source=trigger['source'])
        repository.reopen_case(c, existing, blocker)
        review_id = existing
    else:
        review_id = repository.append(c, ticket_id, revision, str(reason), blocker, key)
    for user_id in repository.supervisors(c):
        notify(c, user_id, ticket_id, event_id, str(reason), 'Ticket cần IT xem xét: ' + str(reason))
    return review_id


def ensure_dispatch(c, ticket_id, revision, reason, *, blocker, run_id):
    key = f'ticket:{ticket_id}:reason:{reason}:revision:{revision}'
    previous = repository.get(c, key)
    if previous is not None:
        return previous
    eid = event(c, None, 'DISPATCH_QUEUED' if not blocker else 'DISPATCH_REVIEW_REQUIRED',
        'dispatch:'+run_id, ticket_id, after={'reason_code':str(reason),'blocker':blocker}, source='WORKER')
    return ensure(c, ticket_id, revision, reason, blocker=blocker, event_id=eid)


def close_resources(c, ticket_id, revision, *, event_id, run_id, at):
    return repository.close_resources(c, ticket_id, revision, RESOURCE_REASONS,
        resolution={'action':'AUTO_ASSIGNED','event_id':event_id,'run_id':run_id}, at=at)


def resolve_selected(c, cases, reasons, **context):
    return repository.resolve_cases(c, cases, reasons, **context)




class ReviewService:
    def __init__(self, engine, settings, *, clock=None):
        import re
        from app.models import now
        from app.shared.errors import DomainError
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)):
            raise DomainError(503, 'REVIEW_TEST_DATABASE_REQUIRED')
        self.engine, self.settings, self.clock = engine, settings, clock or now

    def command(self, uid, ticket_id, key, payload, correlation):
        if str(payload.action) == 'RESUME_REOPEN':
            return self.resume_reopen(uid, ticket_id, key, payload, correlation)
        if str(payload.action) == 'ESCALATE':
            from app.modules.reviews.escalation import EscalationService
            return EscalationService(self.engine, self.settings, clock=self.clock).command(
                uid, ticket_id, key, payload, correlation)
        from app.modules.identity.authorization import require
        from app.modules.tickets import corrections, repository as tickets
        from app.modules.tickets.access import get_ticket
        from app.platform.transactions import execute, expected
        from app.schemas.configuration import Policy
        from app.shared.errors import DomainError
        from app.shared.hashing import canonical_hash

        if str(payload.action) not in ('CORRECT', 'VALIDATE', 'CORRECT_AND_VALIDATE'):
            raise DomainError(422, 'REVIEW_ACTION_NOT_IMPLEMENTED',
                reasons=('USE_REQUEST_INFO_ENDPOINT',) if str(payload.action) == 'REQUEST_INFO' else ())
        with self.engine.connect() as c:
            owner_ids = tickets.lifecycle_owner_ids(c, ticket_id)

        def authorize(c, p):
            require(p, 'dispatch.review')
            ticket = get_ticket(c, p, ticket_id, lock=True)
            assignment = tickets.lifecycle_assignment(c, ticket_id)
            if ((assignment['technician_id'],) if assignment else ()) != owner_ids:
                raise DomainError(409, 'OWNER_CHANGED')
            return dict(ticket), assignment

        def mutate(c, p, context):
            ticket, assignment = context
            expected(ticket, payload.expected_version)
            from app.modules.reviews.transitions import review_command_allowed
            pending_reopen = (tickets.lifecycle_pending_reopen(c, ticket_id)
                              if ticket['ticket_status'] == 'RESOLVED' else False)
            if not review_command_allowed(ticket['ticket_status'], payload.action,
                    has_owner=assignment is not None, pending_reopen=pending_reopen,
                    changes=payload.changes, resolved_reasons=payload.resolved_reasons):
                raise DomainError(409, 'INVALID_TICKET_TRANSITION')
            policy_row = tickets.analysis_policy(c, ticket['policy_version_id'])
            if (policy_row is None or policy_row['status'] not in ('ACTIVE', 'RETIRED')
                    or canonical_hash(policy_row['config_json']) != policy_row['config_hash']):
                raise DomainError(409, 'POLICY_BINDING_INVALID')
            try:
                policy = Policy.model_validate(policy_row['config_json'])
            except ValueError:
                raise DomainError(409, 'POLICY_BINDING_INVALID') from None
            if policy.version != policy_row['version']:
                raise DomainError(409, 'POLICY_BINDING_INVALID')
            catalog = tickets.correction_catalog(c)
            ticket['category_code'] = next((code for code, identity in catalog['categories'].items()
                if identity == ticket['category_id']), None)
            cases = repository.current_cases(c, ticket_id)
            reasons = tuple(str(r) for r in payload.resolved_reasons)
            if len(set(reasons)) != len(reasons) or set(reasons) - {r['reason_code'] for r in cases}:
                raise DomainError(422, 'INVALID_RESOLVED_REASONS')
            at = corrections.utc(self.clock()).replace(tzinfo=None)
            validate = str(payload.action) in ('VALIDATE', 'CORRECT_AND_VALIDATE')
            previous_requirements = tickets.correction_requirements(c, ticket_id)
            fields, requirements, input_changed = corrections.prepare(ticket,
                previous_requirements, policy, payload.changes,
                validate=validate, actor_id=p.id, at=at, catalog=catalog)
            allowed = corrections.INFORMATION_REASONS | ({'CRITICAL'} if fields['priority'] != 'P1_CRITICAL' else set())
            if set(reasons) - allowed:
                raise DomainError(422, 'REASON_REQUIRES_EXCEPTION_DECISION', reasons=tuple(sorted(set(reasons) - allowed)))
            if 'OTHER' in reasons and fields['category_id'] == catalog['categories'].get('OTHER'):
                raise DomainError(422, 'INCOMPLETE_EFFECTIVE_DATA')
            unresolved = [r['reason_code'] for r in cases if (r['blocker'] or r['reason_code'] == 'CRITICAL') and r['reason_code'] not in reasons]
            fields['dispatch_status'] = ('READY' if validate and not unresolved and fields['priority'] != 'P1_CRITICAL'
                else 'REVIEW_REQUIRED') if assignment is None else 'ASSIGNED'
            eid = event(c, p.id, 'REVIEW_' + str(payload.action), correlation, ticket_id,
                before={**{k: ticket[k] for k in ('input_revision', 'row_version', 'effective_data_hash', 'information_source',
                    'category_id', 'impact', 'urgency', 'priority', 'estimated_minutes', 'remaining_minutes', 'validated_revision', 'validated_by')},
                    'required_skills': [dict(r) for r in previous_requirements]},
                after={**{k: fields[k] for k in ('input_revision', 'effective_data_hash', 'information_source', 'priority',
                    'category_id', 'impact', 'urgency', 'estimated_minutes', 'dispatch_status', 'validated_revision', 'validated_by')}, 'row_version': ticket['row_version'] + 1,
                    'resolved_reasons': list(reasons), 'policy_version_id': policy_row['id'],
                    'policy_version': policy.version, 'policy_hash': policy_row['config_hash'],
                    'before_due_at': corrections.utc(ticket['due_at']).isoformat() if ticket['due_at'] else None,
                    'due_at': corrections.utc(fields['due_at']).isoformat(),
                    'required_skills': [r.model_dump(mode='json') for r in requirements],
                    'assignment_id': assignment['id'] if assignment else None}, reason=payload.reason)
            resolved_ids = resolve_selected(c, cases, reasons, action=str(payload.action), actor_id=p.id, event_id=eid,
                revision=fields['input_revision'], effective_hash=fields['effective_data_hash'], policy=policy_row, at=at)
            corrections.persist(c, ticket_id, fields, requirements, at)
            if assignment is not None and payload.changes is not None:
                ensure(c, ticket_id, fields['input_revision'], 'DATA_CHANGED_AFTER_ASSIGNMENT', blocker=True, event_id=eid)
                notify(c, assignment['owner_user_id'], ticket_id, eid, 'DATA_CHANGED_AFTER_ASSIGNMENT',
                    'Thông tin điều phối đã thay đổi; giữ người phụ trách và phần việc còn lại.')
            if fields['priority'] == 'P1_CRITICAL':
                ensure(c, ticket_id, fields['input_revision'], 'CRITICAL', blocker=True, event_id=eid)
            if input_changed and not validate:
                tickets.correction_analyze(c, ticket_id, fields['input_revision'], policy_row['config_hash'])
            if fields['dispatch_status'] == 'READY':
                tickets.lifecycle_wakeup(c, eid)
            return 200, dict(id=ticket_id, ticket_status=ticket['ticket_status'], dispatch_status=fields['dispatch_status'],
                row_version=ticket['row_version'] + 1, input_revision=fields['input_revision'],
                information_source=fields['information_source'], effective_data_hash=fields['effective_data_hash'],
                validated_revision=fields['validated_revision'], policy_version=policy.version,
                due_at=corrections.utc(fields['due_at']).isoformat(), resolved_reasons=list(reasons),
                resolved_review_ids=resolved_ids, remaining_blockers=list(repository.open_blockers(c, ticket_id)), event_id=eid)

        return execute(self.engine, self.settings, uid, f'tickets:{ticket_id}:review-decision', key,
            payload.model_dump(mode='json'), authorize, mutate, ticket_ids=(ticket_id,), technician_ids=owner_ids)

    def resume_reopen(self, uid, ticket_id, key, payload, correlation):
        from app.modules.dispatch import repository as dispatch
        from app.modules.dispatch.manual_assignment import eligible
        from app.modules.identity.authorization import require
        from app.modules.tickets import repository as tickets
        from app.modules.tickets.access import get_ticket
        from app.modules.tickets.corrections import EXCEPTION_REASONS, utc
        from app.modules.tickets.service import archive_reopen_attempt
        from app.platform.transactions import execute, expected
        from app.shared.errors import DomainError

        operation = f'tickets:{ticket_id}:review-decision'

        def authorize(c, p):
            require(p, 'dispatch.review')
            visible = get_ticket(c,p,ticket_id)
            data = dispatch.manual_inputs(c,ticket_id,visible['policy_version_id'])
            owner = next((a for a in data['assignments'] if a['ticket_id'] == ticket_id),None)
            receipt = dispatch.reassignment_receipt(c,uid,operation,key)
            # Other actions share this operation. Only resume receipts carry an
            # owner fence; payload hash checking remains in platform.execute.
            if receipt and receipt.get('action') == 'RESUME_REOPEN' and (owner is None
                    or owner['id'] != receipt['assignment_id'] or owner['technician_id'] != receipt['technician_id']):
                raise DomainError(409,'OWNER_CHANGED')
            return data, owner

        def mutate(c, p, context):
            data, owner = context
            ticket = data['tickets'][0]
            expected(ticket,payload.expected_version)
            pending = next((r for r in data['reviews'] if r['reason_code'] == 'REOPEN_REQUEST'),None)
            if ticket['ticket_status'] != 'RESOLVED' or owner is None or pending is None or owner['accepted_at'] is None:
                raise DomainError(409,'RESUME_REQUIRES_PENDING_REOPEN')
            if payload.remaining_minutes is None or payload.remaining_minutes <= 0 or not payload.reason.strip():
                raise DomainError(422,'REOPEN_CONFIRMATION_REQUIRED')
            at = utc(self.clock())
            effective, tech, exceptions, projection = eligible(data,owner['technician_id'],at,
                remaining_minutes=payload.remaining_minutes,released_ticket_id=ticket_id,
                handled_reasons={'REOPEN_REQUEST'})
            stamp = at.replace(tzinfo=None)
            archive_reopen_attempt(c,ticket,pending,p.id,correlation,stamp)
            tickets.lifecycle_update(c,ticket_id,dict(ticket_status='IN_PROGRESS',dispatch_status='ASSIGNED',
                remaining_minutes=payload.remaining_minutes,attempt_no=ticket['attempt_no']+1,
                resolved_at=None,solution=None),stamp)
            eid = event(c,p.id,'RESUME_REOPEN',correlation,ticket_id,
                before=dict(ticket_status='RESOLVED',row_version=ticket['row_version'],
                    attempt_no=ticket['attempt_no'],assignment_id=owner['id']),
                after=dict(ticket_status='IN_PROGRESS',row_version=ticket['row_version']+1,
                    attempt_no=ticket['attempt_no']+1,assignment_id=owner['id'],technician_id=tech['id'],
                    remaining_minutes=payload.remaining_minutes,requested_at=utc(pending['requested_at']).isoformat(),
                    review_case_id=pending['id'],occurred_at=at.isoformat(),
                    effective_data_hash=effective.effective_data_hash,input_revision=ticket['input_revision'],
                    policy_version_id=data['policy']['id'],policy_hash=data['policy']['config_hash'],
                    due_at=effective.due_at.isoformat(),resource_version=tech['resource_version'],
                    exception_reasons=list(exceptions),projection=projection),reason=payload.reason)
            # The explicit action and required reason record the Supervisor's
            # exception decision. ReviewDecision's existing wire type is intact.
            resolved = resolve_selected(c,data['reviews'],set(RESOURCE_REASONS)|set(EXCEPTION_REASONS)|{'REOPEN_REQUEST'},
                action='RESUME_REOPEN',actor_id=p.id,event_id=eid,revision=ticket['input_revision'],
                effective_hash=effective.effective_data_hash,policy=data['policy'],at=stamp)
            for recipient in sorted({ticket['requester_id'],tech['user_id']}):
                notify(c,recipient,ticket_id,eid,'RESUME_REOPEN','Yêu cầu đã được tiếp tục xử lý.')
            return 200,dict(id=ticket_id,action='RESUME_REOPEN',assignment_id=owner['id'],technician_id=tech['id'],
                ticket_status='IN_PROGRESS',dispatch_status='ASSIGNED',row_version=ticket['row_version']+1,
                input_revision=ticket['input_revision'],attempt_no=ticket['attempt_no']+1,
                remaining_minutes=payload.remaining_minutes,requested_at=utc(pending['requested_at']).isoformat(),
                due_at=effective.due_at.isoformat(),resolved_review_ids=resolved,event_id=eid)

        return execute(self.engine,self.settings,uid,operation,key,payload.model_dump(mode='json'),authorize,mutate)


def supersede_prior_information(c,ticket,proof,policy):
    """Approved: untouched old-revision information only, never inquiry/critical/SLA."""
    if not proof['accepted']:
        return ()
    allowed={'AMBIGUOUS','LOW_SCORE','LOW_MARGIN','OTHER','INCOMPLETE_INFO','UNKNOWN_SKILL','POSSIBLE_MULTI_ISSUE'}
    cases=[r for r in repository.current_cases(c,ticket['id']) if r['input_revision']<ticket['input_revision']
        and r['reason_code'] in allowed and r['owner_supervisor_id'] is None]
    if not cases:
        return ()
    from app.models import now
    eid=event(c,None,'INTAKE_INFORMATION_REFRESHED',f'intake:{ticket["id"]}:{ticket["input_revision"]}',ticket['id'],
        after={'superseded_review_ids':[r['id'] for r in cases],'input_revision':ticket['input_revision'],
               'effective_data_hash':proof['effective']['effective_data_hash']},source='WORKER')
    return resolve_selected(c,cases,{r['reason_code'] for r in cases},action='CURRENT_REVISION_INTAKE',actor_id=None,
        event_id=eid,revision=ticket['input_revision'],effective_hash=proof['effective']['effective_data_hash'],policy=policy,at=now())
