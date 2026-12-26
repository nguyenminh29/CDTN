"""Pure boundary/fencing tests; these do not substitute for real inference/MySQL."""
import ast
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.dialects import mysql

from app.models import jobs
from app.modules.analysis.contracts import AnalysisFailure, AnalysisJob
from app.modules.analysis.service import GUARD_FIELDS, unchanged
from app.platform.config import APP_ROOT
from app.worker import job_repository as repo


@pytest.mark.parametrize('field', GUARD_FIELDS)
def test_every_commit_guard_field_is_compared(field):
    before = dict.fromkeys(GUARD_FIELDS, None)
    after = dict(before)
    assert unchanged(before, after)
    after[field] = 'changed'
    assert not unchanged(before, after)


def test_module_dependency_and_repository_boundaries():
    for folder in ('analysis', 'reviews'):
        for path in (APP_ROOT / 'backend/app/modules' / folder).glob('*.py'):
            tree = ast.parse(path.read_text(encoding='utf-8'))
            imports = [n.module or '' for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
            assert not any(s.startswith(('app.worker', 'app.api', 'fastapi')) for s in imports), path
            if path.name == 'repository.py':
                assert not [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                    and isinstance(n.func, ast.Attribute)
                    and n.func.attr in ('connect', 'begin', 'commit', 'rollback')], path


def test_mysql_claim_fence_contains_owner_attempt_lease_and_lock():
    from datetime import datetime
    claim = repo.Claim(1, 'NLP_ANALYZE', 2, 3, 'owner', 4, datetime(2026, 1, 1), 'dedupe')
    sql = str(select(jobs.c.id).where(repo.owned(claim)).with_for_update().compile(dialect=mysql.dialect()))
    assert all(word in sql for word in ('lease_owner', 'attempt_count', 'lease_until', 'utc_timestamp', 'FOR UPDATE'))
    assert 'utf8mb4_0900_bin' in sql


def test_analysis_hash_alias_is_unchanged():
    from app.services.tickets import analysis_hash as legacy
    from app.modules.analysis.configuration import analysis_hash
    assert legacy is analysis_hash
    assert len(analysis_hash('a' * 64)) == 64


def test_windows_status_reader_does_not_terminate_publisher(tmp_path):
    from threading import Thread
    from time import sleep
    from app.worker.main import write_status
    write_status(tmp_path, {'ready': False})
    reader = (tmp_path / 'status.json').open('rb')

    def release_reader():
        sleep(.04)
        reader.close()

    thread = Thread(target=release_reader)
    thread.start()
    try:
        write_status(tmp_path, {'ready': True})
    finally:
        thread.join()
        reader.close()
    import json
    assert json.loads((tmp_path / 'status.json').read_text()) == {'ready': True}
