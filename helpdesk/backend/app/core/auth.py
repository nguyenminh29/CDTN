"""Current-account RBAC and object authorization; roles are never read from JWT."""
from dataclasses import dataclass
from datetime import datetime,timedelta,timezone
import json
import jwt
from pwdlib import PasswordHash
from sqlalchemy import select,and_,or_,exists
from app.models import users,user_roles,tickets,assignments,technicians
from app.core.config import APP_ROOT
from app.shared.errors import DomainError
from app.modules.tickets.access import scope, get_ticket, is_staff
from app.modules.identity.authorization import Principal, PERMISSIONS, principal, require

PASSWORD=PasswordHash.recommended()
DUMMY_HASH=PASSWORD.hash('dummy-password-never-used')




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
