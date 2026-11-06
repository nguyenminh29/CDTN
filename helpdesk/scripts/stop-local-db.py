"""Graceful shutdown of the project instance, never the existing MySQL80 service."""
import json
from pathlib import Path
import pymysql

root = Path(__file__).resolve().parents[1]
cfg = json.loads((root / '.local/db-admin.json').read_text(encoding='utf-8'))
assert cfg['host'] == '127.0.0.1' and cfg['port'] == 3307
with pymysql.connect(**cfg) as conn:
    with conn.cursor() as cur:
        cur.execute('SELECT @@version, @@port, @@datadir')
        version, port, datadir = cur.fetchone()
        assert version.startswith('8.4.') and port == 3307
        assert Path(datadir).resolve() == (root / '.local/mysql-data').resolve()
        cur.execute('SHUTDOWN')
print('Project MySQL shutdown requested.')
