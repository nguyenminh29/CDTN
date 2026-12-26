"""Desktop launch buttons for the accepted main and the isolated intake trial.

No initialization, migration, seed, credential changes, or historical receipt writes.
Unknown listeners/processes are preserved. Only receipt-proven processes are stopped.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import ctypes
from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import time
import urllib.request
import webbrowser

ROOT = Path(__file__).resolve().parents[1]
CONTROL = ROOT / '.local/demo-launcher'
PYTHON = ROOT / '.venv/Scripts/python.exe'
NODE = ROOT / '.runtime/node-v24.22.2-win-x64/node.exe'
MYSQL = ROOT / '.runtime/mysql-8.4.13-winx64/bin/mysqld.exe'
IDENTITY_KEYS = ('ProcessId', 'CreationDate', 'ExecutablePath', 'CommandLine')


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf-8-sig'))


def physical(path: Path) -> Path:
    """Reject junctions as well as symlinks before using a project-owned path."""
    path = Path(os.path.abspath(path))
    require(path.is_relative_to(ROOT) and path.drive.upper() == 'D:', 'PATH_OUTSIDE_PROJECT')
    for item in (path, *path.parents):
        if item.exists():
            require(not (getattr(item.lstat(), 'st_file_attributes', 0) & 0x400), 'REPARSE_PATH')
    return path


def occupied(port: int) -> bool:
    with socket.socket() as connection:
        connection.settimeout(.5)
        return connection.connect_ex(('127.0.0.1', port)) == 0


def processes() -> list[dict]:
    command = ('Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,'
               "@{N='CreationDate';E={$_.CreationDate.ToUniversalTime().Ticks.ToString()}},"
               'ExecutablePath,CommandLine | ConvertTo-Json -Compress')
    result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command],
                            capture_output=True, text=True, encoding='utf-8', errors='replace',
                            check=True, timeout=45, creationflags=subprocess.CREATE_NO_WINDOW)
    value = json.loads(result.stdout) if result.stdout.strip() else []
    return value if isinstance(value, list) else [value]


def same_process(record: dict, actual: dict) -> bool:
    return all(record.get(key) == actual.get(key) for key in IDENTITY_KEYS)


def alive(record: dict, snapshot: list[dict]) -> bool:
    actual = next((p for p in snapshot if p['ProcessId'] == record['ProcessId']), None)
    # Reused PIDs are neither ours nor safe to terminate.
    return actual is not None and same_process(record, actual)


def tree(record: dict, snapshot: list[dict]) -> list[dict]:
    if not alive(record, snapshot):
        return []
    result = [next(p for p in snapshot if p['ProcessId'] == record['ProcessId'])]
    known = {record['ProcessId']}
    while True:
        created = {p['ProcessId']: int(p['CreationDate']) for p in result}
        children = [p for p in snapshot if p['ParentProcessId'] in known and p['ProcessId'] not in known
                    and int(p['CreationDate']) >= created[p['ParentProcessId']]]
        if not children:
            return result
        result.extend(children)
        known.update(p['ProcessId'] for p in children)


@dataclass
class Profile:
    port: int
    app: Path
    db_port: int
    api_port: int
    ini: Path
    datadir: Path
    admin: Path
    db_file: Path
    worker_file: Path
    worker_dir: Path
    candidate: str
    schema: str
    auth: Path | None = None

    @property
    def ui_url(self) -> str:
        return f'http://127.0.0.1:{self.port}'

    @property
    def api_url(self) -> str:
        return f'http://127.0.0.1:{self.api_port}'


def profile(port: int) -> Profile:
    if port == 5173:
        return Profile(port, ROOT, 3307, 8000, ROOT/'.local/my.ini', ROOT/'.local/mysql-data',
                       ROOT/'.local/db-admin.json', ROOT/'.local/showcase/db.json',
                       ROOT/'.local/main-intake-worker.json', ROOT/'.local/main-intake-worker',
                       'intake-main-inquiry-reason-20261212-01', 'helpdesk_p5_test_fa56dd5b850c')
    base = ROOT/'.local/intent-integration-20261129-01'
    app = base/'app'
    return Profile(port, app, 50273, 53898, base/'my.ini', base/'mysql-data',
                   base/'private/admin-db.json', app/'.local/db.json', app/'.local/worker-config.json',
                   app/'.local/worker', 'recall19-5174-20261211-01',
                   'helpdesk_intake_restore_20261129_01', base/'private/auth.json')


def validate(p: Profile) -> None:
    for path in (ROOT, p.app, PYTHON, NODE, MYSQL, p.ini, p.datadir, p.admin, p.db_file,
                 p.worker_file, p.worker_dir, CONTROL):
        physical(path)
    require((p.datadir/'auto.cnf').is_file(), 'EXISTING_DATABASE_REQUIRED')
    for name in ('nlp-candidate-v1.json', 'intake-candidate-v1.json'):
        candidate = read_json(p.app/'configs'/name)
        if name.startswith('intake'):
            require(candidate['version'] == p.candidate, 'CANDIDATE_VERSION_CHANGED')
        for relative, expected in candidate['runtime_hashes'].items():
            path = physical(p.app / relative)
            require(hashlib.sha256(path.read_bytes()).hexdigest() == expected, 'CANDIDATE_HASH_CHANGED')
    db, worker = read_json(p.db_file), read_json(p.worker_file)
    require(db['host'] == '127.0.0.1' and db['port'] == p.db_port and
            db['database'] == p.schema == worker['schema_name'], 'DATABASE_CONFIG_CHANGED')
    require(Path(worker['db_config_file']).resolve() == p.db_file.resolve() and
            Path(worker['runtime_dir']).resolve() == p.worker_dir.resolve(), 'WORKER_PATH_CHANGED')
    require(worker.get('analysis_enabled', True) and worker['dispatch_enabled'] and
            worker['dispatch_commit_enabled'] and not worker.get('sla_enabled', False), 'WORKER_FLAGS_CHANGED')
    options = {}
    for line in p.ini.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith(('#', ';')) or line == '[mysqld]':
            continue
        key, separator, value = line.partition('=')
        require((bool(separator) or (p.port == 5174 and line == 'skip-log-bin')) and key not in options,
                'MYSQL_INI_INVALID')
        options[key] = value
    # Match the existing start-local-db option whitelist, with each profile's pinned paths.
    paths = {'basedir': MYSQL.parent.parent, 'datadir': p.datadir,
             'log-error': p.ini.parent/'mysql-error.log', 'pid-file': p.ini.parent/'mysql.pid'}
    values = {'bind-address': '127.0.0.1', 'port': str(p.db_port), 'mysqlx': 'OFF',
              'skip-name-resolve': 'ON', 'character-set-server': 'utf8mb4',
              'collation-server': 'utf8mb4_0900_ai_ci', 'default-time-zone': '+00:00',
              'default-storage-engine': 'InnoDB', 'innodb-buffer-pool-size': '128M'}
    if p.port == 5174:
        values = {'bind-address': '127.0.0.1', 'port': '50273', 'mysqlx': '0', 'skip-log-bin': '',
                  'innodb-buffer-pool-size': '64M', 'performance-schema': 'OFF'}
    require(set(options) == set(paths) | set(values), 'MYSQL_OPTIONS_CHANGED')
    require(all(Path(options[key]).resolve() == physical(value).resolve() for key, value in paths.items()),
            'MYSQL_PATH_CHANGED')
    require(all(options[key] == value for key, value in values.items()), 'MYSQL_OPTIONS_CHANGED')
    if p.port == 5174:
        pin = read_json(p.ini.parent/'instance-owner.json')
        require(Path(pin['datadir']).resolve() == p.datadir.resolve() and
                Path(pin['executable']).resolve() == MYSQL.resolve() and pin['port'] == p.db_port,
                'TRIAL_INSTANCE_PIN_CHANGED')
        require(hashlib.sha256(MYSQL.read_bytes()).hexdigest() == pin['executable_sha256'],
                'MYSQL_BINARY_CHANGED')


class Launcher:
    def __init__(self, p: Profile):
        self.p = p
        self.folder = CONTROL/str(p.port)
        self.state_file = self.folder/'state.json'
        self.state = read_json(self.state_file) if self.state_file.exists() else {'services': {}}

    def save(self) -> None:
        physical(self.folder).mkdir(parents=True, exist_ok=True)
        temporary = self.state_file.with_suffix('.tmp')
        temporary.write_text(json.dumps(self.state, indent=2), encoding='utf-8')
        temporary.replace(self.state_file)

    def environment(self) -> dict:
        # The API reads its own .env for JWT; never inherit a different demo's overrides.
        env = {k: v for k, v in os.environ.items() if not k.startswith(('HELPDESK_', 'VITE_'))}
        env.update(PYTHONPATH=str(self.p.app/'backend'), PYTHONDONTWRITEBYTECODE='1',
                   PYTHONIOENCODING='utf-8', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                   HF_DATASETS_OFFLINE='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1',
                   HELPDESK_DB_CONFIG_FILE=str(self.p.db_file),
                   HELPDESK_CORS_ORIGINS=json.dumps([self.p.ui_url]), VITE_API_BASE_URL=self.p.api_url)
        if self.p.auth:
            env['HELPDESK_JWT_SECRET'] = read_json(self.p.auth)['jwt_secret']
        return env

    def launch(self, name: str, args: list, env: dict) -> None:
        stamp = str(time.time_ns())
        with (self.folder/f'{name}-{stamp}.out.log').open('xb') as out, \
                (self.folder/f'{name}-{stamp}.err.log').open('xb') as err:
            process = subprocess.Popen([str(a) for a in args], cwd=self.p.app, env=env,
                                       stdout=out, stderr=err, creationflags=subprocess.CREATE_NO_WINDOW)
        snapshot = processes()
        identity = next((x for x in snapshot if x['ProcessId'] == process.pid), None)
        require(identity is not None and identity.get('ExecutablePath'), f'{name.upper()}_START_FAILED')
        self.state['services'][name] = {'identity': identity, 'members': tree(identity, snapshot)}
        self.save()

    def refresh_members(self) -> None:
        snapshot = processes()
        for entry in self.state['services'].values():
            members = {x['ProcessId']: x for x in entry['members']}
            for member in tree(entry['identity'], snapshot):
                members[member['ProcessId']] = member
            entry['members'] = list(members.values())
        self.save()

    def verify_listeners(self) -> None:
        self.refresh_members()
        snapshot = processes()
        for name, port in (('api', self.p.api_port), ('frontend', self.p.port)):
            command = (f'@(Get-NetTCPConnection -State Listen -LocalPort {port} '
                       '-ErrorAction SilentlyContinue | Select-Object -ExpandProperty OwningProcess) '
                       '| ConvertTo-Json -Compress')
            result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command],
                                    capture_output=True, text=True, check=True, timeout=45,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            ids = json.loads(result.stdout) if result.stdout.strip() else []
            ids = ids if isinstance(ids, list) else [ids]
            members = self.state['services'].get(name, {}).get('members', [])
            require(bool(ids) and all(any(x['ProcessId'] == pid and alive(x, snapshot)
                                         for x in members) for pid in ids), 'FOREIGN_LISTENER_PRESERVED')

    def db_connect(self):
        import pymysql
        cfg = read_json(self.p.admin)
        cfg.update(host='127.0.0.1', port=self.p.db_port, database=self.p.schema,
                   connect_timeout=3, read_timeout=5, write_timeout=5)
        return pymysql.connect(**cfg)

    def verify_db(self, connection) -> None:
        with connection.cursor() as query:
            query.execute('SELECT @@port,@@datadir,@@basedir,@@version')
            port, data, base, version = query.fetchone()
        require(port == self.p.db_port and Path(data).resolve() == self.p.datadir.resolve() and
                (Path(base)/'bin/mysqld.exe').resolve() == MYSQL.resolve() and version == '8.4.13',
                'DATABASE_IDENTITY_MISMATCH')

    def wait_http(self, url: str, ready: bool = False, timeout: int = 90) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                request = urllib.request.Request(url, headers={'Origin': self.p.ui_url})
                with urllib.request.urlopen(request, timeout=2) as response:
                    if ready:
                        require(response.headers.get('Access-Control-Allow-Origin') == self.p.ui_url,
                                'API_CORS_MISMATCH')
                        require(json.loads(response.read())['status'] == 'ok', 'API_NOT_READY')
                    return
            except (OSError, ValueError, KeyError):
                time.sleep(.5)
        raise RuntimeError('HTTP_READY_TIMEOUT')

    def worker_ready(self, timeout: int = 300) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                report = read_json(self.p.worker_dir/'status.json')
                if report.get('ready') and (self.p.worker_dir/'worker.pid').exists():
                    self.refresh_members()
                    worker_pid = int((self.p.worker_dir/'worker.pid').read_text())
                    entry = self.state['services']['worker']
                    require(any(x['ProcessId'] == worker_pid and alive(x, processes())
                                for x in entry['members']), 'WORKER_IDENTITY_MISMATCH')
                    return
            except (OSError, ValueError):
                pass
            time.sleep(1)
        raise RuntimeError('WORKER_WARMUP_TIMEOUT')

    def recover_stale_worker_pid(self) -> None:
        """Archive only a well-formed PID whose process is confirmed absent."""
        path = physical(self.p.worker_dir/'worker.pid')
        if not path.exists():
            return
        original = path.read_bytes()
        try:
            value = original.decode('ascii').strip()
            require(value.isdecimal() and 0 < int(value) <= 0xFFFFFFFF,
                    'WORKER_PID_INVALID_PRESERVED')
            pid = int(value)
        except UnicodeDecodeError:
            raise RuntimeError('WORKER_PID_INVALID_PRESERVED') from None
        # A reused or unidentified PID is preserved; never terminate it here.
        require(not any(p['ProcessId'] == pid for p in processes()),
                'WORKER_PID_STILL_PRESENT_PRESERVED')
        require(path.read_bytes() == original, 'WORKER_PID_CHANGED_RETRY')
        archived = path.with_name(f'worker.pid.stale-{time.time_ns()}')
        path.rename(archived)
        print('Archived stale worker PID; starting a fresh session.', flush=True)

    def start(self) -> None:
        validate(self.p)
        snapshot = processes()
        live = [x for entry in self.state['services'].values() for x in entry['members'] if alive(x, snapshot)]
        if live:
            require(self.state.get('ready', False), 'PARTIAL_START_USE_STOP_BUTTON_FIRST')
            self.verify_listeners()
            self.wait_http(self.p.api_url+'/health/ready', ready=True, timeout=5)
            self.wait_http(self.p.ui_url, timeout=5)
            self.worker_ready(timeout=5)
            print('Demo already running; opening browser.', flush=True)
            return
        require(not any(occupied(x) for x in (self.p.port, self.p.api_port)),
                'PORT_IN_USE_EXISTING_DEMO_PRESERVED_USE_ITS_ORIGINAL_STOP_COMMAND')
        # Also reject another worker before moving any previous runtime artifacts.
        for process in snapshot:
            command = process.get('CommandLine') or ''
            if 'app.worker.main' not in command:
                continue
            match = re.search(r'--config\s+(?:"([^"]+)"|(\S+))', command)
            require(match is not None, 'UNIDENTIFIED_WORKER_PRESERVED')
            config = Path(match.group(1) or match.group(2))
            require(config.is_absolute() and config.exists(), 'UNIDENTIFIED_WORKER_PRESERVED')
            other = read_json(config)
            require(other.get('schema_name') != self.p.schema, 'EXISTING_WORKER_PRESERVED')
        self.recover_stale_worker_pid()
        if self.state_file.exists():
            self.state_file.rename(self.folder/f'state-closed-{time.time_ns()}.json')
        self.state = {'services': {}, 'ready': False, 'port': self.p.port}
        self.save()
        env = self.environment()
        try:
            if not occupied(self.p.db_port):
                print('Starting existing MySQL database...', flush=True)
                self.launch('mysql', [MYSQL, '--defaults-file='+str(self.p.ini)], env)
            else:
                print('Using existing MySQL; the stop button will leave it running.', flush=True)
            deadline = time.monotonic() + 60
            while True:
                try:
                    with self.db_connect() as connection:
                        self.verify_db(connection)
                    break
                except Exception as error:
                    if isinstance(error, RuntimeError) or time.monotonic() >= deadline:
                        raise RuntimeError('MYSQL_NOT_READY_OR_IDENTITY_CHANGED') from None
                    time.sleep(.5)
            if self.p.worker_dir.exists():
                target = physical(self.folder/f'worker-closed-{time.time_ns()}')
                self.p.worker_dir.rename(target)
            print('Starting API and interface...', flush=True)
            if self.p.port == 5173:
                api_args = ['powershell.exe', '-NoProfile', '-File', ROOT/'scripts/start-api.ps1']
            else:
                api_args = [PYTHON, '-B', '-m', 'uvicorn', 'app.main:create_app', '--factory',
                            '--app-dir', self.p.app/'backend', '--host', '127.0.0.1',
                            '--port', str(self.p.api_port)]
            self.launch('api', api_args, env)
            self.launch('frontend', [NODE, ROOT/'scripts/demo-frontend.mjs', self.p.app,
                                     str(self.p.port), self.folder/'vite-cache'], env)
            self.wait_http(self.p.api_url+'/health/ready', ready=True)
            self.wait_http(self.p.ui_url)
            print('Loading offline NLP worker (may take 1-5 minutes)...', flush=True)
            self.launch('worker', [PYTHON, '-B', '-m', 'app.worker.main', '--config', self.p.worker_file], env)
            self.worker_ready()
            self.verify_listeners()
            self.state['ready'] = True
            self.save()
            print(f'DEMO READY: {self.p.ui_url}', flush=True)
        except BaseException:
            self.refresh_members()
            try:
                self.stop()
            except Exception:
                print('Cleanup incomplete. Use the stop button again; do not kill unknown processes.', flush=True)
            raise

    def stop_service(self, name: str) -> None:
        entry = self.state['services'].get(name)
        if not entry:
            return
        snapshot = processes()
        members = {x['ProcessId']: x for x in entry['members']}
        for process in tree(entry['identity'], snapshot):
            members[process['ProcessId']] = process
        for record in reversed(list(members.values())):
            if alive(record, processes()):
                # Compare again inside PowerShell immediately before Stop-Process.
                encoded = json.dumps(record).replace("'", "''")
                code = (f"$r = '{encoded}' | ConvertFrom-Json; "
                        "$p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $r.ProcessId); "
                        "$p = $p | Select-Object ProcessId,ParentProcessId,"
                        "@{N='CreationDate';E={$_.CreationDate.ToUniversalTime().Ticks.ToString()}},"
                        "ExecutablePath,CommandLine; "
                        "if ($p) { $v = $p | ConvertTo-Json -Compress | ConvertFrom-Json; "
                        "if ($v.CreationDate -ne $r.CreationDate -or $v.ExecutablePath -ne $r.ExecutablePath "
                        "-or $v.CommandLine -ne $r.CommandLine) { exit 3 }; Stop-Process -Id $r.ProcessId }")
                subprocess.run(['powershell.exe', '-NoProfile', '-Command', code], check=True,
                               timeout=45, creationflags=subprocess.CREATE_NO_WINDOW)
        deadline = time.monotonic() + 15
        while any(alive(x, processes()) for x in members.values()):
            require(time.monotonic() < deadline, 'PROCESS_STOP_TIMEOUT')
            time.sleep(.5)

    def stop(self) -> None:
        if not self.state['services']:
            print('No session owned by these buttons. Existing processes were left unchanged.', flush=True)
            return
        # Validate writable targets, but permit shutdown even if source hashes changed.
        physical(self.p.worker_dir)
        worker = self.state['services'].get('worker')
        snapshot = processes()
        if worker and any(alive(x, snapshot) for x in worker['members']):
            print('Waiting for the worker to finish its current job...', flush=True)
            (self.p.worker_dir/'stop').write_text('Demo stop requested', encoding='utf-8')
            deadline = time.monotonic() + 120
            while (self.p.worker_dir/'worker.pid').exists():
                require(time.monotonic() < deadline, 'WORKER_BUSY_RETRY_STOP_AFTER_CURRENT_JOB')
                time.sleep(.5)
        for name in ('worker', 'frontend', 'api'):
            self.stop_service(name)
        mysql = self.state['services'].get('mysql')
        if mysql and occupied(self.p.db_port):
            self.refresh_members()
            snapshot = processes()
            require(any(alive(x, snapshot) for x in mysql['members']), 'MYSQL_OWNER_CHANGED_PRESERVED')
            # Refuse shutdown while another process is visibly using this database port.
            check = (f"@(Get-NetTCPConnection -State Established -RemotePort {self.p.db_port} "
                     "-ErrorAction SilentlyContinue).Count")
            result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', check],
                                    capture_output=True, text=True, check=True, timeout=45,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            require(int(result.stdout.strip() or '0') == 0, 'MYSQL_STILL_IN_USE_LEFT_RUNNING_RETRY_LATER')
            with self.db_connect() as connection:
                self.verify_db(connection)
                with connection.cursor() as query:
                    query.execute('SHUTDOWN')
            deadline = time.monotonic() + 60
            while occupied(self.p.db_port) or any(alive(x, processes()) for x in mysql['members']):
                require(time.monotonic() < deadline, 'MYSQL_SHUTDOWN_TIMEOUT')
                time.sleep(.5)
        self.state['ready'] = False
        self.save()
        print(f'Demo {self.p.port} stopped. Data and logs retained.', flush=True)
        if not mysql and occupied(self.p.db_port):
            print('Pre-existing MySQL was left running.', flush=True)


@contextmanager
def operation_lock():
    # One OS mutex covers both profiles: close/double-click cannot race startup.
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    kernel.CloseHandle.argtypes = (ctypes.c_void_p,)
    handle = kernel.CreateMutexW(None, False, 'Local\\HelpdeskDemoLauncher-'+hashlib.sha256(str(ROOT).encode()).hexdigest()[:16])
    require(bool(handle), 'LAUNCHER_LOCK_FAILED')
    try:
        require(ctypes.get_last_error() != 183, 'ANOTHER_DEMO_OPERATION_IS_RUNNING_WAIT_AND_RETRY')
        yield
    finally:
        kernel.CloseHandle(handle)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('start', 'stop', 'status', 'check'))
    parser.add_argument('port', type=int, choices=(5173, 5174))
    parser.add_argument('--no-browser', action='store_true')
    args = parser.parse_args()
    p = profile(args.port)
    try:
        with operation_lock():
            if args.action == 'check':
                validate(p)
                print(f'Profile {p.port}: pinned files/configuration OK. No services started.')
            elif args.action == 'status':
                print(json.dumps({str(port): occupied(port) for port in (p.port, p.api_port, p.db_port)}))
            else:
                controller = Launcher(p)
                if args.action == 'start':
                    controller.start()
                    if not args.no_browser:
                        webbrowser.open(p.ui_url)
                else:
                    controller.stop()
        return 0
    except Exception as error:
        # Exception details from dependencies may contain private config; never print them.
        code = str(error) if type(error) is RuntimeError else type(error).__name__
        print(f'ERROR: {code}\nLogs: {CONTROL / str(p.port)}', flush=True)
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
