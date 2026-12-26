"""P5-03: disposable MySQL consistent snapshots and genuine CP-SAT proposals."""
from datetime import datetime, timedelta, timezone
import copy
import hashlib
import json
import os
from pathlib import Path
import uuid

import pytest
from alembic import command
from alembic.config import Config
from pydantic_core import to_jsonable_python
from sqlalchemy import create_engine, delete, insert, select, update

from app.assignment.snapshot import fingerprint, resources
from app.assignment.validator import validate_proposal_independently
from app.models import (analyses, assignments, categories, events, jobs, notifications, now, policies,
                        required_skills, reviews, runs, state, technician_skills, technicians,
                        tickets, user_roles, users)
from app.modules.dispatch import repository
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.modules.dispatch.service import DispatchService
from app.modules.identity.authorization import principal
from app.platform.config import APP_ROOT
from app.platform.database import Database
from app.schemas.configuration import Policy
from app.schemas.contracts import EffectiveTicketData, effective_fingerprint
from app.schemas.enums import Priority, RequirementSource
from app.services.seed import seed
from app.shared.hashing import canonical_hash

AT = datetime(2026, 11, 9, 9, tzinfo=timezone.utc)


def journal(phase, **fields):
    target = Path(os.environ['HELPDESK_P5_EVIDENCE_DIR'])
    with (target/'dispatch-events.jsonl').open('a', encoding='utf-8') as f:
        f.write(json.dumps(dict(phase=phase, **fields), default=str)+'\n')


@pytest.fixture(scope='module')
def mysql():
    path = os.environ.get('HELPDESK_P5_TEST_ADMIN_FILE')
    if not path:
        pytest.skip('Explicit run test admin required')
    admin = Database(Path(path))
    name = 'helpdesk_p5_test_' + uuid.uuid4().hex[:12]
    created, engine = False, None
    try:
        with admin.engine.connect() as c:
            version, port, data = c.exec_driver_sql('SELECT @@version, @@port, @@datadir').one()
            assert version == '8.4.13' and port == 3307 and Path(data).resolve() == APP_ROOT/'.local/mysql-data'
            assert name not in c.exec_driver_sql('SHOW DATABASES').scalars()
            journal('create_intent', schema=name)
            c.exec_driver_sql('CREATE DATABASE `'+name+'` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            created = True
        engine = create_engine(admin.engine.url.set(database=name), pool_size=6, max_overflow=0,
            hide_parameters=True, connect_args={'init_command': "SET time_zone = '+00:00'"})
        with engine.connect() as c:
            cfg = Config(str(APP_ROOT/'alembic.ini'))
            cfg.attributes['connection'] = c
            command.upgrade(cfg, 'head')
            c.commit()
        with engine.begin() as c:
            seed(c, 'P5-dispatch-test-only-password')
        yield engine, name
    finally:
        if engine is not None:
            engine.dispose()
        if created:
            with admin.engine.connect() as c:
                c.exec_driver_sql('DROP DATABASE `'+name+'`')
                assert name not in c.exec_driver_sql('SHOW DATABASES').scalars()
            journal('dropped', schema=name)
        admin.close()


@pytest.fixture(autouse=True)
def isolated_case(mysql):
    engine, _ = mysql
    with engine.begin() as c:
        c.execute(update(assignments).where(assignments.c.ended_at.is_(None)).values(ended_at=now(), end_reason='TEST_CASE_END'))
        c.execute(update(tickets).values(ticket_status='CLOSED', dispatch_status='FINISHED'))
        c.execute(update(reviews).values(status='RESOLVED'))
        c.execute(jobs.delete())
        c.execute(update(users).values(is_active=True))
        c.execute(update(technicians).values(available=True, capacity_minutes=240, max_active=5,
            availability_json=dict(timezone='UTC', weekdays=list(range(7)), start='00:00', end='23:59',
                                   leave_from=None, leave_to=None)))
    yield


def manual_ticket(engine, *, priority='P3_MEDIUM', due=None, created=None, policy_id=None, minutes=30):
    with engine.begin() as c:
        row = c.execute(select(policies).where(policies.c.id == policy_id) if policy_id else
                        select(policies).where(policies.c.status == 'ACTIVE')).mappings().one()
        policy = Policy.model_validate(row['config_json'])
        levels = next((i, u) for i, values in policy.priority_matrix.items() for u, p in values.items() if p == priority)
        cat = c.execute(select(categories.c.id).where(categories.c.code == 'NETWORK')).scalar_one()
        skills = [s.model_copy(update={'source': RequirementSource.MANUAL, 'evidence': 'Synthetic verified requirement'}).model_dump(mode='json')
                  for s in policy.tasks[policy.category_defaults['NETWORK']].required_skills]
        values = dict(category='NETWORK', required_skills=skills, impact=levels[0], urgency=levels[1],
            priority=priority, estimated_minutes=minutes, due_at=due or AT+timedelta(hours=8),
            policy_version=policy.version, input_revision=1, row_version=3,
            information_source='MANUAL_VALIDATED', validation=None)
        value = effective_fingerprint(to_jsonable_python(values))
        values.update(effective_data_hash=value, validation=dict(input_revision=1, effective_data_hash=value,
            validated_by=901, validated_at=AT-timedelta(minutes=5)))
        effective = EffectiveTicketData.model_validate(values)
        tid = c.execute(insert(tickets).values(code='D-'+uuid.uuid4().hex[:20], requester_id=100,
            title='Synthetic validated network task', description='Known task verified by supervisor fixture',
            impact=levels[0], urgency=levels[1], input_revision=1, row_version=3,
            ticket_status='OPEN', dispatch_status='READY', category_id=cat, priority=priority,
            priority_rank=list(Priority).index(Priority(priority)), information_source='MANUAL_VALIDATED',
            policy_version_id=row['id'], effective_data_hash=value, validated_revision=1, validated_by=901,
            validated_at=(AT-timedelta(minutes=5)).replace(tzinfo=None), estimated_minutes=minutes,
            remaining_minutes=minutes, due_at=effective.due_at.replace(tzinfo=None),
            created_at=(created or AT-timedelta(hours=1)).replace(tzinfo=None))).inserted_primary_key[0]
        for skill in skills:
            payload = dict(skill); payload.pop('code')
            c.execute(insert(required_skills).values(ticket_id=tid, input_revision=1, **payload))
    return tid


def snapshot(engine, **kwargs):
    return DispatchService(engine, **kwargs).snapshot(snapshot_id='test-'+uuid.uuid4().hex, as_of=AT)


def record(engine, run_id):
    with engine.connect() as c:
        return dict(c.execute(select(runs).where(runs.c.id == run_id)).mappings().one())


def logical_business(engine):
    with engine.connect() as c:
        return {t.name: [list(row) for row in c.execute(select(t))] for t in
                (tickets, assignments, events, notifications, required_skills, reviews, state)}


def test_priority_deadline_created_id_order_and_batch_limit(mysql):
    engine, _ = mysql
    low = manual_ticket(engine, priority='P4_LOW')
    p2later = manual_ticket(engine, priority='P2_HIGH', due=AT+timedelta(hours=4))
    p2old = manual_ticket(engine, priority='P2_HIGH', due=AT+timedelta(hours=2), created=AT-timedelta(hours=2))
    p2tie = manual_ticket(engine, priority='P2_HIGH', due=AT+timedelta(hours=2), created=AT-timedelta(hours=2))
    p3 = manual_ticket(engine)
    result = snapshot(engine, max_batch_size=3)
    assert [t.ticket_id for t in result.snapshot.tickets] == [p2old, p2tie, p2later]
    assert result.provenance['queue_order'] == [p2old, p2tie, p2later, p3, low]
    assert sum(x['reason']=='BATCH_LIMIT' for x in result.provenance['excluded']) == 2


@pytest.mark.parametrize('invalid', ['critical', 'blocker', 'critical_signal', 'stale_validation',
                                    'stale_effective', 'stale_requirement', 'unvalidated', 'owner', 'status'])
def test_current_gate_validation_and_owner_are_rechecked(mysql, invalid):
    engine, _ = mysql
    good = manual_ticket(engine)
    bad = manual_ticket(engine, priority='P1_CRITICAL' if invalid == 'critical' else 'P3_MEDIUM')
    with engine.begin() as c:
        if invalid in ('blocker', 'critical_signal'):
            c.execute(insert(reviews).values(ticket_id=bad, input_revision=1,
                reason_code='CRITICAL' if invalid=='critical_signal' else 'SLA_RISK',
                blocker=invalid=='blocker', dedupe_key='block-'+str(bad)))
        elif invalid == 'stale_validation':
            c.execute(update(tickets).where(tickets.c.id==bad).values(validated_revision=2))
        elif invalid == 'stale_effective':
            c.execute(update(tickets).where(tickets.c.id==bad).values(estimated_minutes=31))
        elif invalid == 'stale_requirement':
            c.execute(update(required_skills).where(required_skills.c.ticket_id==bad).values(input_revision=2))
        elif invalid == 'unvalidated':
            c.execute(update(tickets).where(tickets.c.id==bad).values(information_source='NLP_POLICY',
                validated_revision=None, validated_by=None, validated_at=None))
        elif invalid == 'owner':
            c.execute(insert(assignments).values(ticket_id=bad, technician_id=1, source='MANUAL',
                assigned_by=901, reason='owner fixture', policy_version_id=c.execute(
                    select(tickets.c.policy_version_id).where(tickets.c.id==bad)).scalar_one(),
                input_revision=1, resource_version=1, assigned_at=(AT-timedelta(hours=1)).replace(tzinfo=None)))
            c.execute(update(tickets).where(tickets.c.id==bad).values(ticket_status='ASSIGNED', dispatch_status='ASSIGNED'))
        elif invalid == 'status':
            c.execute(update(tickets).where(tickets.c.id==bad).values(ticket_status='RESOLVED'))
    assert [t.ticket_id for t in snapshot(engine).snapshot.tickets] == [good]


def test_resource_review_is_not_a_blocker(mysql):
    engine, _ = mysql
    tid = manual_ticket(engine)
    with engine.begin() as c:
        c.execute(update(tickets).where(tickets.c.id==tid).values(dispatch_status='QUEUED'))
        c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='NO_CAPACITY',
            blocker=False, dedupe_key='resource-'+str(tid)))
    assert [t.ticket_id for t in snapshot(engine).snapshot.tickets] == [tid]


def test_mixed_policy_versions_are_not_combined(mysql):
    engine, _ = mysql
    with engine.begin() as c:
        row = c.execute(select(policies).where(policies.c.status=='ACTIVE')).mappings().one()
        data = copy.deepcopy(row['config_json'])
        data['version'] = 'retired-'+uuid.uuid4().hex[:8]
        old = c.execute(insert(policies).values(version=data['version'], config_json=data,
            config_hash=canonical_hash(data), status='RETIRED')).inserted_primary_key[0]
    first = manual_ticket(engine, policy_id=old, priority='P2_HIGH')
    later = manual_ticket(engine)
    result = snapshot(engine)
    assert result.policy_id == old and [t.ticket_id for t in result.snapshot.tickets] == [first]
    assert {'ticket_id':later,'reason':'OTHER_POLICY_GROUP'} in result.provenance['excluded']


def test_snapshot_reads_old_dispatch_ticket_and_resource_from_one_consistent_view(mysql, monkeypatch):
    engine, _ = mysql
    tid = manual_ticket(engine)
    original = repository.queue
    before = snapshot(engine)

    def concurrent_writer(connection):
        with engine.begin() as other:
            other.execute(select(state).where(state.c.id==1).with_for_update()).one()
            other.execute(update(state).where(state.c.id==1).values(version=state.c.version+1))
            other.execute(update(tickets).where(tickets.c.id==tid).values(row_version=4))
            other.execute(update(technicians).where(technicians.c.id==1).values(capacity_minutes=13))
        return original(connection)

    with monkeypatch.context() as patch:
        patch.setattr(repository, 'queue', concurrent_writer)
        captured = snapshot(engine)
    assert captured.snapshot.dispatch_version == before.snapshot.dispatch_version
    assert captured.snapshot.tickets[0].effective.row_version == 3
    assert next(t for t in captured.snapshot.technicians if t.technician_id==1).capacity_minutes == 240
    latest = snapshot(engine)
    assert latest.snapshot.dispatch_version == before.snapshot.dispatch_version+1
    assert latest.snapshot.tickets[0].effective.row_version == 4
    assert next(t for t in latest.snapshot.technicians if t.technician_id==1).capacity_minutes == 13


def test_workload_preserves_old_assignment_lifecycle(mysql):
    engine, _ = mysql
    fresh = manual_ticket(engine)
    statuses = [('ASSIGNED', 41), ('IN_PROGRESS', 29), ('WAITING_REQUESTER', 17), ('RESOLVED', 0)]
    owner_ids = []
    with engine.begin() as c:
        pid = c.execute(select(policies.c.id).where(policies.c.status=='ACTIVE')).scalar_one()
    for status, remaining in statuses:
        tid = manual_ticket(engine)
        owner_ids.append(tid)
        with engine.begin() as c:
            c.execute(update(tickets).where(tickets.c.id==tid).values(
                ticket_status=status, dispatch_status='ASSIGNED', remaining_minutes=remaining))
            c.execute(insert(assignments).values(ticket_id=tid, technician_id=1, source='MANUAL',
                assigned_by=901, reason='existing workload', policy_version_id=pid, input_revision=1,
                resource_version=1, assigned_at=(AT-timedelta(hours=2)).replace(tzinfo=None)))
            if status=='RESOLVED':
                c.execute(insert(reviews).values(ticket_id=tid, input_revision=1, reason_code='REOPEN_REQUEST',
                    blocker=True, dedupe_key='reopen-'+str(tid)))
    b = snapshot(engine)
    assert [t.ticket_id for t in b.snapshot.tickets] == [fresh]
    assert len(b.snapshot.existing_assignments) == 4
    load = resources(b.snapshot)[1]
    assert load.workload == 87 and load.active == 3 and load.slots == 2
    assert any(a.pending_reopen for a in b.snapshot.existing_assignments)
    result = EngineAdapter().propose(b)
    assert validate_proposal_independently(result.proposal, b.snapshot)['hard_violations'] == 0


def test_true_compute_closes_snapshot_transaction_and_only_writes_run(mysql, monkeypatch):
    engine, _ = mysql
    tid = manual_ticket(engine)
    before = logical_business(engine)
    proposals_before_sql = []
    original_append = repository.append_run

    def capture_serialization(connection, values):
        proposals_before_sql.append(copy.deepcopy(values['metadata_json']['proposal']))
        return original_append(connection, values)

    monkeypatch.setattr(repository, 'append_run', capture_serialization)

    class ObserveBoundary(EngineAdapter):
        def propose(self, bundle):
            assert engine.pool.checkedout() == 0
            return super().propose(bundle)

    service = DispatchService(engine, adapter=ObserveBoundary())
    value = service.compute(key='boundary', as_of=AT)
    saved = record(engine, value.run_id)
    assert value.has_solution and saved['run_status']=='COMPUTED'
    assert saved['solver_status'] in ('OPTIMAL','FEASIBLE')
    assert saved['input_hash'] == fingerprint(__import__('app.schemas.contracts', fromlist=['DispatchSnapshot']).DispatchSnapshot.model_validate(saved['input_json']))
    metadata = saved['metadata_json']
    assert metadata['proposal']['run_id'] == value.run_id
    differences = {k: (v, metadata['proposal'][k]) for k, v in proposals_before_sql[0].items()
                   if repr(v) != repr(metadata['proposal'][k])}
    assert metadata['proposal_hash'] == hashlib.sha256(metadata['proposal_json'].encode()).hexdigest()
    assert json.loads(metadata['proposal_json']) == proposals_before_sql[0]
    assert saved['input_hash'] == hashlib.sha256(metadata['snapshot_json'].encode()).hexdigest()
    assert metadata['runtime']['engine_version']=='assignment-p3-v1'
    assert metadata['policy_hash'] == saved['input_json']['config_hash']
    assert metadata['diagnostics']['adapter_validation']['hard_violations'] == 0
    assert logical_business(engine) == before
    assert service.compute(key='boundary', as_of=AT).replay
    assert logical_business(engine) == before
    journal('true_computed_only', run_id=value.run_id, ticket_id=tid, input_hash=saved['input_hash'],
            solver_status=saved['solver_status'], has_solution=True, business_unchanged=True)


def test_empty_snapshot_records_no_work_without_solution(mysql):
    engine, _ = mysql
    result = DispatchService(engine).compute(key='no-work', as_of=AT)
    saved = record(engine, result.run_id)
    assert result.outcome=='NO_WORK' and not result.has_solution
    assert saved['solver_status']=='NOT_APPLICABLE' and saved['run_status']=='COMPUTED'
    assert saved['metadata_json']['proposal'] is None


def test_proposal_hash_survives_mysql_float_serialization(mysql, monkeypatch):
    engine, _ = mysql
    manual_ticket(engine)
    captured = []
    original = repository.append_run

    def capture(connection, values):
        captured.append(copy.deepcopy(values['metadata_json']['proposal']))
        return original(connection, values)

    monkeypatch.setattr(repository, 'append_run', capture)
    for number in range(20):
        value = DispatchService(engine).compute(key='float-serialization-'+str(number), as_of=AT)
        saved = record(engine, value.run_id)['metadata_json']
        differences = {k: (v, saved['proposal'][k]) for k, v in captured[-1].items()
                       if repr(v) != repr(saved['proposal'][k])}
        if differences:
            journal('mysql_numeric_difference', differences=differences)
        assert saved['proposal_hash'] == canonical_hash(json.loads(saved['proposal_json']))
        assert json.loads(saved['proposal_json']) == captured[-1]


def test_lost_claim_rolls_back_run_insert(mysql):
    from app.modules.dispatch.contracts import DispatchFailure
    engine, _ = mysql
    manual_ticket(engine)
    service = DispatchService(engine)
    with engine.connect() as c:
        before = c.execute(select(runs.c.id)).scalars().all()
    with pytest.raises(DispatchFailure, match='LEASE_EXPIRED'):
        service.compute(key='lost-claim', as_of=AT, guard=lambda c: False)
    with engine.connect() as c:
        assert c.execute(select(runs.c.id)).scalars().all() == before


def test_true_unknown_solver_status_is_saved_without_solution(mysql):
    engine, _ = mysql
    with engine.begin() as c:
        row = c.execute(select(policies).where(policies.c.status=='ACTIVE')).mappings().one()
        data = copy.deepcopy(row['config_json'])
        data['version'] = 'timeout-'+uuid.uuid4().hex[:8]
        data['solver']['time_limit_seconds'] = 1e-9
        pid = c.execute(insert(policies).values(version=data['version'], config_json=data,
            config_hash=canonical_hash(data), status='RETIRED')).inserted_primary_key[0]
    manual_ticket(engine, policy_id=pid)
    value = DispatchService(engine).compute(key='actual-timeout', as_of=AT)
    saved = record(engine, value.run_id)
    assert not value.has_solution and value.outcome=='NO_SOLUTION'
    assert saved['solver_status']=='UNKNOWN' and saved['run_status']=='COMPUTED'
    assert saved['metadata_json']['proposal']['assignments']==[]
    assert saved['metadata_json']['proposal']['objective'] is None
    journal('true_no_solution', run_id=value.run_id, status='UNKNOWN', no_solution_read=True)
