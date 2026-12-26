from pathlib import Path
import hashlib,json
from pydantic import BaseModel,ConfigDict,Field
from app.platform.config import APP_ROOT
from app.shared.hashing import canonical_hash

class IntakeAnswers(BaseModel):
    model_config=ConfigDict(extra='forbid',frozen=True,str_strip_whitespace=True)
    service:str=Field(min_length=1,max_length=150)
    symptom:str=Field(min_length=1,max_length=1600)

def candidate():
    cfg=json.loads((APP_ROOT/'configs/intake-candidate-v1.json').read_text(encoding='utf-8'))
    for name,value in cfg['runtime_hashes'].items():
        if hashlib.sha256((APP_ROOT/name).read_bytes()).hexdigest()!=value:
            raise ValueError('INTAKE_CANDIDATE_DRIFT')
    return cfg

def enabled(policy):
    cfg=candidate()
    return cfg['enabled'] and policy.version==cfg['policy_version']

def identity():
    return canonical_hash(candidate())

def intake_policy_hash():
    from app.schemas.configuration import Policy
    policy = Policy.model_validate_json((APP_ROOT/'configs/policy-intake-v1.json').read_text(encoding='utf-8'))
    return canonical_hash(policy.model_dump(mode='json'))

def input_hash(ticket,answers):
    return canonical_hash({k:ticket[k] for k in ('title','description','impact','urgency')} | {'answers':answers})


def integration_pin():
    candidate()
    pin = json.loads((APP_ROOT/'.local/integration-instance.json').read_text(encoding='utf-8'))
    if pin['version'] != 'intake-main-pin-20261202-01':
        raise ValueError('INTAKE_INSTANCE_PIN_INVALID')
    data = Path(pin['datadir'])
    executable = Path(pin['executable'])
    if (not data.is_absolute() or data.drive.upper() != 'D:' or not data.is_dir()
            or data.resolve() != data or data.is_junction() or data.is_symlink()
            or pin['migration'] != 'p4_003_intake' or pin['server_version'] != '8.4.13'
            or pin['schemas'] != ['helpdesk_p5_test_fa56dd5b850c']
            or pin['port'] != 3307 or pin['production_cutover_approved'] is not True
            or not executable.is_absolute() or executable.drive.upper() != 'D:'
            or hashlib.sha256(executable.read_bytes()).hexdigest() != pin['executable_sha256']):
        raise ValueError('INTAKE_INSTANCE_PIN_INVALID')
    return pin

def database_scope(host, port, schema):
    if host != '127.0.0.1':
        return None
    pin = integration_pin()
    if port == pin['port'] and schema in pin['schemas']:
        return pin
    return None

def allowed_database(host,port,schema):
    if host!='127.0.0.1':
        return False
    try:
        if database_scope(host, port, schema) is not None:
            return True
        if port == 3307:
            import re
            return re.fullmatch(r'helpdesk_p5_test_[a-f0-9]{12}', schema or '') is not None
        return False
    except (ValueError,OSError,KeyError):
        return False
