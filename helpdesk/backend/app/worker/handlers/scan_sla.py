"""Durable SLA_SCAN claim adapter; timer opportunities cannot starve in NLP backlog."""
from threading import Event
from types import SimpleNamespace

from app.modules.tickets.sla import SlaService
from app.shared.errors import DomainError
from app.worker import job_repository
from app.worker.runner import JobFailure


class ScanSla:
    def __init__(self, service: SlaService):
        self.service = service

    def __call__(self, context):
        try:
            return self.service.scan(key=f'sla-job:{context.claim.id}', guard=lambda c:
                not context.cancelled.is_set() and job_repository.lock_owned(c, context.claim))
        except DomainError as error:
            code = 'LEASE_EXPIRED' if error.code == 'LEASE_EXPIRED' else 'DATA_INVALID'
            raise JobFailure(code, retryable=code == 'LEASE_EXPIRED') from None

    def timer(self, config, owner, assert_singleton):
        assert_singleton()
        with self.service.engine.begin() as c:
            job_repository.enqueue_sla_scan(c, config.sla_scan_seconds)
            job_repository.recover_expired(c, ('SLA_SCAN',), config.max_attempts)
        with self.service.engine.begin() as c:
            claim = job_repository.claim_next(c, owner, ('SLA_SCAN',), config.lease_seconds, config.max_attempts)
        if claim is None:
            return False
        error = None
        try:
            self(SimpleNamespace(claim=claim, cancelled=Event()))
        except JobFailure as failure:
            error = failure.code, failure.retryable
        except Exception:
            error = 'HANDLER_ERROR', True
        assert_singleton()
        with self.service.engine.begin() as c:
            if error is None:
                job_repository.acknowledge(c, claim)
            else:
                job_repository.fail(c, claim, error[0], retryable=error[1], max_attempts=config.max_attempts,
                    backoff=config.retry_backoff_seconds)
        return True

    def terminal(self, claim):
        result = self.service.recover(f'sla-job:{claim.id}', guard=lambda c: job_repository.lock_failed(c, claim))
        if result is not None:
            with self.service.engine.begin() as c:
                job_repository.acknowledge_failed_replay(c, claim)
        else:
            self.service.record_failure(f'sla-job:{claim.id}', guard=lambda c: job_repository.lock_failed(c, claim))


def install_sla(worker, config):
    if not config.sla_enabled:
        return
    handler = ScanSla(SlaService(worker.engine, warning_minutes=config.sla_warning_minutes))
    worker.handlers['SLA_SCAN'] = handler
    worker.scheduler.callbacks['SLA_SCAN'] = lambda: handler.timer(config, worker.owner, worker._assert_singleton)
