"""Read-only current P4 inputs; never parses the final holdout."""
import json,hashlib,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'))
from sqlalchemy import text,inspect
from app.core.config import Settings,APP_ROOT
from app.core.database import Database
out=APP_ROOT/'evidence/2026-11-06/P4-01-05'
out.mkdir(parents=True,exist_ok=True)
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
review=json.loads((APP_ROOT/'evidence/2026-11-06/P3-review-01/verification.json').read_text())
assert all(sha(APP_ROOT/p)==h for p,h in review['current_engine_sha256'].items())
prior=json.loads((APP_ROOT/'evidence/2026-11-06/P3-01-05/input-audit.json').read_text())
assert all(sha(APP_ROOT/p)==h for p,h in prior['prior_files_sha256'].items())
lock=json.loads((APP_ROOT/'configs/config-lock-v1.json').read_text())
assert all(sha(APP_ROOT/p)==h for p,h in lock['files_sha256'].items())
db=Database(Settings().db_config_path)
with db.engine.connect() as c:
 c.exec_driver_sql('START TRANSACTION READ ONLY')
 meta=dict(c.execute(text('SELECT @@version version, @@port port, DATABASE() db, @@datadir datadir, @@transaction_isolation isolation_level')).mappings().one())
 assert Path(meta.pop('datadir')).resolve()==(APP_ROOT/'.local/mysql-data').resolve()
 tables=inspect(c).get_table_names()
 info={t:{'count':c.execute(text('SELECT COUNT(*) FROM `'+t+'`')).scalar_one(),'ddl':c.exec_driver_sql('SHOW CREATE TABLE `'+t+'`').one()[1]} for t in tables}
 c.rollback()
result={'integrity':'PASS','prior_files':len(prior['prior_files_sha256']),'config_lock':'UNCHANGED','mysql':meta,'datadir_matches_project':True,'existing_tables':info,'legacy_database':'NOT_AUDITED_NO_CONNECTION','holdout_access':'HASH_ONLY','source_hashes':{str(p.relative_to(APP_ROOT.parent)):sha(p) for p in (APP_ROOT.parent/'sources').rglob('*') if p.is_file()}}
p=out/'input-audit.json'
assert not p.exists(), 'Preserve original audit'
p.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in result.items() if k!='source_hashes'}))
