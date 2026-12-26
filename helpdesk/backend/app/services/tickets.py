"""Ticket reception only. Durable jobs remain pending until P5 is implemented."""
from datetime import timedelta
import hashlib,json,uuid
from sqlalchemy import select,insert,update,func
from app.models import *
from app.core.config import APP_ROOT
from app.core.auth import require,get_ticket,is_staff
from app.shared.errors import DomainError
from app.services.commands import expected,event,notify
from app.services.resources import resource_json
from app.modules.policies.service import active_policy
from app.modules.analysis.configuration import analysis_hash
from app.shared.hashing import canonical_hash
from app.modules.tickets.queries import public_ticket, requester_progress
from app.modules.tickets.repository import public_assignment
from app.schemas.enums import Priority

def preliminary_hint(title,description):
    # UC-02 preliminary Critical rules, outside the write transaction; no inference.
    from app.nlp.rules import evidence
    from app.nlp.preprocess import normalize
    data=json.loads((APP_ROOT/'configs/nlp-rules-v1.json').read_text(encoding='utf-8'))['signals']['critical']
    return bool(evidence(normalize(title+'\n'+description),data['patterns'],data.get('exclude',[])))

def add_analysis_job(c,tid,revision,config_hash):
    result=c.execute(insert(jobs).values(type='NLP_ANALYZE',entity_id=tid,input_revision=revision,
        dedupe_key=f'nlp:{tid}:{revision}:{config_hash}'))
    return result.inserted_primary_key[0]

def supervisors(c):
    return c.execute(select(users.c.id).join(user_roles,user_roles.c.user_id==users.c.id).where(users.c.is_active.is_(True),user_roles.c.role_code=='SUPERVISOR')).scalars().all()

def open_review(c,tid,revision,reason,blocker,event_id):
    c.execute(insert(reviews).values(ticket_id=tid,input_revision=revision,reason_code=reason,blocker=blocker,dedupe_key=f'ticket:{tid}:reason:{reason}:revision:{revision}'))
    for uid in supervisors(c): notify(c,uid,tid,event_id,reason,'Ticket cần IT xem xét: '+reason)


def ticket_view(c,p,t):
    staff=is_staff(c,p,t)
    body=public_ticket(t)
    if staff:
        body.update({k:t[k] for k in ('current_analysis_id','category_id','policy_version_id','information_source','validated_revision','validated_by','validated_at','effective_data_hash')})
    from app.modules.analysis.intake.repository import public as intake_public
    body['intake_status']=intake_public(c,t['id'],t['input_revision'])
    owner=public_assignment(c,t['id'])
    body['assignment']=dict(owner) if owner else None
    body['requester_progress']=requester_progress(c,p,t,owner)
    body['comments']=comment_page(c,p,t,1,100)['items']
    return resource_json(body)

def create_ticket(c,p,payload,correlation,hint):
    pr,policy=active_policy(c)
    at=now(); priority=policy.priority_matrix[payload.impact][payload.urgency]
    critical=hint or priority==Priority.P1_CRITICAL
    if critical: priority=Priority.P1_CRITICAL
    due=at+timedelta(minutes=policy.resolution_sla_minutes[priority])
    values=dict(code='HD-'+uuid.uuid4().hex[:20].upper(),requester_id=p.id,**payload.model_dump(mode='json',exclude={'intake_answers'}),
        priority=priority.value,priority_rank=list(Priority).index(priority),policy_version_id=pr['id'],due_at=due,created_at=at,updated_at=at)
    tid=c.execute(insert(tickets).values(**values)).inserted_primary_key[0]
    from app.modules.analysis.intake.repository import store_input
    store_input(c,{'id':tid,'input_revision':1,**values},payload.intake_answers)
    e=event(c,p.id,'CREATED',correlation,tid,after={'input_revision':1,'ticket_status':'OPEN','dispatch_status':'PENDING_ANALYSIS','critical_hint':critical})
    jid=add_analysis_job(c,tid,1,analysis_hash(pr['config_hash']))
    notify(c,p.id,tid,e,'CREATED','Ticket đã được ghi nhận, đang chờ phân tích.')
    if critical: open_review(c,tid,1,'CRITICAL',True,e)
    t=get_ticket(c,p,tid)
    body=ticket_view(c,p,t); body['job_id']=jid
    return 201,body

def supplement_auth(c,p,tid):
    t=get_ticket(c,p,tid,lock=True)
    if not ('ticket.supplement_dept' in p.permissions or ('ticket.supplement_own' in p.permissions and t['requester_id']==p.id)):
        raise DomainError(403,'FORBIDDEN')
    return t

def supplement(c,p,t,payload,correlation,hint):
    expected(t,payload.expected_version)
    owned=c.execute(select(assignments.c.id).where(assignments.c.ticket_id==t['id'],assignments.c.ended_at.is_(None)).with_for_update()).first() is not None
    mode=payload.mode
    if mode=='AUTO': mode='COMMENT' if owned or t['ticket_status']!='OPEN' else 'INPUT'
    changes={k:getattr(payload,k) for k in ('title','description','impact','urgency') if getattr(payload,k) is not None}
    if mode=='COMMENT':
        body='\n'.join(f'{k}: {v}' for k,v in changes.items())
        if payload.intake_answers:
            body+='\n'+payload.intake_answers.service+' — '+payload.intake_answers.symptom
        cid=c.execute(insert(comments).values(ticket_id=t['id'],author_id=p.id,body=body,visibility='PUBLIC_TO_REQUESTER')).inserted_primary_key[0]
        c.execute(update(tickets).where(tickets.c.id==t['id']).values(row_version=t['row_version']+1,updated_at=now()))
        event(c,p.id,'SUPPLEMENT_COMMENTED',correlation,t['id'],after={'comment_id':cid},reason=payload.reason)
        return 200,{'id':t['id'],'mode':'COMMENT','comment_id':cid,'row_version':t['row_version']+1,'input_revision':t['input_revision']}
    if t['ticket_status'] in ('RESOLVED','CLOSED'): raise DomainError(409,'INPUT_CHANGE_NOT_ALLOWED')
    changes={k:(v.value if hasattr(v,'value') else v) for k,v in changes.items() if v!=t[k]}
    if not changes and payload.intake_answers is None: raise DomainError(422,'NO_INPUT_CHANGE')
    revision=t['input_revision']+1
    pr=c.execute(select(policies).where(policies.c.id==t['policy_version_id'])).mappings().one()
    from app.schemas.configuration import Policy
    policy=Policy.model_validate(pr['config_json'])
    priority=policy.priority_matrix[changes.get('impact',t['impact'])][changes.get('urgency',t['urgency'])]
    if hint: priority=Priority.P1_CRITICAL
    # Revision and re-analysis never reset the original SLA deadline.
    due=min(t['due_at'],t['created_at']+timedelta(minutes=policy.resolution_sla_minutes[priority]))
    values=dict(changes,input_revision=revision,row_version=t['row_version']+1,current_analysis_id=None,validated_revision=None,validated_by=None,validated_at=None,
        effective_data_hash=None,due_at=due,updated_at=now())
    old_requirements=[dict(row) for row in c.execute(select(required_skills).where(required_skills.c.ticket_id==t['id'])).mappings()]
    if not owned:
        values.update(dispatch_status='PENDING_ANALYSIS',category_id=None,information_source=None,estimated_minutes=None,remaining_minutes=None,
            priority=priority.value,priority_rank=list(Priority).index(priority))
        # Previous effective snapshot is retained in immutable event/analysis history.
        c.execute(required_skills.delete().where(required_skills.c.ticket_id==t['id']))
    c.execute(update(tickets).where(tickets.c.id==t['id']).values(**values))
    from app.modules.analysis.intake.repository import store_input
    store_input(c,{**dict(t),**values,'id':t['id']},payload.intake_answers)
    e=event(c,p.id,'INPUT_SUPPLEMENTED',correlation,t['id'],before={'input_revision':t['input_revision'],'input':{k:t[k] for k in changes},
        'required_skills':old_requirements,'effective':{k:t[k] for k in ('category_id','priority','estimated_minutes','remaining_minutes','effective_data_hash','current_analysis_id')}},
        after={'input_revision':revision,'input':changes,'owner_preserved':owned},reason=payload.reason)
    jid=add_analysis_job(c,t['id'],revision,analysis_hash(pr['config_hash']))
    if owned: open_review(c,t['id'],revision,'DATA_CHANGED_AFTER_ASSIGNMENT',True,e)
    if priority==Priority.P1_CRITICAL: open_review(c,t['id'],revision,'CRITICAL',True,e)
    return 200,{'id':t['id'],'mode':'INPUT','job_id':jid,'row_version':t['row_version']+1,'input_revision':revision,'owner_preserved':owned}

def comment_auth(c,p,tid,payload):
    t=get_ticket(c,p,tid,lock=True)
    if payload.visibility=='INTERNAL' and not is_staff(c,p,t): raise DomainError(403,'INTERNAL_COMMENT_FORBIDDEN')
    return t

def add_comment(c,p,t,payload,correlation):
    cid=c.execute(insert(comments).values(ticket_id=t['id'],author_id=p.id,body=payload.body,visibility=payload.visibility.value)).inserted_primary_key[0]
    visibility=payload.visibility.value
    e=event(c,p.id,'COMMENT_INTERNAL' if visibility=='INTERNAL' else 'COMMENT_PUBLIC',correlation,t['id'],after={'comment_id':cid})
    if visibility=='PUBLIC_TO_REQUESTER' and p.id!=t['requester_id']:
        notify(c,t['requester_id'],t['id'],e,'COMMENT','Có trao đổi mới trên ticket của bạn.')
    return 201,{'id':cid,'ticket_id':t['id'],'visibility':visibility,'body':payload.body}

def comment_page(c,p,t,page,size):
    q=select(comments).where(comments.c.ticket_id==t['id'])
    if not is_staff(c,p,t): q=q.where(comments.c.visibility=='PUBLIC_TO_REQUESTER')
    count=c.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    rows=[dict(r) for r in c.execute(q.order_by(comments.c.id).offset((page-1)*size).limit(size)).mappings()]
    return resource_json({'items':rows,'total':count,'page':page,'page_size':size})

def event_page(c,p,t,page,size):
    staff=is_staff(c,p,t)
    q=select(events).where(events.c.ticket_id==t['id'])
    if not staff: q=q.where(events.c.type.in_(('CREATED','INPUT_SUPPLEMENTED','SUPPLEMENT_COMMENTED','COMMENT_PUBLIC')))
    count=c.execute(select(func.count()).select_from(q.subquery())).scalar_one()
    rows=[dict(r) for r in c.execute(q.order_by(events.c.id).offset((page-1)*size).limit(size)).mappings()]
    if not staff: rows=[{k:r[k] for k in ('id','ticket_id','type','created_at')} for r in rows]
    return resource_json({'items':rows,'total':count,'page':page,'page_size':size})


