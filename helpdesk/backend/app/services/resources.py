"""Resources and immutable policy versions, within the single-department protocol."""
from datetime import datetime
from sqlalchemy import select,insert,update,delete,func
from app.models import *
from app.core.auth import require
from app.shared.errors import DomainError
from app.modules.policies.service import active_policy,validate_policy,create_policy,activate_policy
from app.services.commands import expected,event,notify
from app.shared.hashing import canonical_hash

from app.modules.resources.queries import workload, RESERVED
from app.modules.resources.availability import utc

def resource_auth(c,p,tid,permission,own=False):
    t=c.execute(select(technicians).where(technicians.c.id==tid).with_for_update()).mappings().first()
    if not t: raise DomainError(404,'TECHNICIAN_NOT_FOUND')
    if permission not in p.permissions:
        if not (own and 'resource.availability_own' in p.permissions and t['user_id']==p.id): raise DomainError(403,'FORBIDDEN')
    return dict(t)

def change_resource(c,p,t,kind,payload,correlation):
    expected(t,payload.expected_version,'resource_version')
    if kind=='skills':
        if t['user_id']==p.id: raise DomainError(403,'CANNOT_SELF_VERIFY')
        ids=[s.skill_id for s in payload.skills]
        if set(ids)!=set(c.execute(select(skills.c.id).where(skills.c.id.in_(ids),skills.c.is_active.is_(True))).scalars()): raise DomainError(422,'UNKNOWN_SKILL')
        c.execute(delete(technician_skills).where(technician_skills.c.technician_id==t['id']))
        for s in payload.skills: c.execute(insert(technician_skills).values(technician_id=t['id'],skill_id=s.skill_id,level=s.level,verified_by=p.id,verified_at=now()))
        values={}
    elif kind=='capacity': values=dict(capacity_minutes=payload.capacity_minutes,max_active=payload.max_active)
    else:
        data=payload.model_dump(mode='json',exclude={'reason','expected_version','available'})
        values=dict(available=payload.available,availability_json=data)
    values['resource_version']=t['resource_version']+1
    c.execute(update(technicians).where(technicians.c.id==t['id']).values(**values))
    after=next(r for r in workload(c) if r['technician_id']==t['id'])
    # Audit JSON is sanitized: no account/password fields.
    e=event(c,p.id,'RESOURCE_'+kind.upper(),correlation,before={'technician_id':t['id'],'resource_version':t['resource_version']},
        after={'technician_id':t['id'],'resource_version':after['resource_version'],'warnings':after['warnings']},reason=payload.reason)
    c.execute(insert(jobs).values(type='DISPATCH_WAKEUP',dedupe_key=f'resource-event:{e}'))
    if after['overloaded']:
        for uid in c.execute(select(user_roles.c.user_id).join(users,users.c.id==user_roles.c.user_id).where(user_roles.c.role_code=='SUPERVISOR',users.c.is_active.is_(True))).scalars():
            notify(c,uid,None,e,'OVERLOAD','Nguồn lực đang vượt tải; không nhận thêm việc.')
    # JSON response is frozen with the command; datetime skill audit is ISO UTC.
    return 200,resource_json(after)

def resource_json(row):
    from fastapi.encoders import jsonable_encoder
    return jsonable_encoder(row,custom_encoder={datetime:lambda d:utc(d).isoformat().replace('+00:00','Z')})
