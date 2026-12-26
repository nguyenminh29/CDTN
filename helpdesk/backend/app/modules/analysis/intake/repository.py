from sqlalchemy import select,insert
from app.modules.analysis.intake.models import ticket_intake_inputs as inputs,intake_assessments as assessments
from app.modules.analysis.intake.contracts import input_hash
from app.shared.hashing import canonical_hash

def get_input(c,tid,rev):
    row=c.execute(select(inputs).where(inputs.c.ticket_id==tid,inputs.c.input_revision==rev)).mappings().first()
    return dict(row) if row else None

def store_input(c,ticket,answers):
    if answers is None:
        return
    payload=answers.model_dump(mode='json')
    c.execute(insert(inputs).values(ticket_id=ticket['id'],input_revision=ticket['input_revision'],
        answers_json=payload,input_hash=input_hash(ticket,payload)))

def append(c,snapshot,analysis_id,result):
    proof=getattr(result,'intake',None)
    if proof is None:
        return
    c.execute(insert(assessments).values(analysis_id=analysis_id,ticket_id=snapshot.ticket['id'],
        intake_input_id=snapshot.ticket.get('intake_input_id'),input_revision=snapshot.ticket['input_revision'],
        config_hash=snapshot.config_hash,proof_json=proof,proof_hash=canonical_hash(proof)))

def gate_record(c,analysis_id):
    row=c.execute(select(assessments).where(assessments.c.analysis_id==analysis_id)).mappings().first()
    if row is None:
        return None
    item=dict(row)
    item['input']=get_input(c,row['ticket_id'],row['input_revision'])
    return item

def public(c,tid,rev):
    row=c.execute(select(assessments).where(assessments.c.ticket_id==tid,
        assessments.c.input_revision==rev).order_by(assessments.c.id.desc())).mappings().first()
    inp=get_input(c,tid,rev)
    if row is None:
        return {'status':'PENDING','needs_clarification':False,'answers':inp['answers_json'] if inp else None}
    proof=row['proof_json']
    return {'status':'ACCEPTED' if proof['accepted'] else 'REVIEW',
        'needs_clarification':not inp and proof['reason'] in ('AMBIGUOUS','LOW_SCORE','LOW_MARGIN','INCOMPLETE_INFO'),
        'reason':proof['reason'],'task':proof['task'],'answers':inp['answers_json'] if inp else None}
