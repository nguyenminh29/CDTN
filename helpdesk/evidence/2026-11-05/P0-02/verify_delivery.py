"""Verify P0-02 evidence/source links, scope, locks and preservation of references."""
import hashlib
import importlib.metadata as md
import json
import re
from datetime import datetime, timezone
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent
APP = EVIDENCE.parents[2]
WORKSPACE = APP.parent
PLAN = WORKSPACE / 'research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md'


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


before = read_json(EVIDENCE / 'reference-hashes-before.json')
changed = [row['path'] for row in before if sha(Path(row['path'])).lower() != row['sha256'].lower()]
assert len(changed) == 1 and Path(changed[0]).name == PLAN.name
pilot = read_json(APP / 'evidence/2026-11-04/P0-01/pilot-hashes-before.json')
assert all(sha(Path(row['path'])).lower() == row['sha256'].lower() for row in pilot)
assert list((WORKSPACE / 'sources').rglob('*')) == []

smoke = read_json(EVIDENCE / 'smoke-results.json')
assert smoke['status'] == 'PASS' and all(v['status'] == 'PASS' for v in smoke['checks'].values())
assert read_json(EVIDENCE / 'db-restart.json')['status'] == 'PASS'
assert not (APP / '.local/mysql-init.sql').exists()
lock = (APP / 'backend/requirements.lock.txt').read_text(encoding='utf-8')
for name, version in smoke['packages'].items():
    assert re.search(rf'^{re.escape(name)}=={re.escape(version)}$', lock, re.I | re.M), name
    assert md.version(name) == version
package = read_json(APP / 'frontend/package.json')
npm_lock = read_json(APP / 'frontend/package-lock.json')
for key in ['dependencies','devDependencies','engines']:
    assert package[key] == npm_lock['packages'][''][key]
for name, version in (package['dependencies'] | package['devDependencies']).items():
    assert npm_lock['packages'][f'node_modules/{name}']['version'] == version
build = (EVIDENCE / 'frontend-build.log').read_text(encoding='utf-8-sig')
assert 'built in' in build and 'Build failed' not in build
assert (APP / 'frontend/environment-smoke/.smoke-dist/index.html').exists()
assert 'No broken requirements found.' in (EVIDENCE / 'pip-check.txt').read_text()

plan = PLAN.read_text(encoding='utf-8')
task_rows = [line for line in plan.splitlines() if re.match(r'^\| P\d+-\d+ \|', line)]
done_rows = [line for line in task_rows if line.split('|')[-2].strip().startswith('DONE')]
assert len(task_rows) == 51 and len(done_rows) == 2
assert any(line.startswith('| P0-02 |') for line in done_rows)
assert any(line.startswith('| P0-03 |') and 'NOT_STARTED' in line for line in task_rows)
assert not (APP / 'backend/app/main.py').exists() and not (APP / 'backend/migrations').exists()

missing_links = []
for document in [PLAN, APP / 'docs/implementation/environment.md']:
    for target in re.findall(r'\[[^\]]+\]\(([^)]+)\)', document.read_text(encoding='utf-8')):
        if '://' not in target and not target.startswith('#'):
            local = target.split('#')[0]
            resolved = (document.parent / local).resolve()
            if resolved == (EVIDENCE / 'verification.json').resolve():
                continue  # This report is produced below only after all assertions pass.
            if not resolved.exists():
                missing_links.append(dict(document=document.name, target=target))
assert not missing_links, missing_links

maintained = [APP / '.gitignore', APP / 'environment.txt', APP / 'docs/implementation/environment.md', PLAN]
maintained += list((APP / 'scripts').glob('*'))
maintained += list((APP / 'backend').glob('requirements*'))
maintained += [APP / 'frontend' / name for name in ['package.json','package-lock.json','.node-version']]
maintained += list((APP / 'frontend/scripts').glob('*.mjs'))
maintained += list((APP / 'frontend/environment-smoke').glob('*.*'))
maintained += [path for path in EVIDENCE.iterdir() if path.is_file()
               and path.name not in ['verification.json','artifact-manifest.json']]
maintained = [path for path in maintained if path.is_file()]
passwords = [read_json(APP / '.local' / filename)['password'] for filename in ['db.json','db-admin.json']]
leaks = [str(path.relative_to(WORKSPACE)) for path in maintained
         if any(value.encode() in path.read_bytes() for value in passwords)]
assert not leaks
ignore = (APP / '.gitignore').read_text()
assert all(pattern in ignore for pattern in ['.local/','.runtime/','.venv/','models/','**/node_modules/'])

manifest = [dict(path=path.relative_to(WORKSPACE).as_posix(), bytes=path.stat().st_size,
                 sha256=sha(path)) for path in sorted(set(maintained))]
(EVIDENCE / 'artifact-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
result = dict(status='PASS', evidence_id='ENV-20261105-v1',
    timestamp_utc=datetime.now(timezone.utc).isoformat(),
    checks=dict(runtime_smoke='PASS', db_restart='PASS', python_pins='PASS', npm_lock='PASS',
        frontend_build='PASS', secret_scan='PASS', links='PASS', scope='P0-02 only'),
    reference_files_checked=len(before), reference_changes=['research/' + PLAN.name],
    pilot_files_unchanged=len(pilot), sources_files_changed=0,
    core_tasks_done=len(done_rows), core_task_count=len(task_rows),
    artifact_manifest='artifact-manifest.json', artifact_count=len(manifest),
    limits=['No legacy DB audit without connection', 'No business schema/app/worker acceptance',
            'No NLP accuracy/thresholds, engine implementation or final experiment acceptance',
            'G0 not reached'])
(EVIDENCE / 'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
