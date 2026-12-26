"""Claim fence adapter; dispatch business rules remain in the public service."""
from datetime import datetime, timezone
from math import floor

from app.modules.dispatch.contracts import DispatchFailure
from app.modules.dispatch.service import DispatchService
from app.worker import job_repository
from app.worker.runner import JobFailure


class DispatchBatch:
    def __init__(self, service: DispatchService, *, commit_enabled: bool = False):
        self.service = service
        self.commit_enabled = commit_enabled

    def process(self, *, key, guard=None, cycle=None):
        method = self.service.dispatch if self.commit_enabled else self.service.compute
        extra = {'cycle': cycle} if self.commit_enabled else {}
        result = method(key=key, guard=guard, **extra)
        if getattr(result, 'status', None) == 'STALE':
            raise JobFailure('SNAPSHOT_STALE', retryable=True)
        if getattr(result, 'status', None) == 'REJECTED':
            raise JobFailure('DATA_INVALID', retryable=False)
        return result

    def __call__(self, context):
        try:
            return self.process(key=f'job:{context.claim.id}', cycle=context.claim.attempt,
                guard=lambda c: not context.cancelled.is_set() and job_repository.lock_owned(c, context.claim))
        except DispatchFailure as failure:
            code = str(failure)
            raise JobFailure(code if code in job_repository.ERROR_CODES else 'DATA_INVALID',
                             retryable=code == 'LEASE_EXPIRED') from None

    def timer(self, window_seconds: float):
        key = 'batch-window:' + str(floor(datetime.now(timezone.utc).timestamp() / window_seconds))
        return self.process(key=key)

    def rescan(self, window_seconds: float):
        key = 'resource-rescan-window:' + str(floor(datetime.now(timezone.utc).timestamp() / window_seconds))
        return self.service.rescan(key=key)

    def terminal(self, claim):
        if not self.commit_enabled:
            return
        result = self.service.recover_committed(key=f'job:{claim.id}',
            guard=lambda c: job_repository.lock_failed(c, claim))
        if result is not None:
            with self.service.engine.begin() as connection:
                job_repository.acknowledge_failed_replay(connection, claim)
