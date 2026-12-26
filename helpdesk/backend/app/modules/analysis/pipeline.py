"""Adapter over the pinned NLP implementation; one warmed encoder/reference cache."""
from copy import copy
from datetime import timezone

from app.modules.analysis.contracts import AnalysisFailure, Snapshot
from app.nlp.rules import RuleEngine
from app.nlp.service import NLPService
from app.platform.config import APP_ROOT
from app.schemas.contracts import AnalysisRequest, EffectiveTicketData, effective_fingerprint
from app.schemas.enums import Priority, Reason


def utc(value):
    return value.replace(tzinfo=timezone.utc) if value is not None and value.tzinfo is None else value


class AnalysisPipeline:
    def __init__(self, service: NLPService):
        self.service = service

    def run(self, snapshot: Snapshot):
        # A per-call policy view shares immutable model/reference state. Never
        # mutate the warmed service or reload an encoder for a job.
        view = copy(self.service)
        view.policy = snapshot.policy
        try:
            view.rules = RuleEngine(APP_ROOT / 'configs/nlp-rules-v1.json',
                                    view.taxonomy, snapshot.policy)
            ticket = snapshot.ticket
            request = AnalysisRequest(ticket_id=ticket['id'], input_revision=ticket['input_revision'],
                title=ticket['title'], description=ticket['description'],
                impact=ticket['impact'], urgency_reported=ticket['urgency'], versions=view.versions)
            result = view.run(request, created_at=utc(ticket['created_at']),
                              row_version=ticket['row_version'] + 1,
                              existing_due_at=utc(ticket['due_at']))
        except (ValueError, KeyError):
            raise AnalysisFailure('DATA_INVALID', retryable=False) from None
        if Reason.NLP_ERROR in result.analysis.flags:
            raise AnalysisFailure('HANDLER_ERROR', retryable=True)
        effective = result.policy_result.effective_data
        if effective is not None and ticket['priority'] == Priority.P1_CRITICAL:
            values = effective.model_dump(mode='json')
            values['priority'] = Priority.P1_CRITICAL.value
            values['effective_data_hash'] = effective_fingerprint(values)
            effective = EffectiveTicketData.model_validate(values)
            policy_result = result.policy_result.model_copy(update={
                'priority': Priority.P1_CRITICAL, 'effective_data': effective})
            result = result.model_copy(update={'policy_result': policy_result})
        from app.modules.analysis.intake.service import assess
        return assess(snapshot,result)
