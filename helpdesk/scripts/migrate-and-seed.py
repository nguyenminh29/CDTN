"""Migrate only the audited project database, then insert absent synthetic seed records."""
import json,secrets,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from alembic.config import Config
from alembic import command
from sqlalchemy import inspect,select,func
from app.core.config import Settings
from app.core.database import Database
from app.services.seed import seed
from app.models import metadata
out=ROOT/'evidence/2026-11-06/P4-01-05'
audit=json.loads((out/'input-audit.json').read_text(encoding='utf-8'))
assert audit['integrity']=='PASS' and audit['mysql']['db']=='helpdesk_dev'
db=Database(Settings().db_config_path)
with db.engine.connect() as c:
    current=c.exec_driver_sql('SELECT DATABASE(), @@port, @@version, @@datadir').one()
    assert current[0]=='helpdesk_dev' and current[1]==3307 and current[2].startswith('8.4.')
    assert Path(current[3]).resolve()==(ROOT/'.local/mysql-data').resolve(), 'Unexpected DB location; audit before migration'
    names=inspect(c).get_table_names()
    if names and 'alembic_version' not in names: raise RuntimeError('Unknown tables: backup/clone and map before migration')
    before={t:c.exec_driver_sql('SELECT COUNT(*) FROM `'+t+'`').scalar_one() for t in names}
    c.rollback()
    cfg=Config(str(ROOT/'alembic.ini'))
    cfg.attributes['connection']=c
    command.upgrade(cfg,'head')
    c.commit()
private=ROOT/'.local/demo-auth.json'
if not private.exists():
    private.write_text(json.dumps({'password':secrets.token_urlsafe(24),'jwt_secret':secrets.token_urlsafe(48)}),encoding='utf-8')
password=json.loads(private.read_text(encoding='utf-8'))['password']
with db.engine.begin() as c: seed(c,password)
with db.engine.connect() as c:
    counts={t:c.exec_driver_sql('SELECT COUNT(*) FROM `'+t+'`').scalar_one() for t in inspect(c).get_table_names()}
    schema={t:c.exec_driver_sql('SHOW CREATE TABLE `'+t+'`').one()[1] for t in inspect(c).get_table_names()}
    assert all(counts[t]>=n for t,n in before.items())
    (out/'schema-current.json').write_text(json.dumps({'before_counts':before,'after_counts':counts,'ddl':schema},indent=2),encoding='utf-8')
print(json.dumps({'migration':'p4_002','tables':len(counts),'counts':counts,'private_auth_file':'.local/demo-auth.json (never evidence)'}))


