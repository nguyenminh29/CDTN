"""Resources and immutable policy versions, within the single-department protocol."""
from datetime import datetime,timedelta,time,timezone
from zoneinfo import ZoneInfo
from sqlalchemy import select,insert,update,delete,func
from app.models import *
from app.core.auth import require,DomainError
from app.services.commands import expected,event,notify
from app.services.seed import canonical_hash
from app.schemas.configuration import Policy,load_configuration
from app.core.config import APP_ROOT

RESERVED=('ASSIGNED','IN_PROGRESS','WAITING_REQUESTER')
def utc(dt): return dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
def active_policy(c):
    row=c.execute(select(policies).where(policies.c.status=='ACTIVE')).mappings().one()
    return row,Policy.model_validate(row['config_json'])

def validate_policy(c,config):
    taxonomy,_=load_configuration(APP_ROOT/'configs')
    if config.taxonomy_version!=taxonomy.version: raise DomainError(422,'TAXONOMY_MISMATCH')
    catalog={r['id']:r['code'] for r in c.execute(select(skills).where(skills.c.is_active.is_(True))).mappings()}
    for task in config.tasks.values():
        for s in task.required_skills:
            if catalog.get(s.skill_id)!=s.code: raise DomainError(422,'UNKNOWN_SKILL')
    if set(config.category_defaults)-set(c.execute(select(categories.c.code).where(categories.c.is_active.is_(True))).scalars()):
        raise DomainError(422,'UNKNOWN_CATEGORY')

def workload(c,at=None):
    at=utc(at or now()); _,policy=active_policy(c)
    rows=[]
    for t in c.execute(select(technicians).order_by(technicians.c.id)).mappings():
        u=c.execute(select(users).where(users.c.id==t['user_id'])).mappings().one()
        technician_role=c.execute(select(user_roles).where(user_roles.c.user_id==t['user_id'],user_roles.c.role_code=='TECHNICIAN')).first() is not None
        cfg=t['availability_json']; zone=ZoneInfo(cfg['timezone']); local=at.astimezone(zone)
        start=datetime.combine(local.date(),time.fromisoformat(cfg['start']),zone).astimezone(timezone.utc)
        end=datetime.combine(local.date(),time.fromisoformat(cfg['end']),zone).astimezone(timezone.utc)
        lf=datetime.fromisoformat(cfg['leave_from']) if cfg.get('leave_from') else None
        lt=datetime.fromisoformat(cfg['leave_to']) if cfg.get('leave_to') else None
        on_leave=bool(lf and lf<=at<lt)
        if lf and at<lf<end: end=lf
        available=bool(u['is_active'] and technician_role and t['available'] and not on_leave and local.weekday() in cfg['weekdays'] and start<=at<end)
        horizon=min(t['capacity_minutes'],max(0,int((min(end,at+timedelta(minutes=policy.horizon_minutes))-at).total_seconds()//60))) if available else 0
        current=c.execute(select(tickets.c.ticket_status,tickets.c.remaining_minutes).join(assignments,assignments.c.ticket_id==tickets.c.id).where(
            assignments.c.technician_id==t['id'],assignments.c.ended_at.is_(None))).mappings().all()
        reserved=[a for a in current if a['ticket_status'] in RESERVED]
        unknown=any(a['remaining_minutes'] is None for a in reserved)
        load=sum(a['remaining_minutes'] or 0 for a in reserved)
        overload=load>horizon or len(reserved)>t['max_active'] or unknown
        assessed=[dict(r) for r in c.execute(select(technician_skills).where(technician_skills.c.technician_id==t['id'])).mappings()]
        rows.append(dict(technician_id=t['id'],user_id=t['user_id'],resource_version=t['resource_version'],available=available,
            capacity_minutes=t['capacity_minutes'],horizon_minutes=horizon,max_active=t['max_active'],workload_minutes=load,active_count=len(reserved),
            residual_minutes=0 if unknown else max(0,horizon-load),slots=max(0,t['max_active']-len(reserved)),
            overloaded=overload,warnings=['OVERLOAD'] if overload else [],eligible_for_new=available and not overload and horizon>load and t['max_active']>len(reserved),
            availability=cfg,skills=assessed))
    return rows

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

def create_policy(c,p,payload,correlation):
    validate_policy(c,payload.config)
    if c.execute(select(policies.c.id).where(policies.c.version==payload.config.version)).first(): raise DomainError(409,'POLICY_VERSION_EXISTS')
    config=payload.config.model_dump(mode='json')
    pid=c.execute(insert(policies).values(version=payload.config.version,config_json=config,config_hash=canonical_hash(config),status='DRAFT')).inserted_primary_key[0]
    event(c,p.id,'POLICY_CREATED',correlation,after={'policy_id':pid,'version':config['version']},reason=payload.reason)
    return 201,{'id':pid,'version':config['version'],'row_version':1,'status':'DRAFT'}

def activate_policy(c,p,pid,payload,correlation):
    row=c.execute(select(policies).where(policies.c.id==pid).with_for_update()).mappings().first()
    if not row: raise DomainError(404,'POLICY_NOT_FOUND')
    expected(row,payload.expected_version)
    if row['status']!='DRAFT': raise DomainError(409,'POLICY_IMMUTABLE')
    validate_policy(c,Policy.model_validate(row['config_json']))
    c.execute(update(policies).where(policies.c.status=='ACTIVE').values(status='RETIRED',row_version=policies.c.row_version+1))
    c.execute(update(policies).where(policies.c.id==pid).values(status='ACTIVE',row_version=row['row_version']+1,activated_by=p.id,activated_at=now()))
    e=event(c,p.id,'POLICY_ACTIVATED',correlation,after={'policy_id':pid},reason=payload.reason)
    c.execute(insert(jobs).values(type='DISPATCH_WAKEUP',dedupe_key=f'policy-event:{e}'))
    return 200,{'id':pid,'row_version':row['row_version']+1,'status':'ACTIVE'}
