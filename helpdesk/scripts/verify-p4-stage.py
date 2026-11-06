"""Finalize P4 evidence, retaining prior acceptance and checking the actual MySQL schema."""
from datetime import datetime,timezone
import hashlib,json,re,sys,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'backend'))
from sqlalchemy import inspect,select,text,func
from alembic.migration import MigrationContext
from alembic.autogenerate import compare_metadata
from app.models import metadata,tickets,assignments,analyses,jobs,events
from app.core.config import Settings
from app.core.database import Database
OUT=ROOT/'evidence/2026-11-06/P4-01-05'
PLAN=ROOT.parent/'research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def write(p,obj): p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
# Redact temporary test JWTs in failed assertions, retaining the original failure trace.
redacted=[]
for p in OUT.iterdir():
    if p.suffix in ('.log','.xml'):
        content=p.read_text(encoding='utf-8-sig')
        clean=re.sub(r'eyJ[A-Za-z0-9_.-]+','[REDACTED_TEST_TOKEN]',content)
        if clean!=content: p.write_text(clean,encoding='utf-8'); redacted.append(p.name)
root=ET.parse(OUT/'regression-final.xml').getroot()
suites=list(root.iter('testsuite'))
assert all(int(s.get('failures','0'))==int(s.get('errors','0'))==int(s.get('skipped','0'))==0 for s in suites)
cases=list(root.iter('testcase'));p4=[c for c in cases if 'test_p4_mysql' in c.get('classname','')]
assert len(cases)==217 and len(p4)==19
initial=read(OUT/'input-audit.json')
assert all(sha(ROOT.parent/p)==h for p,h in initial['source_hashes'].items())
prior=read(ROOT/'evidence/2026-11-06/P3-01-05/input-audit.json')
changed=[p for p,h in prior['prior_files_sha256'].items() if sha(ROOT/p)!=h]
allowed={'backend/app/main.py','backend/app/core/config.py','backend/app/core/database.py'}
assert all(p.replace('\\','/') in allowed for p in changed),changed
review=read(ROOT/'evidence/2026-11-06/P3-review-01/verification.json')
assert all(sha(ROOT/p)==h for p,h in review['current_engine_sha256'].items())
lock=read(ROOT/'configs/config-lock-v1.json')
assert all(sha(ROOT/p)==h for p,h in lock['files_sha256'].items())
holdout=read(ROOT/'evidence/2026-11-05/P2-02-04/input-audit.json')['test_hashes']
assert all(sha(ROOT.parent/p)==h for p,h in holdout.items())
db=Database(Settings().db_config_path)
with db.engine.connect() as c:
    observed=dict(c.execute(text('SELECT @@version AS version, @@port AS port, DATABASE() AS db, @@datadir AS datadir, @@session.time_zone AS timezone, @@transaction_isolation AS isolation_level')).mappings().one())
    assert Path(observed.pop('datadir')).resolve()==(ROOT/'.local/mysql-data').resolve()
    assert c.execute(text('SELECT version_num FROM alembic_version')).scalar_one()=='p4_002'
    diffs=compare_metadata(MigrationContext.configure(c),metadata)
    assert not diffs,str(diffs)
    counts={t:c.exec_driver_sql('SELECT COUNT(*) FROM `'+t+'`').scalar_one() for t in inspect(c).get_table_names()}
    assert counts['tickets']==counts['ticket_assignments']==counts['nlp_analyses']==counts['worker_jobs']==0
    assert counts['ticket_events']>=1
    # Metadata only; never include credentials or user rows in evidence.
    constraints=[dict(x) for x in c.execute(text('SELECT TABLE_NAME AS table_name,CONSTRAINT_NAME AS name,CONSTRAINT_TYPE AS type FROM information_schema.TABLE_CONSTRAINTS WHERE TABLE_SCHEMA=DATABASE() ORDER BY TABLE_NAME,CONSTRAINT_NAME')).mappings()]
    assert not c.execute(text('SELECT ticket_id FROM ticket_assignments WHERE ended_at IS NULL GROUP BY ticket_id HAVING COUNT(*)>1')).all()
    c.rollback()
write(OUT/'db-final.json',{'server':observed,'datadir_matches_D_project':True,'migration':'p4_002','schema_drift':[],'counts':counts,'constraints':constraints,
    'business_ticket_data_changed':False,'legacy_database':'NOT_AUDITED_NO_CONNECTION','seed_audit_event_present':True})
db.close()
plan=PLAN.read_text(encoding='utf-8')
done=[line.split('|')[1].strip() for line in plan.splitlines() if re.match(r'\| P\d+-\d+ \|.*\| DONE',line)]
assert len(done)==23
for i in range(1,6):
    assert f'P4-0{i}' in done
    assert 'NOT_STARTED' in next(l for l in plan.splitlines() if l.startswith(f'| P5-0{i} |'))
links=0
for p in (PLAN,ROOT/'docs/implementation/p4-backend.md',ROOT/'docs/runbook.md'):
    for target in re.findall(r'\]\(([^)]+)\)',p.read_text(encoding='utf-8')):
        if target.startswith(('http:','https:','#')): continue
        resolved=(p.parent/target.split('#')[0]).resolve()
        assert resolved.exists() or resolved==OUT/'verification.json',(p,target)
        links+=1
http=read(OUT/'http-smoke.json');assert http['result']=='PASS' and http['worker_started'] is False
files=[]
for directory in ('backend/app/api','backend/app/services','backend/app/models','backend/migrations'):
    files+=list((ROOT/directory).rglob('*.py'))
files += [ROOT/p for p in ['backend/app/core/auth.py','backend/app/core/config.py','backend/app/core/database.py','backend/app/main.py','backend/app/schemas/http.py','tests/test_p4_mysql.py','alembic.ini','.env.example','docs/implementation/p4-backend.md','docs/implementation/p4-schema.md','docs/runbook.md']]
files+=list(ROOT.glob('scripts/*p4*.py'))+[ROOT/'scripts/migrate-and-seed.py',PLAN]
files += [p for p in OUT.iterdir() if p.is_file() and p.name not in ('artifact-manifest.json','verification.json')]
manifest={str(p.relative_to(ROOT.parent)).replace('\\','/'):sha(p) for p in sorted(set(files))}
write(OUT/'artifact-manifest.json',manifest)
verification={
 'evidence_id':'BACKEND-P4-20261106-v1','timestamp_utc':datetime.now(timezone.utc).isoformat(),'result':'PASS',
 'completed_tasks':[f'P4-0{i}' for i in range(1,6)],'core_done':23,'core_total':51,
 'gates':{'G0':'RETAINED','G1':'RETAINED','G2':'RETAINED','G3':'NOT_ACCEPTED','G4':'NOT_ACCEPTED','G5':'NOT_ACCEPTED'},
 'tests':{'total_passed':217,'p4_real_mysql_passed':19,'prior_regression_passed':198,'failed':0,'errors':0,'skipped':0,
    'seconds':sum(float(s.get('time','0')) for s in suites),'mysql_clean_schema_install':True,'mysql_schema_model_drift':False,
    'concurrent_unique_key_and_dispatch_lock':True,'fault_rollback_ticket_job_event_notification_response':True,'test_schema_isolated_and_dropped':True},
 'real_http_smoke':http,'db_final':'db-final.json',
 'integrity':{'prior_files_checked':len(prior['prior_files_sha256']),'prior_changes':changed,'engine_source_unchanged':True,
    'locked_configuration_unchanged':True,'holdout_files_hash_checked':len(holdout),'final_test_parsed_or_predicted':False,
    'synced_sources_unchanged':True,'source_cache_temp_evidence_on_D':True,'local_links_checked':links,
    'P5_started':False,'worker_started':False,'assignment_auto_committed':False,'NLP_or_solver_called_in_write_transaction':False},
 'artifact_manifest_sha256':sha(OUT/'artifact-manifest.json'),'redacted_temporary_test_tokens_in_failed_logs':redacted,
 'known_limits':['NLP-QUAL-01 remains OPEN: synthetic validation gate 4/40, not production safety evidence.',
    'ENGINE-QUAL-01 remains OPEN: weighted objective/projection can underperform greedy.',
    'No legacy DB connection: only project MySQL fresh installation accepted; no claim about old data.',
    'No P5 worker/integrated NLP/automatic dispatch or P6 ticket UI; no G3/G4/G5 acceptance.',
    'Nineteen grouped P4 tests do not replace P8 lifecycle, restart/lease and end-to-end concurrency acceptance.',
    'Starlette/httpx test deprecation warning retained; dependency lock unchanged.',
    'Expired idempotency rows are bounded-cleaned on command traffic; no background sweeper while application idle.'],
 'next_phase':'P5 dependencies P4-05/P2-04/P3-04 DONE; begin P5-01 only in the next authorized scope',
 'git_commit':None}
write(OUT/'verification.json',verification)
print(json.dumps({'result':'PASS','tests':len(cases),'mysql_p4_tests':len(p4),'core_done':'23/51','prior_changed':changed,'links':links,'artifacts':len(manifest)},ensure_ascii=False))

