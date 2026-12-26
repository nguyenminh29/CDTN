"""Current candidate read adapter. No solve, lease, job or assignment writes."""
from collections import defaultdict
from datetime import datetime, timezone
import json

from app.modules.dispatch import repository
from app.modules.dispatch.schemas import CandidatePage, CandidateRead
from app.modules.dispatch.snapshot_builder import effective_data, ticket_passes, utc
from app.modules.identity.authorization import principal, require
from app.modules.resources.availability import availability_at
from app.modules.tickets.access import scope
from app.platform.config import APP_ROOT
from app.schemas.configuration import Policy, Taxonomy
from app.schemas.contracts import AnalysisResult
from app.shared.errors import DomainError
from app.shared.hashing import canonical_hash

RESERVED = frozenset(('ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'))


def assess_resource(row, roles, skills, assignments, requirements, policy, at, gate_reasons):
    """Pure read arithmetic; capacity uses this ticket's policy horizon."""
    role = 'TECHNICIAN' in roles
    available, horizon = availability_at(row, row['account_active'], role, at, policy.horizon_minutes)
    reserved = [a for a in assignments if a['technician_id'] == row['id'] and a['ticket_status'] in RESERVED]
    unknown = any(a['remaining_minutes'] is None for a in reserved)
    load = sum(a['remaining_minutes'] or 0 for a in reserved)
    residual = 0 if unknown else max(0, horizon - load)
    slots = max(0, row['max_active'] - len(reserved))
    overloaded = unknown or load > horizon or len(reserved) > row['max_active']
    levels = {s['skill_code']: s['level'] for s in skills}
    mandatory = [s for s in requirements if s['mandatory']]
    reasons = []
    if not available:
        reasons.append('NO_AVAILABLE_TECH')
    if not mandatory or any(not s['skill_active'] for s in mandatory):
        reasons.append('UNKNOWN_SKILL')
    elif any(levels.get(s['skill_code'], 0) < s['min_level'] for s in mandatory):
        reasons.append('NO_SKILL_CANDIDATE')
    minutes = row.get('ticket_minutes')
    if minutes is None or minutes <= 0 or unknown or residual < minutes or overloaded:
        reasons.append('NO_CAPACITY')
    if slots < 1:
        reasons.append('NO_ACTIVE_SLOT')
    return CandidateRead(technician_id=row['id'], user_id=row['user_id'], resource_version=row['resource_version'],
        account_active=row['account_active'], technician_role=role, available=available,
        availability={key: row['availability_json'].get(key) for key in ('timezone', 'weekdays', 'start', 'end', 'leave_from', 'leave_to')},
        skills=tuple(dict(code=s['skill_code'], level=s['level'], verified_by=s['verified_by'], verified_at=utc(s['verified_at'])) for s in skills),
        workload_minutes=load, unknown_remaining=unknown, active_count=len(reserved), capacity_minutes=row['capacity_minutes'],
        horizon_minutes=horizon, residual_minutes=residual, max_active=row['max_active'], slots=slots, overloaded=overloaded,
        resource_eligible=not reasons, eligible_for_auto=not reasons and not gate_reasons, exclusion_reasons=tuple(reasons))


def assess_ticket(ticket, requirements, policy_row, analysis_row, reviews, owner, *, connection=None):
    """Expose ticket gates separately from each technician's resource conditions."""
    gates, policy, analysis = [], None, None
    if ticket['ticket_status'] != 'OPEN':
        gates.append('TICKET_NOT_OPEN')
    if ticket['dispatch_status'] not in ('READY', 'QUEUED'):
        gates.append('DISPATCH_NOT_READY')
    if owner is not None:
        gates.append('EXISTING_OWNER')
    if ticket['priority'] == 'P1_CRITICAL':
        gates.append('CRITICAL')
    if any(r['blocker'] for r in reviews):
        gates.append('REVIEW_BLOCKER')
    if any(r['reason_code'] == 'REOPEN_REQUEST' for r in reviews):
        gates.append('PENDING_REOPEN')
    if not any(r['mandatory'] for r in requirements):
        gates.append('UNKNOWN_SKILL')
    try:
        if policy_row is None or policy_row['status'] not in ('ACTIVE', 'RETIRED'):
            raise ValueError('Missing ticket policy')
        parsed = Policy.model_validate(policy_row['config_json'])
        if parsed.version != policy_row['version'] or canonical_hash(policy_row['config_json']) != policy_row['config_hash']:
            raise ValueError('Policy binding invalid')
        policy = parsed
        taxonomy = Taxonomy.model_validate_json((APP_ROOT / 'configs/taxonomy-v1.json').read_text(encoding='utf-8'))
        if policy.taxonomy_version != taxonomy.version:
            raise ValueError('Taxonomy version mismatch')
        if not ticket['category_active']:
            raise ValueError('Inactive category')
        effective = effective_data(ticket, requirements, policy)
        catalog = {s.code: s.id for s in taxonomy.skills}
        if any(catalog.get(s.code) != s.skill_id for s in effective.required_skills):
            raise ValueError('Requirement catalog mismatch')
        candidate = json.loads((APP_ROOT / 'configs/nlp-candidate-v1.json').read_text(encoding='utf-8'))
        if not ticket_passes(ticket, effective, analysis_row, policy, policy_row['config_hash'], candidate, reviews, connection=connection):
            gates.append('GATE_OR_EFFECTIVE_DATA')
    except (KeyError, ValueError, TypeError):
        gates.append('INCOMPLETE_EFFECTIVE_DATA')
    if analysis_row is not None:
        try:
            raw = AnalysisResult.model_validate(analysis_row['raw_result_json']['analysis'])
            if raw.ticket_id != ticket['id'] or raw.input_revision != ticket['input_revision']:
                raise ValueError('Stale analysis')
            analysis = dict(id=analysis_row['id'], input_revision=raw.input_revision, category=raw.category.value,
                classification_score=raw.classification_score, margin=raw.margin, score_type=raw.score_type,
                category_ranking=[dict(code=r.code.value, score=r.score) for r in raw.category_ranking],
                flags=[r.value for r in raw.flags], review_reasons=[r.value for r in raw.review_reasons])
        except (KeyError, ValueError, TypeError):
            if ticket['information_source'] != 'MANUAL_VALIDATED':
                gates.append('ANALYSIS_NOT_CURRENT')
    return tuple(dict.fromkeys(gates)), policy, analysis


def read_candidates(engine, uid, ticket_id, *, page=1, page_size=20, as_of=None):
    at = utc(as_of or datetime.now(timezone.utc))
    with engine.connect().execution_options(isolation_level='REPEATABLE READ') as c:
        c.exec_driver_sql('SET TRANSACTION READ ONLY')
        c.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
        try:
            version = repository.dispatch_version(c)
            user = principal(c, uid)
            require(user, 'dispatch.review')
            ticket = repository.candidate_ticket(c, ticket_id, scope(user))
            if ticket is None:
                raise DomainError(404, 'TICKET_NOT_FOUND')
            policy_row = repository.candidate_policy(c, ticket['policy_version_id'])
            requirements = repository.requirements(c, (ticket_id,))
            review_rows = repository.review_rows(c, (ticket_id,))
            owner = repository.candidate_owner(c, ticket_id)
            analyses = repository.analysis_rows(c, (ticket['current_analysis_id'],)) if ticket['current_analysis_id'] else []
            gate_reasons, policy, analysis = assess_ticket(ticket, requirements, policy_row, analyses[0] if analyses else None, review_rows, owner, connection=c)
            resources = repository.resource_rows(c, 1)
            roles, skills = defaultdict(list), defaultdict(list)
            for row in repository.role_rows(c, [r['user_id'] for r in resources]):
                roles[row['user_id']].append(row['role_code'])
            for row in repository.technician_skill_rows(c, [r['id'] for r in resources]):
                skills[row['technician_id']].append(row)
            assignments = repository.existing_assignments(c, 1)
            # Missing/invalid policy is explicit; never substitute the ACTIVE policy.
            items = []
            if policy is not None:
                items = [assess_resource({**dict(r), 'ticket_minutes': ticket['estimated_minutes']}, roles[r['user_id']],
                    skills[r['id']], assignments, requirements, policy, at, gate_reasons) for r in resources]
            fields = ('id', 'code', 'title', 'description', 'ticket_status', 'dispatch_status', 'input_revision', 'row_version',
                'category_code', 'impact', 'urgency', 'priority', 'estimated_minutes', 'remaining_minutes',
                'due_at', 'information_source', 'validated_revision', 'validated_by', 'validated_at')
            public = {key: utc(ticket[key]) if key in ('due_at', 'validated_at') and ticket[key] else ticket[key] for key in fields}
            public['required_skills'] = [dict(code=r['skill_code'], min_level=r['min_level'], mandatory=r['mandatory'],
                input_revision=r['input_revision'], active=r['skill_active'], source=r['source'], evidence=r['evidence'],
                skill_id=r['skill_id'], importance=r['importance']) for r in requirements]
            policy_read = dict(id=policy_row['id'], version=policy_row['version'], status=policy_row['status'],
                row_version=policy_row['row_version'], config_hash=policy_row['config_hash'], horizon_minutes=policy.horizon_minutes) if policy_row and policy else None
            owner_read = {key: utc(value) if key in ('assigned_at', 'accepted_at') and value else value for key, value in owner.items()} if owner else None
            reviews = tuple(dict(id=r['id'], input_revision=r['input_revision'], reason_code=r['reason_code'],
                blocker=r['blocker'], status=r['status'], created_at=utc(r['created_at'])) for r in review_rows)
            return CandidatePage(items=tuple(items[(page - 1) * page_size:page * page_size]), total=len(items), page=page,
                page_size=page_size, as_of=at, dispatch_version=version, ticket=public, policy=policy_read,
                analysis=analysis, assignment=owner_read, gate_reasons=gate_reasons, review_cases=reviews,
                form_options=repository.form_catalog(c))
        finally:
            c.rollback()
