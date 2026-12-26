from app.modules.analysis.intake.contracts import allowed_database
"""Canonical proposal verification and atomic commit; no solve or inference here."""
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import hashlib
import json
import re
from typing import Callable

from sqlalchemy.engine import Connection, Engine

from app.assignment.sla import project
from app.assignment.validator import InvalidProposal, validate_proposal_independently
from app.modules.dispatch import repository, snapshot_builder
from app.modules.dispatch.contracts import DispatchFailure
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.modules.notifications.service import notify
from app.modules.tickets.audit import event
from app.platform.config import APP_ROOT
from app.schemas.configuration import Policy, Taxonomy
from app.schemas.contracts import CommitResult, DispatchSnapshot, ExistingAssignment, Proposal, SnapshotTicket
from app.schemas.enums import Reason, Role
from app.shared.hashing import canonical_hash


@dataclass(frozen=True)
class VerifiedRun:
    snapshot: DispatchSnapshot
    proposal: Proposal | None
    policy: Policy
    taxonomy: Taxonomy
    metadata: dict


def verify_canonical(row) -> VerifiedRun:
    """Only stored canonical strings are authoritative, never MySQL JSON floats."""
    try:
        meta = row['metadata_json']
        snapshot_text, proposal_text = meta['snapshot_json'], meta['proposal_json']
        if (not isinstance(snapshot_text, str) or not isinstance(proposal_text, str)
                or hashlib.sha256(snapshot_text.encode('utf-8')).hexdigest() != row['input_hash']
                or hashlib.sha256(proposal_text.encode('utf-8')).hexdigest() != meta['proposal_hash']):
            raise ValueError('checksum')
        snapshot = DispatchSnapshot.model_validate_json(snapshot_text)
        raw_proposal = json.loads(proposal_text)
        proposal = Proposal.model_validate(raw_proposal) if raw_proposal is not None else None
        policy = Policy.model_validate(meta['provenance']['policy_config'])
        taxonomy = Taxonomy.model_validate(meta['provenance']['taxonomy'])
        if ((snapshot.snapshot_id, snapshot.dispatch_version, snapshot.config_hash, snapshot.policy_version)
                != (row['snapshot_id'], row['dispatch_version'], meta['policy_hash'], meta['policy_version'])
                or row['policy_version_id'] != meta['policy_id']
                or policy.version != snapshot.policy_version
                or canonical_hash(meta['provenance']['policy_config']) != snapshot.config_hash
                or policy.taxonomy_version != taxonomy.version
                or meta['diagnostics']['input_hash'] != row['input_hash']):
            raise ValueError('run binding')
        if proposal is not None:
            if proposal.run_id != row['id'] or proposal.solver_status != row['solver_status'] or proposal.algorithm != 'OR_TOOLS':
                raise ValueError('proposal binding')
            validate_proposal_independently(proposal, snapshot)
        usable = proposal is not None and proposal.solver_status in ('OPTIMAL', 'FEASIBLE')
        if meta['has_solution'] != usable or (usable and meta['outcome'] != 'COMPUTED'):
            raise ValueError('outcome')
        return VerifiedRun(snapshot, proposal, policy, taxonomy, meta)
    except (ValueError, TypeError, KeyError, InvalidProposal):
        raise DispatchFailure('DATA_INVALID') from None


def revalidate(verified: VerifiedRun, data: dict, version: int, at: datetime, *, connection=None) -> DispatchSnapshot:
    """Build fresh inputs under locks and independently validate the WHOLE batch."""
    old, meta, policy = verified.snapshot, verified.metadata, verified.policy
    row = data['policy']
    if (version != old.dispatch_version or row['id'] != meta['policy_id']
            or row['version'] != policy.version or row['config_hash'] != old.config_hash
            or canonical_hash(row['config_json']) != old.config_hash
            or row['row_version'] != meta['provenance']['policy_row_version']
            or row['status'] not in ('ACTIVE', 'RETIRED')):
        raise DispatchFailure('SNAPSHOT_STALE')
    for name, field in (('taxonomy-v1.json', 'taxonomy_sha256'), ('nlp-candidate-v1.json', 'candidate_sha256')):
        if hashlib.sha256((APP_ROOT / 'configs' / name).read_bytes()).hexdigest() != meta['provenance'][field]:
            raise DispatchFailure('SNAPSHOT_STALE')
    if meta['runtime'] != EngineAdapter.versions():
        raise DispatchFailure('SNAPSHOT_STALE')
    candidate = json.loads((APP_ROOT / 'configs/nlp-candidate-v1.json').read_text(encoding='utf-8'))
    requirements, reviews, roles, skills = (defaultdict(list) for _ in range(4))
    for r in data['requirements']:
        requirements[r['ticket_id']].append(r)
    for r in data['reviews']:
        reviews[r['ticket_id']].append(r)
    for r in data['roles']:
        roles[r['user_id']].append(Role(r['role_code']))
    for r in data['skills']:
        skills[r['technician_id']].append(r)
    analysis = {r['id']: r for r in data['analyses']}
    owners = {r['ticket_id'] for r in data['assignments']}
    old_tickets = {t.ticket_id: t for t in old.tickets}
    selected = []
    catalog = {s.code: s.id for s in verified.taxonomy.skills}
    for ticket in data['tickets']:
        effective = snapshot_builder.effective_data(ticket, requirements[ticket['id']], policy)
        previous = old_tickets.get(ticket['id'])
        if (previous is None or ticket['id'] in owners or not ticket['category_active']
                or ticket['ticket_status'] != 'OPEN' or ticket['dispatch_status'] != previous.dispatch_status
                or ticket['policy_version_id'] != meta['policy_id'] or effective != previous.effective
                or snapshot_builder.utc(ticket['created_at']) != previous.created_at
                or ticket['current_analysis_id'] != meta['provenance']['ticket_analysis_ids'][str(ticket['id'])]
                or not any(s.mandatory for s in effective.required_skills)
                or any(catalog.get(s.code) != s.skill_id for s in effective.required_skills)
                or not snapshot_builder.ticket_passes(ticket, effective, analysis.get(ticket['current_analysis_id']),
                    policy, old.config_hash, candidate, reviews[ticket['id']], connection=connection)):
            raise DispatchFailure('SNAPSHOT_STALE')
        selected.append(SnapshotTicket(ticket_id=ticket['id'], created_at=previous.created_at,
            dispatch_status=ticket['dispatch_status'], effective=effective))
    if set(old_tickets) != {t.ticket_id for t in selected}:
        raise DispatchFailure('SNAPSHOT_STALE')
    current_techs = tuple(snapshot_builder.resource(r, roles[r['user_id']], skills[r['id']], at,
                                                   policy.horizon_minutes) for r in data['resources'])
    old_techs = {t.technician_id: t for t in old.technicians}
    if set(old_techs) != {t.technician_id for t in current_techs}:
        raise DispatchFailure('SNAPSHOT_STALE')
    for tech, raw in zip(current_techs, data['resources']):
        previous = old_techs[tech.technician_id]
        for field in ('resource_version', 'user_id', 'department_id', 'roles', 'account_active', 'skills',
                      'capacity_minutes', 'max_active'):
            if getattr(tech, field) != getattr(previous, field):
                raise DispatchFailure('SNAPSHOT_STALE')
        if raw['availability_json'] != meta['provenance']['resource_input'][str(tech.technician_id)]:
            raise DispatchFailure('SNAPSHOT_STALE')
    workload = tuple(ExistingAssignment(**{**dict(r), 'assigned_at': snapshot_builder.utc(r['assigned_at']),
        'due_at': snapshot_builder.utc(r['due_at'])}) for r in data['workload'])
    current = DispatchSnapshot(snapshot_id=old.snapshot_id, department_id=old.department_id,
        dispatch_version=version, as_of=at, horizon_end=at + timedelta(minutes=policy.horizon_minutes),
        config_hash=old.config_hash, policy_version=old.policy_version, tickets=tuple(selected),
        technicians=current_techs, existing_assignments=workload)
    proposal = verified.proposal.model_copy(update={'proposed_at': at})
    validate_proposal_independently(proposal, current)
    assigned = {a.ticket_id for a in proposal.assignments}
    if any(t.ticket_id in assigned and t.effective.due_at <= at for t in current.tickets):
        raise DispatchFailure('SNAPSHOT_STALE')
    if policy.solver.block_sla_risk and any(r['risk'] and not r['existing'] for r in project(current, proposal.assignments)):
        raise DispatchFailure('SNAPSHOT_STALE')
    return current


def receipt(connection: Connection, row) -> CommitResult:
    verified = verify_canonical(row)
    saved = row['metadata_json']['commit']
    values = repository.run_assignments(connection, row['id'])
    if (saved['assignment_ids'] != [a['id'] for a in values]
            or saved['ticket_ids'] != [a['ticket_id'] for a in values]
            or {(a.ticket_id, a.technician_id) for a in verified.proposal.assignments}
                != {(a['ticket_id'], a['technician_id']) for a in values}
            or any(a['source'] != 'AUTO' or a['policy_version_id'] != row['policy_version_id'] for a in values)):
        raise DispatchFailure('DATA_INVALID')
    return CommitResult(run_id=row['id'], status='COMMITTED', assignment_ids=tuple(saved['assignment_ids']),
                        ticket_ids=tuple(saved['ticket_ids']))


def commit_proposal(engine: Engine, run_id: str, *, guard: Callable[[Connection], bool] | None = None,
                    clock: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
                    queue_enabled: bool = False) -> CommitResult:
    if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)):
        raise DispatchFailure('DATA_INVALID')
    # Parse outside the write transaction too; the locked row is checked again.
    with engine.connect() as connection:
        initial = repository.find_run(connection, run_id)
    if initial is None:
        raise DispatchFailure('DATA_INVALID')
    try:
        verified = verify_canonical(initial)
        with engine.connect().execution_options(isolation_level='READ COMMITTED') as connection:
            with connection.begin():
                version = repository.lock_state(connection)
                data = repository.commit_inputs(connection, verified.snapshot, verified.metadata['policy_id'])
                row = repository.locked_run(connection, run_id)
                if (row['input_hash'], row['metadata_json']['proposal_hash']) != (initial['input_hash'], initial['metadata_json']['proposal_hash']):
                    raise DispatchFailure('DATA_INVALID')
                verified = verify_canonical(row)
                if guard is not None and not guard(connection):
                    raise DispatchFailure('LEASE_EXPIRED')
                if row['run_status'] == 'COMMITTED':
                    return receipt(connection, row)
                if row['run_status'] in ('STALE', 'REJECTED'):
                    return CommitResult(run_id=run_id, status=row['run_status'], reasons=(Reason.STALE_SNAPSHOT,))
                if not verified.metadata['has_solution']:
                    raise DispatchFailure('DATA_INVALID')
                at = clock()  # AFTER any lock waits; time passage does not bump dispatch version.
                if at.utcoffset() != timedelta(0) or at < verified.snapshot.as_of:
                    raise DispatchFailure('DATA_INVALID')
                current = revalidate(verified, data, version, at, connection=connection)
                techs = {t.technician_id: t for t in current.technicians}
                ticket_rows = {t['id']: t for t in data['tickets']}
                ids, tids = [], []
                for choice in sorted(verified.proposal.assignments, key=lambda a: a.ticket_id):
                    ticket, tech = ticket_rows[choice.ticket_id], techs[choice.technician_id]
                    aid = repository.append_assignment(connection, dict(ticket_id=choice.ticket_id,
                        technician_id=choice.technician_id, source='AUTO', assigned_by=None,
                        reason='Validated batch proposal', run_id=run_id, policy_version_id=verified.metadata['policy_id'],
                        input_revision=ticket['input_revision'], resource_version=tech.resource_version,
                        assigned_at=at.replace(tzinfo=None)))
                    repository.assign_ticket(connection, choice.ticket_id, ticket['estimated_minutes'], at.replace(tzinfo=None))
                    eid = event(connection, None, 'AUTO_ASSIGNED', 'dispatch:' + run_id, choice.ticket_id,
                        before={'ticket_status': 'OPEN', 'row_version': ticket['row_version']},
                        after={'assignment_id': aid, 'technician_id': choice.technician_id,
                               'run_id': run_id, 'ticket_status': 'ASSIGNED', 'row_version': ticket['row_version'] + 1},
                        source='WORKER')
                    for uid in sorted({ticket['requester_id'], tech.user_id}):
                        notify(connection, uid, choice.ticket_id, eid, 'AUTO_ASSIGNED', 'Yêu cầu đã được giao xử lý.')
                    if queue_enabled:
                        from app.modules.dispatch import queue
                        queue.close_assigned(connection, ticket, event_id=eid, run_id=run_id,
                                             at=at.replace(tzinfo=None))
                    ids.append(aid)
                    tids.append(choice.ticket_id)
                # Canonical texts and hashes are copied byte-for-byte. JSON structured
                # views can have MySQL's double roundtrip; they are never rehashed.
                meta = dict(row['metadata_json'])
                queue_outcomes = None
                if queue_enabled:
                    from app.modules.dispatch import queue
                    queue_outcomes = queue.persist_unassigned(connection, verified.proposal, ticket_rows,
                        at=at.replace(tzinfo=None), run_id=run_id)
                meta['commit'] = {'assignment_ids': ids, 'ticket_ids': tids, 'committed_at': at.isoformat(),
                    'dispatch_version_before': version, 'dispatch_version_after': version + 1,
                    'projection': project(current, verified.proposal.assignments)}
                if queue_outcomes is not None:
                    meta['commit']['queue'] = queue_outcomes
                repository.finish_run(connection, run_id, 'COMMITTED', meta)
                repository.bump_state(connection, version, at.replace(tzinfo=None))
                if guard is not None and not guard(connection):
                    raise DispatchFailure('LEASE_EXPIRED')
                return CommitResult(run_id=run_id, status='COMMITTED', assignment_ids=tuple(ids), ticket_ids=tuple(tids))
    except (DispatchFailure, ValueError, TypeError, KeyError) as error:
        if isinstance(error, DispatchFailure) and str(error) == 'LEASE_EXPIRED':
            raise
        code = str(error) if isinstance(error, DispatchFailure) else 'SNAPSHOT_STALE'
        status = 'REJECTED' if code == 'DATA_INVALID' else 'STALE'
        # This is a NEW transaction after rollback. No partial assignment/event/
        # notification survives. Keep canonical strings/hashes completely intact.
        with engine.begin() as connection:
            repository.lock_state(connection)
            row = repository.locked_run(connection, run_id)
            if guard is not None and not guard(connection):
                raise DispatchFailure('LEASE_EXPIRED')
            if row['run_status'] == 'COMMITTED':
                return receipt(connection, row)
            meta = dict(row['metadata_json'])
            meta['commit_failure'] = {'code': code, 'status': status}
            repository.finish_run(connection, run_id, status, meta)
        return CommitResult(run_id=run_id, status=status, reasons=(
            Reason.SOLVER_MODEL_INVALID if status == 'REJECTED' else Reason.STALE_SNAPSHOT,))
