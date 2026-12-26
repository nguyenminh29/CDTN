from dataclasses import dataclass
from datetime import timezone,timedelta
from app.modules.analysis.intake import rules
from app.modules.analysis.intake.contracts import enabled,identity,input_hash
from app.schemas.contracts import EffectiveTicketData,RequiredSkill,effective_fingerprint
from app.schemas.enums import Reason

@dataclass
class Envelope:
    original:object
    policy_result:object
    intake:dict
    @property
    def analysis(self):
        return self.original.analysis
    def model_dump(self,**kwargs):
        return self.original.model_dump(**kwargs)|{'intake':self.intake}


def inquiry_reason(ticket, answers):
    """Describe a blocked question without changing the routing decision."""
    import re
    parts = [ticket['title'], ticket['description']]
    if answers:
        parts.append(answers['symptom'])
    statements = []
    for part in parts:
        for sentence in re.split(r'[.!?;\n]+', part):
            sentence = sentence.strip()
            if not sentence:
                continue
            question = re.match(
                r'^(?:hỏi (?:cách|về|trước)|nhờ (?:hướng dẫn|giải thích)|'
                r'xin (?:hướng dẫn|hỏi)|nếu\b|giả (?:sử|định)\b)',
                sentence, re.IGNORECASE)
            if not question:
                statements.append(sentence)
    has_question = len(statements) < sum(
        bool(s.strip()) for part in parts for s in re.split(r'[.!?;\n]+', part))
    # A concrete incident in any remaining sentence takes precedence.
    if has_question and not rules.active_records('\n'.join(statements)):
        return 'INQUIRY_OR_HYPOTHETICAL'
    return None

def assess(snapshot,base):
    policy=snapshot.policy;t=snapshot.ticket
    if not enabled(policy):
        return base
    answers=t.get('intake_answers')
    text=t['title']+'\n'+t['description']
    decision=None
    reason=rules.screen_text(text)
    if answers:
        from .routing import route as choose_route
        task, reason = choose_route(t, answers, policy)
    else:
        task=None
    reason_map={'INTENT_REVIEW':'INQUIRY_OR_HYPOTHETICAL',
        'CONFIRMATION_OUT_OF_SCOPE':'OTHER','CONFIRMATION_NO_ACTIVE_REQUEST':'AMBIGUOUS',
        'CONFIRMATION_CONFLICT':'AMBIGUOUS','CONFIRMATION_UNCLEAR':'AMBIGUOUS','MAPPING_GAP':'UNKNOWN_SKILL'}
    reason=reason_map.get(reason,reason)
    if task is None and reason in {'AMBIGUOUS', 'INQUIRY_OR_HYPOTHETICAL'}:
        reason = inquiry_reason(t, answers) or reason
    blocking={Reason.CRITICAL,Reason.TEXT_TOO_LONG,Reason.NLP_ERROR,Reason.URGENCY_CONFLICT}
    raw=set(base.analysis.flags)|set(base.analysis.review_reasons)
    if raw&blocking:
        reason=sorted(raw&blocking)[0].value
    if t['priority']=='P1_CRITICAL':
        reason='CRITICAL'
    if not answers and reason is None and base.gate.auto_ready:
        return base
    if task not in policy.tasks:
        task=None
        reason=reason or 'AMBIGUOUS'
    accepted=bool(answers and task and not reason)
    effective=None
    if accepted:
        route=policy.tasks[task]
        requirements=tuple(RequiredSkill(**(s.model_dump()|{'source':'RULE','evidence':answers['symptom']})) for s in route.required_skills)
        created=t['created_at'].replace(tzinfo=timezone.utc) if t['created_at'].tzinfo is None else t['created_at']
        due=t['due_at'].replace(tzinfo=timezone.utc) if t['due_at'].tzinfo is None else t['due_at']
        priority=policy.priority_matrix[t['impact']][t['urgency']]
        due=min(due,created+timedelta(minutes=policy.resolution_sla_minutes[priority]))
        values=dict(category=route.category,required_skills=[s.model_dump(mode='json') for s in requirements],
            impact=t['impact'],urgency=t['urgency'],priority=priority.value,estimated_minutes=route.estimated_minutes,
            due_at=due,policy_version=policy.version,input_revision=t['input_revision'],
            row_version=t['row_version']+1,information_source='STRUCTURED_INTAKE',validation=None)
        from pydantic_core import to_jsonable_python
        values['effective_data_hash']=effective_fingerprint(to_jsonable_python(values))
        effective=EffectiveTicketData.model_validate(values)
    proof=dict(ticket_id=t['id'],input_revision=t['input_revision'],policy_hash=snapshot.policy_hash,
        policy_version=policy.version,config_hash=snapshot.config_hash,candidate_hash=identity(),
        input_hash=input_hash(t,answers),accepted=accepted,reason=reason or ('AMBIGUOUS' if not accepted else None),
        task=task,effective=effective.model_dump(mode='json') if effective else None)
    pr=base.policy_result.model_copy(update={'effective_data':effective,
        'task_codes':(task,) if task else (), 'estimated_minutes':effective.estimated_minutes if effective else None})
    return Envelope(base,pr,proof)
