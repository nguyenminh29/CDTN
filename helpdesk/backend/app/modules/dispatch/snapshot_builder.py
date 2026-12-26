"""DB-to-contract adapter. Every query uses the caller's single consistent read."""
from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
import hashlib
import json
from typing import Any, Mapping
from zoneinfo import ZoneInfo

from sqlalchemy.engine import Connection

from app.modules.analysis.configuration import analysis_hash
from app.modules.dispatch import repository
from app.modules.dispatch.contracts import DispatchFailure, SnapshotBundle
from app.modules.resources.availability import availability_at
from app.nlp.policy import evaluate_gate
from app.platform.config import APP_ROOT
from app.schemas.configuration import Policy, Taxonomy
from app.schemas.contracts import (AnalysisResult, DispatchSnapshot, EffectiveTicketData,
    ExistingAssignment, RequiredSkill, SkillAssessment, SnapshotTicket, TechnicianResource, ValidationMarker)
from app.schemas.enums import Priority, Role
from app.shared.hashing import canonical_hash


def utc(value: datetime | None) -> datetime | None:
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


def effective_data(ticket: Mapping[str, Any], rows, policy: Policy) -> EffectiveTicketData:
    requirements = []
    for row in rows:
        if row['input_revision'] != ticket['input_revision'] or not row['skill_active']:
            raise ValueError('Requirement revision/catalog invalid')
        requirements.append(RequiredSkill(skill_id=row['skill_id'], code=row['skill_code'],
            min_level=row['min_level'], mandatory=row['mandatory'], importance=row['importance'],
            source=row['source'], evidence=row['evidence']))
    marker = None
    if ticket['information_source'] == 'MANUAL_VALIDATED':
        marker = ValidationMarker(input_revision=ticket['validated_revision'],
            effective_data_hash=ticket['effective_data_hash'], validated_by=ticket['validated_by'],
            validated_at=utc(ticket['validated_at']))
    elif any(ticket[key] is not None for key in ('validated_revision', 'validated_by', 'validated_at')):
        raise ValueError('Unexpected validation on NLP data')
    return EffectiveTicketData(category=ticket['category_code'], required_skills=tuple(requirements),
        impact=ticket['impact'], urgency=ticket['urgency'], priority=ticket['priority'],
        estimated_minutes=ticket['estimated_minutes'], due_at=utc(ticket['due_at']),
        policy_version=policy.version, input_revision=ticket['input_revision'],
        row_version=ticket['row_version'], information_source=ticket['information_source'],
        effective_data_hash=ticket['effective_data_hash'], validation=marker)


def ticket_passes(ticket, effective, analysis, policy, policy_hash, candidate, open_reviews, *, connection=None) -> bool:
    # Persisted READY is necessary, but never substitutes for current evidence.
    if effective.priority == Priority.P1_CRITICAL or any(
            row['blocker'] or row['reason_code'] == 'CRITICAL' for row in open_reviews):
        return False
    if effective.information_source == 'STRUCTURED_INTAKE':
        if connection is None or analysis is None:
            return False
        from app.modules.analysis.intake.repository import gate_record
        from app.modules.analysis.intake.gate import persisted_passes
        return persisted_passes(ticket,effective,analysis,policy,policy_hash,gate_record(connection,analysis['id']))
    if effective.information_source == 'MANUAL_VALIDATED':
        return bool(effective.validation)  # DTO binds actor/revision/current effective hash.
    if analysis is None or analysis['ticket_id'] != ticket['id'] or analysis['input_revision'] != ticket['input_revision']:
        return False
    if analysis['config_hash'] != analysis_hash(policy_hash):
        return False
    original = AnalysisResult.model_validate(analysis['raw_result_json']['analysis'])
    if original.versions.model_dump(mode='json') != candidate['versions']:
        return False
    if original.input_revision != effective.input_revision or original.ticket_id != ticket['id']:
        return False
    persisted = EffectiveTicketData.model_validate(analysis['raw_result_json']['policy_result']['effective_data'])
    if persisted.effective_data_hash != effective.effective_data_hash:
        return False
    thresholds = candidate['thresholds']
    if (original.classification_score is None or original.classification_score < thresholds['tau_score']
            or original.margin is None or original.margin < thresholds['tau_margin']):
        return False
    return evaluate_gate(original, effective, policy).auto_ready


def resource(row, roles, skill_rows, at, horizon) -> TechnicianResource:
    cfg = row['availability_json']
    zone = ZoneInfo(cfg['timezone'])
    local = at.astimezone(zone)
    start = datetime.combine(local.date(), time.fromisoformat(cfg['start']), zone).astimezone(timezone.utc)
    end = datetime.combine(local.date(), time.fromisoformat(cfg['end']), zone).astimezone(timezone.utc)
    leave_from = datetime.fromisoformat(cfg['leave_from']) if cfg.get('leave_from') else None
    leave_to = datetime.fromisoformat(cfg['leave_to']) if cfg.get('leave_to') else None
    on_leave = bool(leave_from and leave_from <= at < leave_to)
    available, _ = availability_at(row, row['account_active'], Role.TECHNICIAN in roles, at, horizon)
    if leave_from and at < leave_from < end:
        truncated = leave_from
        if truncated > start:
            end = truncated
        else:
            available = False
    assessments = tuple(SkillAssessment(code=s['skill_code'], level=s['level'],
        verified_by=s['verified_by'], verified_at=utc(s['verified_at'])) for s in skill_rows)
    return TechnicianResource(technician_id=row['id'], user_id=row['user_id'],
        department_id=row['department_id'], roles=tuple(roles), account_active=row['account_active'],
        available=available, on_leave=on_leave, shift_start=start, shift_end=end,
        capacity_minutes=row['capacity_minutes'], max_active=row['max_active'],
        resource_version=row['resource_version'], skills=assessments)


def select_batch(candidates, batch_size, techs, old, as_of, horizon):
    """Stable order within feasible work, then unseen and waiting blockers."""
    from types import SimpleNamespace
    from app.assignment.snapshot import filter_candidates, resources

    if len(candidates) <= batch_size:
        return candidates, []
    view = SimpleNamespace(tickets=candidates, technicians=techs, existing_assignments=old,
        department_id=techs[0].department_id if techs else 1, as_of=as_of,
        horizon_end=as_of + timedelta(minutes=horizon))
    pairs, _, _ = filter_candidates(view, resources(view))
    def rank(ticket):
        if pairs[ticket.ticket_id]:
            return 0
        return 1 if ticket.dispatch_status == 'READY' else 2
    ordered = sorted(candidates, key=rank)
    return ordered[:batch_size], ordered[batch_size:]


def build(connection: Connection, *, snapshot_id: str, as_of: datetime,
          max_batch_size: int = 20, department_id: int = 1) -> SnapshotBundle:
    if as_of.utcoffset() != timedelta(0) or not 1 <= max_batch_size <= 20:
        raise DispatchFailure('DATA_INVALID')
    version = repository.dispatch_version(connection)  # First consistent read, never a locking read.
    taxonomy_path = APP_ROOT / 'configs/taxonomy-v1.json'
    taxonomy = Taxonomy.model_validate_json(taxonomy_path.read_text(encoding='utf-8'))
    candidate = json.loads((APP_ROOT / 'configs/nlp-candidate-v1.json').read_text(encoding='utf-8'))
    catalog = {skill.code.value: skill.id for skill in taxonomy.skills}
    policies = {}
    for row in repository.policy_rows(connection):
        policy = Policy.model_validate(row['config_json'])
        if (canonical_hash(row['config_json']) != row['config_hash']
                or policy.version != row['version'] or policy.taxonomy_version != taxonomy.version):
            raise DispatchFailure('DATA_INVALID')
        policies[row['id']] = (row, policy)
    queue = repository.queue(connection)
    ids = [row['id'] for row in queue]
    requirements, open_reviews = defaultdict(list), defaultdict(list)
    for row in repository.requirements(connection, ids):
        requirements[row['ticket_id']].append(row)
    for row in repository.review_rows(connection, ids):
        open_reviews[row['ticket_id']].append(row)
    analysis = {row['id']: row for row in repository.analysis_rows(
        connection, [row['current_analysis_id'] for row in queue if row['current_analysis_id'] is not None])}
    selected, excluded, selected_policy = [], [], None
    for ticket in queue:
        reason = 'GATE_OR_EFFECTIVE_DATA'
        try:
            row, policy = policies[ticket['policy_version_id']]
            effective = effective_data(ticket, requirements[ticket['id']], policy)
            if not any(s.mandatory for s in effective.required_skills):
                raise ValueError('No mandatory requirement')
            if any(catalog.get(s.code.value) != s.skill_id for s in effective.required_skills):
                raise ValueError('Unknown requirement')
            if not ticket_passes(ticket, effective, analysis.get(ticket['current_analysis_id']),
                                 policy, row['config_hash'], candidate, open_reviews[ticket['id']], connection=connection):
                raise ValueError('Gate closed')
            if selected_policy is None:
                selected_policy = (row, policy)
            if row['id'] != selected_policy[0]['id']:
                reason = 'OTHER_POLICY_GROUP'
            else:
                selected.append(SnapshotTicket(ticket_id=ticket['id'], created_at=utc(ticket['created_at']),
                    dispatch_status=ticket['dispatch_status'], effective=effective))
                continue
        except (KeyError, ValueError, TypeError):
            pass
        excluded.append({'ticket_id': ticket['id'], 'reason': reason})
    if selected_policy is None:
        active = [pair for pair in policies.values() if pair[0]['status'] == 'ACTIVE']
        if len(active) != 1:
            raise DispatchFailure('DATA_INVALID')
        selected_policy = active[0]
    policy_row, policy = selected_policy
    tech_rows = repository.resource_rows(connection, department_id)
    roles, skill_rows = defaultdict(list), defaultdict(list)
    for row in repository.role_rows(connection, [t['user_id'] for t in tech_rows]):
        roles[row['user_id']].append(Role(row['role_code']))
    for row in repository.technician_skill_rows(connection, [t['id'] for t in tech_rows]):
        skill_rows[row['technician_id']].append(row)
    techs = tuple(resource(row, roles[row['user_id']], skill_rows[row['id']], as_of, policy.horizon_minutes)
                  for row in tech_rows)
    old = tuple(ExistingAssignment(**{**dict(row), 'assigned_at': utc(row['assigned_at']),
        'due_at': utc(row['due_at'])}) for row in repository.existing_assignments(connection, department_id))
    selected, overflow = select_batch(selected, max_batch_size, techs, old, as_of, policy.horizon_minutes)
    excluded.extend({'ticket_id': t.ticket_id, 'reason': 'BATCH_LIMIT'} for t in overflow)
    snapshot = DispatchSnapshot(snapshot_id=snapshot_id, department_id=department_id, as_of=as_of,
        horizon_end=as_of + timedelta(minutes=policy.horizon_minutes), dispatch_version=version,
        policy_version=policy.version, config_hash=policy_row['config_hash'],
        tickets=tuple(selected), technicians=techs, existing_assignments=old)
    provenance = {'excluded': excluded, 'queue_order': ids,
        'policy_row_version': policy_row['row_version'], 'policy_status': policy_row['status'],
        'policy_config': policy_row['config_json'], 'taxonomy': taxonomy.model_dump(mode='json'),
        'taxonomy_sha256': hashlib.sha256(taxonomy_path.read_bytes()).hexdigest(),
        'candidate_sha256': hashlib.sha256((APP_ROOT / 'configs/nlp-candidate-v1.json').read_bytes()).hexdigest(),
        'ticket_analysis_ids': {str(t.ticket_id): next(q['current_analysis_id'] for q in queue if q['id'] == t.ticket_id)
                                for t in selected},
        'resource_input': {str(t['id']): t['availability_json'] for t in tech_rows}}
    return SnapshotBundle(snapshot, policy_row['id'], policy_row['config_hash'], policy, taxonomy, provenance)
