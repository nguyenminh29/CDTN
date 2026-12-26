from app.modules.analysis.intake.contracts import allowed_database
"""Snapshot/compute compatibility and bounded atomic dispatch orchestration."""
from datetime import datetime, timezone
import hashlib
import json
import re
from typing import Callable
from uuid import NAMESPACE_URL, uuid4, uuid5

from sqlalchemy.engine import Connection, Engine
from sqlalchemy.exc import IntegrityError

from app.modules.dispatch import repository, snapshot_builder
from app.modules.dispatch.contracts import ComputedRun, DispatchFailure, SnapshotBundle
from app.modules.dispatch.engine_adapter import EngineAdapter
from app.shared.hashing import canonical_hash


class DispatchService:
    def __init__(self, engine: Engine, *, adapter=None, max_batch_size: int = 20,
                 max_commit_retries: int = 2, clock=None, queue_enabled: bool = False):
        # This approved runtime cut is restricted to an explicit run-owned test schema.
        if (not allowed_database(engine.url.host,engine.url.port,engine.url.database)
                or not 1 <= max_batch_size <= 20 or not 0 <= max_commit_retries <= 3):
            raise DispatchFailure('DATA_INVALID')
        self.engine = engine
        self.adapter = adapter if adapter is not None else EngineAdapter()
        self.max_batch_size = max_batch_size
        self.max_commit_retries = max_commit_retries
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.queue_enabled = queue_enabled

    def run_id(self, key: str) -> str:
        return str(uuid5(NAMESPACE_URL, self.engine.url.database + ':' + key))

    def snapshot(self, *, snapshot_id: str, as_of: datetime | None = None) -> SnapshotBundle:
        as_of = as_of or self.clock()
        with self.engine.connect().execution_options(isolation_level='REPEATABLE READ') as connection:
            connection.exec_driver_sql('SET TRANSACTION READ ONLY')
            connection.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
            try:
                return snapshot_builder.build(connection, snapshot_id=snapshot_id, as_of=as_of,
                                              max_batch_size=self.max_batch_size)
            finally:
                connection.rollback()

    def compute(self, *, key: str | None = None, as_of: datetime | None = None,
                guard: Callable[[Connection], bool] | None = None, dispatch_key: str | None = None) -> ComputedRun:
        run_id = self.run_id(key) if key else str(uuid4())
        with self.engine.connect() as connection:
            previous = repository.find_run(connection, run_id)
        if previous is not None:
            metadata = previous['metadata_json']
            return ComputedRun(run_id, metadata['outcome'], metadata['has_solution'], True)
        bundle = self.snapshot(snapshot_id='snapshot:' + run_id, as_of=as_of)
        # The snapshot connection and transaction have ended before this call.
        result = self.adapter.propose(bundle)
        proposal = result.proposal.model_dump(mode='json') if result.proposal else None
        engine_run_id = proposal['run_id'] if proposal else None
        if proposal is not None:
            proposal['run_id'] = run_id
        # MySQL's binary JSON can round a measured double on JSON text output.
        # Preserve canonical text as well as the convenient structured view, so
        # the checksum and the exact engine input/result survive a DB roundtrip.
        snapshot_json = json.dumps(bundle.snapshot.model_dump(mode='json'), sort_keys=True,
                                   ensure_ascii=False, separators=(',', ':'))
        proposal_json = json.dumps(proposal, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
        input_hash = self.adapter.fingerprint(bundle)
        if hashlib.sha256(snapshot_json.encode()).hexdigest() != input_hash:
            raise DispatchFailure('DATA_INVALID')
        metadata = {'stage': 'P5-03_COMPUTED_ONLY', 'outcome': result.run_outcome,
            'has_solution': result.has_solution, 'proposal': proposal,
            'proposal_hash': canonical_hash(proposal), 'proposal_json': proposal_json,
            'snapshot_json': snapshot_json, 'diagnostics': result.diagnostics,
            'policy_id': bundle.policy_id, 'policy_hash': bundle.policy_hash,
            'policy_version': bundle.policy.version, 'provenance': dict(bundle.provenance),
            'runtime': self.adapter.versions(), 'key': key, 'engine_run_id': engine_run_id,
            'dispatch_key': dispatch_key}
        values = dict(id=run_id, snapshot_id=bundle.snapshot.snapshot_id,
            dispatch_version=bundle.snapshot.dispatch_version, input_hash=input_hash,
            input_json=bundle.snapshot.model_dump(mode='json'),
            solver_status=result.proposal.solver_status.value if result.proposal else 'NOT_APPLICABLE',
            run_status='COMPUTED', policy_version_id=bundle.policy_id, metadata_json=metadata)
        try:
            with self.engine.begin() as connection:
                if guard is not None and not guard(connection):
                    raise DispatchFailure('LEASE_EXPIRED')
                repository.append_run(connection, values)
        except IntegrityError:
            with self.engine.connect() as connection:
                previous = repository.find_run(connection, run_id)
            if previous is None:
                raise
            metadata = previous['metadata_json']
            return ComputedRun(run_id, metadata['outcome'], metadata['has_solution'], True)
        return ComputedRun(run_id, result.run_outcome, result.has_solution)

    def commit(self, run_id: str, *, guard=None):
        from app.modules.dispatch.commit import commit_proposal
        return commit_proposal(self.engine, run_id, guard=guard, clock=self.clock,
                               queue_enabled=self.queue_enabled)

    def rescan(self, *, key: str):
        # Queue/state is durable. A FAILED/missing wakeup never removes a ticket
        # from the next periodic scan, which uses its own fresh dispatch key.
        return self.dispatch(key=key)

    def recover_committed(self, *, key: str, guard=None):
        """Find a durable receipt even after the final claim crashed before ACK."""
        with self.engine.connect() as connection:
            durable = repository.committed_for_key(connection, key)
        if durable is not None:
            return self.commit(durable['id'], guard=guard)
        for attempt in range(self.max_commit_retries + 1):
            current_key = key if attempt == 0 else f'{key}:retry:{attempt}'
            with self.engine.connect() as connection:
                row = repository.find_run(connection, self.run_id(current_key))
            if row is not None and row['run_status'] == 'COMMITTED':
                if row['metadata_json']['key'] != current_key:
                    raise DispatchFailure('DATA_INVALID')
                return self.commit(row['id'], guard=guard)
        return None

    def dispatch(self, *, key: str, guard=None, cycle: int | None = None):
        previous = self.recover_committed(key=key, guard=guard)
        if previous is not None:
            return previous
        compute_key = key if cycle is None else f'{key}:claim:{cycle}'
        for attempt in range(self.max_commit_retries + 1):
            current_key = compute_key if attempt == 0 else f'{compute_key}:retry:{attempt}'
            # Every retry takes a NEW consistent snapshot; inference/solve never
            # executes inside commit.py's write transaction.
            computed = self.compute(key=current_key, guard=guard, dispatch_key=key)
            if not computed.has_solution:
                return computed
            result = self.commit(computed.run_id, guard=guard)
            if result.status != 'STALE':
                return result
        return result
