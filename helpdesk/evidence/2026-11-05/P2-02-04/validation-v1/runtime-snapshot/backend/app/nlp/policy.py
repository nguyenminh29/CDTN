"""Pure policy/information gate, no DB, auth command, resource filter or solver."""
from datetime import timedelta

from app.schemas.contracts import EffectiveTicketData, effective_fingerprint
from app.schemas.enums import DispatchStatus, Priority, Reason
from app.schemas.nlp import GateResult, PolicyResult


def apply_policy(request, analysis, task_codes, policy, *, created_at, row_version=1, existing_due_at=None):
    if created_at.utcoffset() != timedelta(0):
        raise ValueError('created_at must be UTC')
    priority = None
    due = None
    if request.impact and request.urgency_reported:
        priority = policy.priority_matrix[request.impact][request.urgency_reported]
        due = created_at + timedelta(minutes=policy.resolution_sla_minutes[priority])
        if existing_due_at is not None:
            if existing_due_at.utcoffset() != timedelta(0):
                raise ValueError('existing_due_at must be UTC')
            due = min(due, existing_due_at)
    estimate = max((policy.tasks[t].estimated_minutes for t in task_codes), default=None)
    effective = None
    if priority and due and estimate and analysis.required_skills and analysis.category != 'OTHER':
        values = dict(category=analysis.category, required_skills=analysis.required_skills,
                      impact=request.impact, urgency=request.urgency_reported, priority=priority,
                      estimated_minutes=estimate, due_at=due, policy_version=policy.version,
                      input_revision=request.input_revision, row_version=row_version,
                      information_source='NLP_POLICY', validation=None)
        # Normalize enum/date/skill values exactly as the handed-off contract does.
        from pydantic_core import to_jsonable_python
        values['effective_data_hash'] = effective_fingerprint(to_jsonable_python(values))
        effective = EffectiveTicketData(**values)
    return PolicyResult(policy_version=policy.version, task_codes=tuple(task_codes), priority=priority,
                        estimated_minutes=estimate, due_at=due, effective_data=effective)


def evaluate_gate(analysis, effective, policy, *, external_reasons=(), resolved_information_reasons=()):
    """Trusted service inputs only. Manual marker cannot override unresolved blockers.

    Pure checking of an existing marker is provided for integration; no supervisor
    command/audit/authorization is implemented or claimed in P2.
    """
    manual = bool(effective and effective.information_source == 'MANUAL_VALIDATED'
                  and effective.validation and effective.input_revision == analysis.input_revision
                  and effective.validation.input_revision == analysis.input_revision
                  and effective.validation.effective_data_hash == effective.effective_data_hash)
    reasons = set(analysis.review_reasons) | set(analysis.flags) | set(external_reasons)
    confidence = {Reason.LOW_SCORE, Reason.LOW_MARGIN}
    information = {Reason.INCOMPLETE_INFO, Reason.AMBIGUOUS, Reason.OTHER, Reason.UNKNOWN_SKILL,
                   Reason.TEXT_TOO_LONG, Reason.POSSIBLE_MULTI_ISSUE, Reason.URGENCY_CONFLICT, Reason.NLP_ERROR}
    if manual:
        reasons -= confidence
        reasons -= set(resolved_information_reasons) & information
    if effective is None or effective.input_revision != analysis.input_revision:
        reasons.add(Reason.INCOMPLETE_INFO)
    if effective:
        catalog = {s.code: s.skill_id for task in policy.tasks.values() for s in task.required_skills}
        if any(catalog.get(s.code) != s.skill_id for s in effective.required_skills):
            reasons.add(Reason.UNKNOWN_SKILL)
    if effective and effective.priority == Priority.P1_CRITICAL:
        reasons.add(Reason.CRITICAL)
    information_pass = not bool(reasons & (information | confidence))
    blocking = reasons & set(policy.review_blockers)
    auto_ready = information_pass and effective is not None and not blocking
    return GateResult(information_pass=information_pass, auto_ready=auto_ready,
                      dispatch_status=DispatchStatus.READY if auto_ready else DispatchStatus.REVIEW_REQUIRED,
                      reasons=tuple(sorted(reasons)), manual_validation_used=manual)
