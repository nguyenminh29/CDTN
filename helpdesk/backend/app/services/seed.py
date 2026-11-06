"""Non-destructive synthetic seed. Existing records, hashes and history are preserved."""
import hashlib,json,secrets
from datetime import datetime,timezone
from sqlalchemy import select,insert
from pwdlib import PasswordHash
from app.core.config import APP_ROOT
from app.models import *
from app.schemas.configuration import load_configuration
from app.schemas.enums import Role


def canonical_hash(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()

def seed(connection, password):
    if connection.execute(select(events.c.id).where(events.c.type=='SEED_INITIALIZED',events.c.source=='SEED')).first(): return
    taxonomy,policy = load_configuration(APP_ROOT/'configs')
    def ensure(tab, condition, data):
        row=connection.execute(select(tab).where(condition)).mappings().first()
        if row:
            if tab is users and row['email']!=data['email']: raise RuntimeError('Seed identity collision; audit existing users first')
            return row
        result=connection.execute(insert(tab).values(**data))
        return connection.execute(select(tab).where(condition)).mappings().one()
    for role in Role:
        ensure(roles,roles.c.code==role.value,{'code':role.value})
    identities=[(100,'requester','REQUESTER'),(101,'requester2','REQUESTER'),(900,'manager','IT_MANAGER'),
                (901,'supervisor','SUPERVISOR'),(902,'admin','SYSTEM_ADMINISTRATOR')]
    resource=json.loads((APP_ROOT/'configs/resources-v1.json').read_text(encoding='utf-8'))
    identities += [(t['user_id'],("requester2" if t["technician_id"]==1 else f"tech{t['technician_id']}"),'TECHNICIAN') for t in resource['technicians']]
    hashed=PasswordHash.recommended().hash(password)
    for uid,name,role in identities:
        ensure(users,users.c.id==uid,dict(id=uid,email=f'{name}@helpdesk.demo',display_name=name,password_hash=hashed,is_active=True))
        ensure(user_roles,(user_roles.c.user_id==uid)&(user_roles.c.role_code==role),dict(user_id=uid,role_code=role))
    for s in taxonomy.skills:
        ensure(skills,skills.c.id==s.id,dict(id=s.id,code=s.code.value,name=s.code.value,is_active=True))
    for c in taxonomy.categories:
        ensure(categories,categories.c.id==c.id,dict(id=c.id,code=c.code.value,name=c.code.value,is_active=True))
    config=policy.model_dump(mode='json')
    p=ensure(policies,policies.c.version==policy.version,dict(version=policy.version,config_json=config,
        config_hash=canonical_hash(config),status='DRAFT' if connection.execute(select(policies.c.id).where(policies.c.status=='ACTIVE')).first() else 'ACTIVE',activated_by=900,activated_at=now()))
    if p['config_hash'] != canonical_hash(config): raise RuntimeError('Existing seed policy differs; preserve and audit')
    for t in resource['technicians']:
        # Foundation shift is an example date. Retain it as recurring local working hours.
        from zoneinfo import ZoneInfo
        local_start=datetime.fromisoformat(t['shift_start'].replace('Z','+00:00')).astimezone(ZoneInfo(resource['organization_timezone']))
        local_end=datetime.fromisoformat(t['shift_end'].replace('Z','+00:00')).astimezone(ZoneInfo(resource['organization_timezone']))
        availability=dict(timezone=resource['organization_timezone'],weekdays=[0,1,2,3,4],start=local_start.strftime('%H:%M'),end=local_end.strftime('%H:%M'),leave_from=None,leave_to=None)
        ensure(technicians,technicians.c.id==t['technician_id'],dict(id=t['technician_id'],user_id=t['user_id'],department_id=1,
            available=t['available'],max_active=t['max_active'],capacity_minutes=t['capacity_minutes'],resource_version=t['resource_version'],availability_json=availability))
        for s in t['skills']:
            sid=next(x.id for x in taxonomy.skills if x.code==s['code'])
            ensure(technician_skills,(technician_skills.c.technician_id==t['technician_id'])&(technician_skills.c.skill_id==sid),
                dict(technician_id=t['technician_id'],skill_id=sid,level=s['level'],verified_by=900,verified_at=datetime.fromisoformat(s['verified_at'].replace('Z','+00:00')).replace(tzinfo=None)))
    ensure(state,state.c.id==1,dict(id=1,version=1))
    connection.execute(insert(events).values(actor_id=900,type='SEED_INITIALIZED',source='SEED',before_after_json={'seed_version':'seed-p4-v1'},correlation_id='seed-p4-v1'))



