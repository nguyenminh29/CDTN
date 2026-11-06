"""Current-account RBAC and object authorization; roles are never read from JWT."""
from dataclasses import dataclass
from datetime import datetime,timedelta,timezone
import json
import jwt
from pwdlib import PasswordHash
from sqlalchemy import select,and_,or_,exists
from app.models import users,user_roles,tickets,assignments,technicians
from app.core.config import APP_ROOT

class DomainError(Exception):
    def __init__(self,status,code,message=None,reasons=()):
        self.status,self.code,self.message,self.reasons=status,code,message or code,reasons

PERMISSIONS={
 'REQUESTER':{'ticket.create','ticket.read_own','ticket.supplement_own'},
 'TECHNICIAN':{'ticket.read_assigned','resource.availability_own','resource.read_own'},
 'SUPERVISOR':{'ticket.read_dept','ticket.supplement_dept','dispatch.review','dispatch.override','dispatch.reassign','dispatch.trigger','dispatch.read','resource.read','resource.manage','policy.read'},
 'IT_MANAGER':{'resource.read','resource.manage','policy.read','policy.manage','report.read'},
 'SYSTEM_ADMINISTRATOR':{'resource.manage','resource.availability','user.manage','taxonomy.manage'},
}
PASSWORD=PasswordHash.recommended()
DUMMY_HASH=PASSWORD.hash('dummy-password-never-used')

@dataclass(frozen=True)
class Principal:
    id:int
    email:str
    roles:frozenset
    permissions:frozenset

def principal(c,uid):
    u=c.execute(select(users).where(users.c.id==uid)).mappings().first()
    if not u or not u['is_active']: raise DomainError(401,'ACCOUNT_INACTIVE')
    rs=frozenset(c.execute(select(user_roles.c.role_code).where(user_roles.c.user_id==uid)).scalars())
    return Principal(u['id'],u['email'],rs,frozenset().union(*(PERMISSIONS.get(r,set()) for r in rs)))

def require(p,permission):
    if permission not in p.permissions: raise DomainError(403,'FORBIDDEN')

def secret(settings):
    if settings.jwt_secret:
        value=settings.jwt_secret.get_secret_value()
        if len(value)<32: raise DomainError(503,'AUTH_UNCONFIGURED')
        return value
    try:
        value=json.loads((APP_ROOT/'.local/demo-auth.json').read_text(encoding='utf-8'))['jwt_secret']
        if len(value)>=32: return value
    except (OSError,ValueError,KeyError): pass
    raise DomainError(503,'AUTH_UNCONFIGURED')

def token_for(p,settings):
    t=datetime.now(timezone.utc)
    return jwt.encode({'sub':str(p.id),'iat':t,'exp':t+timedelta(minutes=settings.access_token_minutes),
        'iss':'helpdesk','aud':'helpdesk-api'},secret(settings),algorithm='HS256')

def decode_token(token,settings):
    try:
        data=jwt.decode(token,secret(settings),algorithms=['HS256'],issuer='helpdesk',audience='helpdesk-api',options={'require':['sub','iat','exp']})
        return int(data['sub'])
    except (jwt.PyJWTError,ValueError,TypeError): raise DomainError(401,'INVALID_TOKEN')

def login(c,email,password,settings):
    row=c.execute(select(users).where(users.c.email==email.lower())).mappings().first()
    try: valid=PASSWORD.verify(password,row['password_hash'] if row else DUMMY_HASH)
    except Exception: valid=False
    if not valid or not row or not row['is_active']: raise DomainError(401,'INVALID_CREDENTIALS')
    p=principal(c,row['id'])
    return {'access_token':token_for(p,settings),'token_type':'bearer','expires_in':settings.access_token_minutes*60}

def scope(p):
    clauses=[]
    if 'ticket.read_dept' in p.permissions: return tickets.c.id>0
    if 'ticket.read_own' in p.permissions: clauses.append(tickets.c.requester_id==p.id)
    if 'ticket.read_assigned' in p.permissions:
        clauses.append(exists(select(assignments.c.id).join(technicians,technicians.c.id==assignments.c.technician_id).where(
            assignments.c.ticket_id==tickets.c.id,assignments.c.ended_at.is_(None),technicians.c.user_id==p.id)))
    return or_(*clauses) if clauses else tickets.c.id<0

def get_ticket(c,p,tid,lock=False):
    stmt=select(tickets).where(tickets.c.id==tid,scope(p))
    if lock: stmt=stmt.with_for_update()
    row=c.execute(stmt).mappings().first()
    if not row: raise DomainError(404,'TICKET_NOT_FOUND')
    return dict(row)

def is_staff(c,p,t):
    if 'ticket.read_dept' in p.permissions: return True
    if 'ticket.read_assigned' not in p.permissions: return False
    return c.execute(select(assignments.c.id).join(technicians,technicians.c.id==assignments.c.technician_id).where(
        assignments.c.ticket_id==t['id'],assignments.c.ended_at.is_(None),technicians.c.user_id==p.id)).first() is not None



