"""Translate runtime claim ownership to the public analysis service."""
from app.modules.analysis.contracts import AnalysisFailure, AnalysisJob
from app.modules.analysis.service import AnalysisService
from app.worker import job_repository as repository
from app.worker.runner import JobFailure


def job_input(claim):
    if claim.entity_id is None or claim.input_revision is None:
        raise JobFailure('DATA_INVALID', retryable=False)
    return AnalysisJob(claim.id, claim.entity_id, claim.input_revision, claim.dedupe_key)


class AnalyzeTicket:
    def __init__(self, service: AnalysisService):
        self.service = service

    def __call__(self, context):
        if context.cancelled.is_set():
            raise JobFailure('LEASE_EXPIRED', retryable=True)
        try:
            return self.service.process(job_input(context.claim),
                lambda c: not context.cancelled.is_set() and repository.lock_owned(c, context.claim))
        except AnalysisFailure as failure:
            raise JobFailure(failure.code, retryable=failure.retryable) from None

    def terminal(self, claim):
        outcome = self.service.terminal_failure(job_input(claim),
                                               lambda c: repository.lock_failed(c, claim))
        if outcome is not None and outcome.state == 'REPLAY':
            with self.service.engine.begin() as c:
                repository.acknowledge_failed_replay(c, claim)
