"""P0-02 runtime checks, not business/API/assignment acceptance tests."""
import importlib
import importlib.metadata as md
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'evidence/2026-11-05/P0-02'
os.environ['HF_HUB_OFFLINE'] = '1'
os.environ['TRANSFORMERS_OFFLINE'] = '1'
os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
PACKAGES = {'fastapi':'fastapi', 'uvicorn':'uvicorn', 'pydantic':'pydantic',
    'pydantic-settings':'pydantic_settings', 'SQLAlchemy':'sqlalchemy',
    'PyMySQL':'pymysql', 'alembic':'alembic', 'sentence-transformers':'sentence_transformers',
    'transformers':'transformers', 'torch':'torch', 'numpy':'numpy', 'ortools':'ortools',
    'PyJWT':'jwt', 'pwdlib':'pwdlib', 'argon2-cffi':'argon2', 'pytest':'pytest',
    'httpx':'httpx', 'scikit-learn':'sklearn'}


def api_auth():
    import jwt
    from pwdlib import PasswordHash
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from pydantic import BaseModel
    from pydantic_settings import BaseSettings
    import secrets
    class SmokeBody(BaseModel):
        message: str
    class SmokeSettings(BaseSettings):
        value: str = 'smoke'
    assert SmokeSettings().value == 'smoke'
    api = FastAPI()
    @api.post('/environment-smoke')
    def echo(body: SmokeBody):
        return body.model_dump()
    with TestClient(api) as client:
        response = client.post('/environment-smoke', json={'message':'Thử môi trường'})
        assert response.status_code == 200 and response.json()['message'] == 'Thử môi trường'
        assert client.post('/environment-smoke', json={}).status_code == 422
    hasher = PasswordHash.recommended()
    hashed = hasher.hash('environment-smoke-only')
    assert hasher.verify('environment-smoke-only', hashed)
    key = secrets.token_hex(32)
    token = jwt.encode({'sub':'smoke', 'exp':int(time.time()) + 60}, key, algorithm='HS256')
    assert jwt.decode(token, key, algorithms=['HS256'])['sub'] == 'smoke'
    return dict(status='PASS', http_status=200, invalid_body_status=422,
                password_hash='argon2', jwt_algorithm='HS256', scope='in-process fixture only')


def db():
    from sqlalchemy import create_engine, text, URL
    cfg = json.loads((ROOT / '.local/db.json').read_text(encoding='utf-8'))
    assert cfg['host'] == '127.0.0.1' and cfg['port'] == 3307 and cfg['database'] == 'helpdesk_dev'
    url = URL.create('mysql+pymysql', username=cfg['user'], password=cfg['password'],
                     host=cfg['host'], port=cfg['port'], database=cfg['database'], query={'charset':'utf8mb4'})
    engine = create_engine(url, connect_args={'connect_timeout':10}, pool_pre_ping=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("SET time_zone = '+00:00'"))
            result = dict(conn.execute(text('SELECT @@version AS server_version, @@port AS port, '
                '@@datadir AS datadir, DATABASE() AS db, CURRENT_USER() AS account, '
                '@@character_set_server AS server_charset, @@collation_server AS server_collation, '
                '@@session.time_zone AS session_timezone, @@default_storage_engine AS default_engine, '
                '@@transaction_isolation AS isolation_level, @@bind_address AS bind_address')).mappings().one())
            assert result['server_version'].startswith('8.4.') and result['port'] == 3307
            assert Path(result['datadir']).resolve() == (ROOT / '.local/mysql-data').resolve()
            assert result['account'] == 'helpdesk_app@127.0.0.1'
            assert result['server_charset'] == 'utf8mb4' and result['default_engine'] == 'InnoDB'
            result['schema'] = dict(conn.execute(text("SELECT DEFAULT_CHARACTER_SET_NAME AS charset, "
                "DEFAULT_COLLATION_NAME AS collation FROM information_schema.SCHEMATA "
                "WHERE SCHEMA_NAME=DATABASE()")).mappings().one())
            result['grants'] = [row[0] for row in conn.execute(text('SHOW GRANTS'))]
            result['tables_before'] = [row[0] for row in conn.execute(text('SHOW TABLES'))]
            assert result['tables_before'] == []  # New environment, no P4 business schema yet.
            conn.execute(text('CREATE TEMPORARY TABLE p002_runtime_smoke '
                '(id INT PRIMARY KEY, value VARCHAR(100)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4'))
            conn.commit()
            with conn.begin():
                conn.execute(text('INSERT INTO p002_runtime_smoke VALUES (1, :value)'), {'value':'Hỗ trợ CNTT 🔧'})
            tx = conn.begin()
            conn.execute(text('INSERT INTO p002_runtime_smoke VALUES (2, :value)'), {'value':'rollback'})
            tx.rollback()
            rows = conn.execute(text('SELECT id, value FROM p002_runtime_smoke ORDER BY id')).all()
            assert [tuple(row) for row in rows] == [(1, 'Hỗ trợ CNTT 🔧')]
            conn.execute(text('DROP TEMPORARY TABLE p002_runtime_smoke'))
            conn.commit()
            result.update(status='PASS', unicode_roundtrip=True, rollback_verified=True,
                tables_after=[row[0] for row in conn.execute(text('SHOW TABLES'))],
                scope='connectivity + temporary InnoDB table only; not schema/concurrency acceptance')
            assert result['tables_after'] == result['tables_before']
    finally:
        engine.dispose()
    # Init SQL contains secrets and is no longer needed on subsequent starts.
    (ROOT / '.local/mysql-init.sql').unlink(missing_ok=True)
    return result


def solve():
    from ortools.sat.python import cp_model
    model = cp_model.CpModel()
    durations, weights, capacities, slots = [30, 60], [3, 9], [60, 60], [1, 1]
    eligible = {(0,0), (0,1), (1,0)}
    x = {pair:model.new_bool_var(f'x_{pair[0]}_{pair[1]}') for pair in eligible}
    for ticket in range(2):
        model.add(sum(v for (t,k),v in x.items() if t == ticket) <= 1)
    for tech in range(2):
        model.add(sum(durations[t]*v for (t,k),v in x.items() if k == tech) <= capacities[tech])
        model.add(sum(v for (t,k),v in x.items() if k == tech) <= slots[tech])
    model.maximize(sum(weights[t]*v for (t,k),v in x.items()))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 5
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    assert status == cp_model.OPTIMAL
    assignments = sorted(pair for pair, v in x.items() if solver.value(v))
    # Independently aggregate the returned pairs against the tiny fixture.
    assert assignments == [(0,1), (1,0)] and len({t for t,k in assignments}) == 2
    for tech in range(2):
        assigned = [t for t,k in assignments if k == tech]
        assert sum(durations[t] for t in assigned) <= capacities[tech] and len(assigned) <= slots[tech]
    assert all(pair in eligible for pair in assignments)
    return dict(status='PASS', solver_status=solver.status_name(status),
        assignments=assignments, objective=solver.objective_value,
        wall_seconds=solver.wall_time, scope='small runtime fixture, not P3 engine/contract')


def encode():
    import numpy as np
    import torch
    from sentence_transformers import SentenceTransformer
    revision = 'e8f8c211226b894fcb81acc59f3b34ba3efd5f42'
    model_path = ROOT / 'models/minilm' / revision
    torch.set_num_threads(4)
    assert torch.version.cuda is None
    texts = ['Máy tính không kết nối được mạng nội bộ.',
             'Tôi không thể truy cập Internet tại văn phòng.',
             'Cần cài đặt phần mềm kế toán.']
    started = time.perf_counter()
    model = SentenceTransformer(str(model_path), device='cpu', local_files_only=True)
    load_seconds = time.perf_counter() - started
    started = time.perf_counter()
    vectors = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
    first_seconds = time.perf_counter() - started
    started = time.perf_counter()
    warm = model.encode(texts, normalize_embeddings=True, convert_to_numpy=True)
    warm_seconds = time.perf_counter() - started
    assert vectors.shape == (3,384) and np.isfinite(vectors).all()
    assert np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
    assert np.allclose(vectors, warm, atol=1e-6)
    return dict(status='PASS', revision=revision, backend='torch', device=str(model.device),
        shape=list(vectors.shape), max_seq_length=model.max_seq_length, offline=True,
        process_model_load_seconds=load_seconds, first_encode_seconds=first_seconds,
        warm_encode_seconds=warm_seconds, texts=texts, cosine=(vectors@vectors.T).tolist(),
        scope='inference compatibility only; not accuracy, threshold validation or P2-01 acceptance')


def main():
    result = dict(evidence_id='ENV-20261105-v1', timestamp_utc=datetime.now(timezone.utc).isoformat(),
                  python=sys.version, executable=sys.executable, platform=platform.platform(), checks={})
    for name, module in PACKAGES.items():
        importlib.import_module(module)
    result['packages'] = {name:md.version(name) for name in PACKAGES}
    for name, check in [('api_auth',api_auth), ('mysql',db), ('cp_sat',solve), ('nlp',encode)]:
        try:
            result['checks'][name] = check()
            print(f'{name}: PASS', flush=True)
        except Exception as exc:
            # Never serialize DB credentials, URL or raw exception messages.
            result['checks'][name] = dict(status='FAIL', error_type=type(exc).__name__)
            (EVIDENCE / 'smoke-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            raise
    result['status'] = 'PASS'
    (EVIDENCE / 'smoke-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

if __name__ == '__main__':
    main()
