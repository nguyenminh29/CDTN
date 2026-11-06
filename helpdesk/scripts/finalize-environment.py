"""Record the tested environment and pin it only AFTER successful smoke checks."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence/2026-11-05/P0-02'
smoke = json.loads((EVIDENCE / 'smoke-results.json').read_text(encoding='utf-8'))
restart = json.loads((EVIDENCE / 'db-restart.json').read_text(encoding='utf-8'))
assert restart['status'] == 'PASS'
assert smoke['status'] == 'PASS'
assert all(row['status'] == 'PASS' for row in smoke['checks'].values())
check = subprocess.run([sys.executable, '-m', 'pip', 'check'], text=True, capture_output=True)
(EVIDENCE / 'pip-check.txt').write_text(check.stdout + check.stderr, encoding='utf-8')
assert check.returncode == 0
build_log = (EVIDENCE / 'frontend-build.log').read_text(encoding='utf-8-sig')
assert 'built in' in build_log and 'Build failed' not in build_log
frozen = subprocess.check_output([sys.executable, '-m', 'pip', 'freeze', '--all'], text=True)
assert 'torch==2.15.0+cpu' in frozen
(ROOT / 'backend/requirements.lock.txt').write_text(
    '# ENV-20261105-v1: Windows x64 / Python 3.12.14. Generated after smoke PASS.\n'
    '# CPU torch wheels are supplied by the official extra index below.\n'
    '--extra-index-url https://download.pytorch.org/whl/cpu\n' + frozen, encoding='utf-8')
node_path = ROOT / '.runtime/node-v24.22.2-win-x64/node.exe'
node = subprocess.check_output([str(node_path), '--version'], text=True).strip()
npm_cli = node_path.parent / 'node_modules/npm/bin/npm-cli.js'
npm = subprocess.check_output([str(node_path), str(npm_cli), '--version'], text=True).strip()
frontend = json.loads((ROOT / 'frontend/package.json').read_text(encoding='utf-8'))
db, nlp, cp = [smoke['checks'][name] for name in ('mysql','nlp','cp_sat')]
lines = ['ENV-20261105-v1 | P0-02 | Windows x64 | 2026-11-05 (Asia/Barnaul)',
    f'Python: {smoke["python"]}', f'Venv executable: {smoke["executable"]}',
    f'Node: {node}', f'npm: {npm}',
    f'MySQL CONNECTED SERVER: {db["server_version"]}; {db["bind_address"]}:{db["port"]}',
    f'Database: {db["db"]}; account: {db["account"]}; tables: {db["tables_after"]}',
    f'Default engine: {db["default_engine"]}; charset: {db["server_charset"]}; collation: {db["server_collation"]}',
    f'Session timezone: {db["session_timezone"]}; isolation: {db["isolation_level"]}',
    'Secrets: private .local/*.json only; omitted from evidence and lockfiles.',
    'Existing MySQL80/Node22 left in place. Legacy Helpdesk DB remains unaudited.',
    '', 'BACKEND IMPORTED PACKAGES:']
lines.extend(f'{name}=={version}' for name,version in smoke['packages'].items())
lines.extend(['', 'FRONTEND BUILD PACKAGES:'])
lines.extend(f'{name}=={version}' for name,version in (frontend['dependencies'] | frontend['devDependencies']).items())
lines.extend(['', 'VERIFIED:',
    'pip check: PASS', 'TypeScript + Vite build (React / Router / Ant Design fixture): PASS',
    'FastAPI / HTTPX + Pydantic / settings + Argon2 + JWT fixture: PASS',
    'SQLAlchemy / PyMySQL: SELECT server metadata, temporary InnoDB UTF-8 roundtrip + rollback: PASS',
    'Project DB graceful SHUTDOWN / restart / app reconnect without init SQL: PASS',
    f'CP-SAT: {cp["solver_status"]}; objective={cp["objective"]}; assignments={cp["assignments"]}',
    f'MiniLM: torch CPU / offline; revision={nlp["revision"]}; shape={nlp["shape"]}; max_seq_length={nlp["max_seq_length"]}',
    f'Model process load={nlp["process_model_load_seconds"]:.3f}s; first encode={nlp["first_encode_seconds"]:.3f}s; warm batch encode={nlp["warm_encode_seconds"]:.3f}s',
    'Timing: one environment smoke run; not a cold disk benchmark, quality evaluation or final experiment.',
    '', 'BOUNDARY: No business schema, app API/UI, worker, contracts or policy implemented.',
    'P0-03 / P2-01 / P3 / P4-01 and G0 are NOT accepted by these smoke checks.'])
(ROOT / 'environment.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
print('Recorded environment.txt and backend/requirements.lock.txt after smoke PASS.')
