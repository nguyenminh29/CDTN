from app.modules.analysis.intake.contracts import enabled,identity,input_hash
from app.shared.hashing import canonical_hash
from app.schemas.contracts import EffectiveTicketData
from app.schemas.enums import Reason,Priority
from app.schemas.nlp import GateResult

def for_result(result,policy,external_reasons=()):
    from app.nlp.policy import evaluate_gate
    proof=getattr(result,'intake',None)
    if proof is None:
        return evaluate_gate(result.analysis,result.policy_result.effective_data,policy,external_reasons=external_reasons)
    reasons=set(external_reasons)
    if proof['reason']:
        reasons.add(Reason(proof['reason']))
    effective=result.policy_result.effective_data
    if not proof['accepted'] and not reasons:
        reasons.add(Reason.AMBIGUOUS)
    if effective is None:
        reasons.add(Reason.INCOMPLETE_INFO)
    if effective and effective.priority==Priority.P1_CRITICAL:
        reasons.add(Reason.CRITICAL)
    passed=proof['accepted'] and not reasons
    return GateResult(information_pass=passed,auto_ready=passed,
        dispatch_status='READY' if passed else 'REVIEW_REQUIRED',reasons=tuple(sorted(reasons)),manual_validation_used=False)

def persisted_passes(ticket,effective,analysis,policy,policy_hash,record):
    if not enabled(policy) or record is None or record['input'] is None:
        return False
    proof=record['proof_json'];inp=record['input']
    from app.modules.analysis.configuration import analysis_hash
    from app.modules.analysis.intake import rules
    from app.schemas.contracts import AnalysisResult
    from app.platform.config import APP_ROOT
    import json
    if (analysis['ticket_id']!=ticket['id'] or analysis['input_revision']!=ticket['input_revision']
        or record['ticket_id']!=ticket['id'] or record['input_revision']!=ticket['input_revision']
        or analysis['config_hash']!=analysis_hash(policy_hash)):
        return False
    raw=AnalysisResult.model_validate(analysis['raw_result_json']['analysis'])
    original_candidate=json.loads((APP_ROOT/'configs/nlp-candidate-v1.json').read_text(encoding='utf-8'))
    if raw.versions.model_dump(mode='json')!=original_candidate['versions']:
        return False
    if set(raw.flags+raw.review_reasons)&{Reason.CRITICAL,Reason.TEXT_TOO_LONG,Reason.NLP_ERROR,Reason.URGENCY_CONFLICT}:
        return False
    if raw.ticket_id!=ticket['id'] or raw.input_revision!=ticket['input_revision']:
        return False
    if canonical_hash(proof)!=record['proof_hash'] or proof!=analysis['raw_result_json'].get('intake'):
        return False
    if not proof['accepted'] or proof['reason'] or proof['candidate_hash']!=identity():
        return False
    answers=inp['answers_json'];text=ticket['title']+'\n'+ticket['description']
    from .routing import route as choose_route
    actual_task, _ = choose_route(ticket, answers, policy)
    if proof['task']!=actual_task:
        return False
    if (proof['ticket_id']!=ticket['id'] or proof['input_revision']!=ticket['input_revision']
        or record['analysis_id']!=analysis['id'] or record['config_hash']!=analysis['config_hash']
        or proof['policy_hash']!=policy_hash or proof['policy_version']!=policy.version
        or proof['config_hash']!=analysis['config_hash'] or inp['id']!=record['intake_input_id']
        or input_hash(ticket,inp['answers_json'])!=inp['input_hash'] or proof['input_hash']!=inp['input_hash']):
        return False
    saved=EffectiveTicketData.model_validate(proof['effective'])
    # Queue/status/audit commands advance row_version without changing intake.
    # Snapshot/commit fences still compare the fresh row_version independently.
    if (saved.model_dump(exclude={'row_version'})!=effective.model_dump(exclude={'row_version'})
            or saved.information_source!='STRUCTURED_INTAKE' or saved.validation is not None):
        return False
    route=policy.tasks.get(proof['task'])
    if route is None or route.category!=effective.category or route.estimated_minutes!=effective.estimated_minutes:
        return False
    expected={(x.skill_id,x.code,x.min_level,x.mandatory) for x in route.required_skills}
    actual={(x.skill_id,x.code,x.min_level,x.mandatory) for x in effective.required_skills}
    return actual==expected and effective.priority!=Priority.P1_CRITICAL
