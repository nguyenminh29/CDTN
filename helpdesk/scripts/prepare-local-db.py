"""Prepare credentials/init SQL for a NEW project-owned MySQL instance only."""
import json
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
local = root / '.local'
local.mkdir(exist_ok=True)
data = local / 'mysql-data'
if data.exists() or (local / 'db.json').exists():
    raise SystemExit('Refusing to overwrite an existing local database/config.')
runtime = root / '.runtime' / 'mysql-8.4.13-winx64'
assert (runtime / 'bin' / 'mysqld.exe').is_file()
app_password, admin_password = secrets.token_hex(24), secrets.token_hex(24)
for filename, user, password in [('db.json', 'helpdesk_app', app_password),
                                 ('db-admin.json', 'root', admin_password)]:
    (local / filename).write_text(json.dumps(dict(host='127.0.0.1', port=3307,
        user=user, password=password, database='helpdesk_dev'), indent=2), encoding='utf-8')
(local / 'mysql-init.sql').write_text(
    f"ALTER USER 'root'@'localhost' IDENTIFIED BY '{admin_password}';\n"
    f"CREATE USER 'root'@'127.0.0.1' IDENTIFIED BY '{admin_password}';\n"
    "GRANT ALL PRIVILEGES ON *.* TO 'root'@'127.0.0.1' WITH GRANT OPTION;\n"
    "CREATE DATABASE helpdesk_dev CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;\n"
    f"CREATE USER 'helpdesk_app'@'127.0.0.1' IDENTIFIED BY '{app_password}';\n"
    "GRANT ALL PRIVILEGES ON helpdesk_dev.* TO 'helpdesk_app'@'127.0.0.1';\n",
    encoding='utf-8')
ini = f'''[mysqld]
basedir={runtime.as_posix()}
datadir={data.as_posix()}
bind-address=127.0.0.1
port=3307
mysqlx=OFF
skip-name-resolve=ON
character-set-server=utf8mb4
collation-server=utf8mb4_0900_ai_ci
default-time-zone=+00:00
default-storage-engine=InnoDB
innodb-buffer-pool-size=128M
log-error={(local / 'mysql-error.log').as_posix()}
pid-file={(local / 'mysql.pid').as_posix()}
'''
(local / 'my.ini').write_text(ini, encoding='utf-8')
print('Prepared local-only MySQL config and private credentials (values not logged).')
