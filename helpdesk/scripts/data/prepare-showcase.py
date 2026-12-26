"""Create a persistent ten-ticket showcase in a newly owned MySQL schema."""
from pathlib import Path
import hashlib
import json
import os
import secrets
import subprocess
import sys
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT / '.local/showcase'
sys.path.insert(0, str(ROOT / 'backend'))
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import event, inspect, select
from app.main import create_app
from app.models import tickets, assignments
from app.platform.config import Settings
from app.platform.database import Database
from app.services.seed import seed


def save(name, value):
    (LOCAL / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str), encoding='utf-8')


def fingerprint_main():
    db = Database(ROOT / '.local/db.json')
    try:
        with db.engine.connect() as conn:
            conn.exec_driver_sql('START TRANSACTION WITH CONSISTENT SNAPSHOT, READ ONLY')
            assert conn.exec_driver_sql('SELECT DATABASE()').scalar_one() == 'helpdesk_dev'
            result = {}
            for name in sorted(inspect(conn).get_table_names()):
                assert name.replace('_', '').isalnum()
                rows = sorted(json.dumps(list(row), default=str, ensure_ascii=False) for row in conn.exec_driver_sql(f'SELECT * FROM `{name}`'))
                ddl = conn.exec_driver_sql(f'SHOW CREATE TABLE `{name}`').one()[1]
                result[name] = dict(count=len(rows), rows=hashlib.sha256('\n'.join(rows).encode()).hexdigest(), ddl=hashlib.sha256(ddl.encode()).hexdigest())
            conn.rollback()
            return result
    finally:
        db.close()


def protected_files():
    paths = []
    for folder in ('backend/app', 'backend/migrations', 'frontend/src', 'configs', 'docs'):
        paths.extend(p for p in (ROOT / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    paths.extend(p for p in (ROOT.parent / 'research').glob('*.md'))
    paths.extend(ROOT / name for name in ('.env.example', 'frontend/package.json', 'frontend/package-lock.json'))
    return {str(p.relative_to(ROOT.parent)): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}


class DemoApi:
    def __init__(self, client, password):
        self.client = client
        self.tokens = {}
        for name in ('requester', 'requester2', 'tech2', 'tech3', 'tech4', 'tech5', 'supervisor', 'manager', 'admin'):
            response = client.post('/api/v1/auth/token', json=dict(email=name+'@helpdesk.demo', password=password))
            assert response.status_code == 200, 'Demo login failed'
            self.tokens[name] = response.json()['access_token']

    def call(self, method, path, user='supervisor', data=None, key=None):
        headers = {'Authorization': 'Bearer '+self.tokens[user]}
        if method != 'GET':
            headers['Idempotency-Key'] = key or uuid.uuid4().hex
        response = self.client.request(method, '/api/v1'+path, json=data, headers=headers)
        if response.status_code >= 400:
            raise RuntimeError(f'{method} {path}: {response.status_code} {response.text}')
        return response.json()

    def detail(self, tid):
        return self.call('GET', f'/tickets/{tid}')

    def action(self, tid, endpoint, user='supervisor', **fields):
        return self.call('POST', f'/tickets/{tid}/{endpoint}', user, dict(expected_version=self.detail(tid)['row_version'], **fields))


SAMPLES = [
    ('Máy kế toán mất kết nối mạng LAN', 'Máy tính kế toán không truy cập được mạng nội bộ qua cáp LAN. Đã kiểm tra dây mạng, lỗi chỉ xảy ra trên một máy.', 'NETWORK', 'NET_BASIC'),
    ('Mạng chập chờn tại bàn nhân sự', 'Máy tính nhân sự thường xuyên mất kết nối mạng LAN, các máy bên cạnh vẫn truy cập được. Cần kiểm tra cổng mạng và địa chỉ IP.', 'NETWORK', 'NET_BASIC'),
    ('Máy in phòng hành chính bị kẹt giấy', 'Máy in phòng hành chính báo kẹt giấy sau khi in vài trang. Đã tháo giấy bị kẹt nhưng lỗi xuất hiện lại.', 'HARDWARE', 'PRINTER_SUPPORT'),
    ('Không đăng nhập được tài khoản nội bộ', 'Tài khoản nhân viên báo bị khóa sau nhiều lần nhập sai mật khẩu. Cần xác minh danh tính và mở khóa tài khoản.', 'ACCOUNT_ACCESS', 'IDENTITY_ACCESS'),
    ('Outlook không gửi được thư có tệp đính kèm', 'Outlook trên máy nhân viên giữ thư có tệp PDF trong Outbox. Kết nối mạng bình thường, cần kiểm tra cấu hình email.', 'EMAIL_COLLAB', 'EMAIL_SUPPORT'),
    ('Excel bị lỗi khi mở bảng chấm công', 'Ứng dụng Excel đóng đột ngột khi mở bảng chấm công trên một máy. Tệp vẫn mở bình thường trên máy khác.', 'SOFTWARE', 'APP_SUPPORT'),
    ('Máy in in mờ sau khi thay hộp mực', 'Máy in phòng họp in văn bản rất mờ sau khi thay hộp mực. Cần kiểm tra hộp mực và thiết lập chất lượng in.', 'HARDWARE', 'PRINTER_SUPPORT'),
    ('Cần IT kiểm tra giúp thiết bị', 'Thiết bị ở phòng làm việc có biểu hiện bất thường. Tôi chưa xác định được lỗi và sẽ bổ sung ảnh, mã thiết bị.', None, None),
    ('Sự cố nghiêm trọng hệ thống mạng toàn văn phòng', 'Toàn bộ nhân viên không truy cập được hệ thống mạng nội bộ. Công việc của cả văn phòng đang bị gián đoạn.', None, None),
    ('Ứng dụng họp trực tuyến không nhận micro', 'Ứng dụng họp trực tuyến không nhận micro của tai nghe USB trên máy nhân viên. Micro vẫn hoạt động trong phần cài đặt âm thanh.', None, None),
]


def prepare():
    LOCAL.mkdir(parents=True, exist_ok=True)
    if (LOCAL / 'manifest.json').exists():
        print('Showcase already prepared. Use scripts/start-demo.ps1.')
        return
    if (LOCAL / 'ownership.json').exists():
        raise RuntimeError('An incomplete demo exists. Inspect its ownership and preparation log before retrying.')
    before = fingerprint_main()
    protected = protected_files()
    save('main-before.json', before)
    schema = 'helpdesk_p5_test_'+uuid.uuid4().hex[:12]
    username = 'demo_'+uuid.uuid4().hex[:12]
    db_password = secrets.token_urlsafe(32)
    auth = json.loads((ROOT / '.local/demo-auth.json').read_text(encoding='utf-8'))
    admin = Database(ROOT / '.local/db-admin.json')
    engine = None
    worker = None
    try:
        with admin.engine.connect() as conn:
            version, port, datadir = conn.exec_driver_sql('SELECT @@version, @@port, @@datadir').one()
            assert version == '8.4.13' and port == 3307 and Path(datadir).resolve() == ROOT / '.local/mysql-data'
            assert schema not in conn.exec_driver_sql('SHOW DATABASES').scalars()
            save('ownership.json', dict(schema=schema, user=username, created_for='ten-ticket-demo', database_retained=True))
            conn.exec_driver_sql(f'CREATE DATABASE `{schema}` CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci')
            conn.exec_driver_sql("CREATE USER %s@'127.0.0.1' IDENTIFIED BY %s", (username, db_password))
            grant_schema = schema.replace('_', '\\_')
            conn.exec_driver_sql(f"GRANT ALL PRIVILEGES ON `{grant_schema}`.* TO %s@'127.0.0.1'", (username,))
        cfg = dict(host='127.0.0.1', port=3307, user=username, password=db_password, database=schema)
        save('db.json', cfg)
        demo = Database(LOCAL / 'db.json')
        engine = demo.engine
        @event.listens_for(engine, 'before_cursor_execute')
        def exact_schema(conn, cursor, statement, parameters, context, executemany):
            assert conn.engine.url.database == schema
        with engine.connect() as conn:
            alembic = Config(str(ROOT / 'alembic.ini'))
            alembic.attributes['connection'] = conn
            command.upgrade(alembic, 'head')
            conn.commit()
        with engine.begin() as conn:
            seed(conn, auth['password'])
        settings = Settings(_env_file=None, db_config_file=LOCAL / 'db.json', cors_origins=['http://127.0.0.1:5174'])
        save('worker.json', dict(db_config_file=str(LOCAL / 'db.json'), schema_name=schema,
            runtime_dir=str(LOCAL / 'worker'), poll_seconds=.5, analysis_enabled=True,
            dispatch_enabled=False, sla_enabled=False))
        with TestClient(create_app(settings)) as client:
            api = DemoApi(client, auth['password'])
            resources = api.call('GET', '/technicians/workload', 'manager')['items']
            for resource in resources:
                tid = resource['technician_id']
                api.call('PUT', f'/technicians/{tid}/availability', 'manager', dict(expected_version=resource['resource_version'],
                    available=True, timezone='Asia/Barnaul', weekdays=list(range(7)), start='00:00', end='23:59',
                    reason='Lịch trực giả lập để xem sản phẩm trong database demo.'))
                current = next(r for r in api.call('GET', '/technicians/workload', 'manager')['items'] if r['technician_id'] == tid)
                api.call('PUT', f'/technicians/{tid}/capacity', 'manager', dict(expected_version=current['resource_version'],
                    capacity_minutes=240, max_active=5, reason='Nguồn lực giả lập cho 10 ticket demo.'))
            ids = []
            for index, (title, description, _, _) in enumerate(SAMPLES[:9], 1):
                result = api.call('POST', '/tickets', 'requester', dict(title=f'[DEMO {index:02}] {title}', description=description,
                    impact='HIGH' if index == 9 else 'LOW', urgency='HIGH' if index == 9 else 'LOW'))
                ids.append(result['ticket_id'] if 'ticket_id' in result else result['id'])
            env = os.environ.copy()
            env.update(PYTHONPATH=str(ROOT / 'backend'), HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_DATASETS_OFFLINE='1')
            with (LOCAL / 'analysis.log').open('a', encoding='utf-8') as stream:
                worker = subprocess.Popen([str(ROOT / '.venv/Scripts/python.exe'), '-B', '-m', 'app.worker.main', '--config', str(LOCAL / 'worker.json')],
                    cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW)
                deadline = time.monotonic()+180
                while time.monotonic() < deadline:
                    with engine.connect() as conn:
                        complete = conn.execute(select(tickets.c.current_analysis_id).where(tickets.c.id.in_(ids))).scalars().all()
                    if len(complete) == 9 and all(complete):
                        break
                    if worker.poll() is not None:
                        raise RuntimeError('Demo analysis worker stopped early. See analysis.log.')
                    time.sleep(1)
                else:
                    raise TimeoutError('Demo analysis exceeded 180 seconds')
                (LOCAL / 'worker/stop').write_text('stop', encoding='utf-8')
                assert worker.wait(timeout=30) == 0
            taxonomy = json.loads((ROOT / 'configs/taxonomy-v1.json').read_text(encoding='utf-8'))
            skills = {s['code']: s['id'] for s in taxonomy['skills']}
            info_reasons = {'INCOMPLETE_INFO','AMBIGUOUS','OTHER','UNKNOWN_SKILL','TEXT_TOO_LONG','POSSIBLE_MULTI_ISSUE','URGENCY_CONFLICT','LOW_SCORE','LOW_MARGIN','NLP_ERROR'}
            for index in range(7):
                tid = ids[index]
                if api.detail(tid)['assignment'] is not None:
                    if index == 1 and api.detail(tid)['assignment']['technician_id'] != 2:
                        api.action(tid, 'reassign', technician_id=2, remaining_minutes=30,
                            reason='Supervisor điều phối ca demo cho tài khoản tech2.', risk_acknowledged=True)
                    continue
                category, skill = SAMPLES[index][2:]
                cases = api.call('GET', f'/supervisor/review-cases?ticket_id={tid}')['items']
                reasons = [c['reason_code'] for c in cases if c['reason_code'] in info_reasons]
                api.action(tid, 'review-decision', action='CORRECT_AND_VALIDATE', reason='Supervisor xác minh tình huống giả lập để trình diễn sản phẩm.',
                    resolved_reasons=reasons, changes=dict(category=category, estimated_minutes=30,
                        required_skills=[dict(skill_id=skills[skill], code=skill, min_level=1, mandatory=True,
                            importance=1.0, source='MANUAL', evidence='Yêu cầu kỹ năng được xác minh cho ticket demo.')]))
                if index == 0:
                    from app.modules.dispatch.service import DispatchService
                    DispatchService(engine, queue_enabled=True).dispatch(key='showcase-first-auto')
                    if api.detail(tid)['assignment'] is not None:
                        continue
                candidates = api.call('GET', f'/tickets/{tid}/candidates')['items']
                eligible = [c for c in candidates if c['resource_eligible']]
                preferred = {1:2, 2:3, 3:1, 4:5, 5:4, 6:3}.get(index)
                chosen = next((c for c in eligible if c['technician_id'] == preferred), eligible[0] if eligible else None)
                assert chosen is not None, f'No demo resource for ticket {tid}'
                api.action(tid, 'manual-assign', technician_id=chosen['technician_id'], reason='Giao việc theo kịch bản demo đã xác minh.', risk_acknowledged=True)
            for index in (2, 3, 4, 5, 6):
                tid = ids[index]
                tech = api.detail(tid)['assignment']['technician_id']
                user = 'requester2' if tech == 1 else f'tech{tech}'
                api.action(tid, 'accept', user)
                api.action(tid, 'start', user)
                api.call('POST', f'/tickets/{tid}/comments', user, dict(body='IT đã tiếp nhận và đang kiểm tra theo thông tin bạn cung cấp.', visibility='PUBLIC_TO_REQUESTER'))
                if index == 3:
                    api.action(tid, 'request-info', user, question='Bạn vui lòng xác nhận mã nhân viên và thời điểm đăng nhập gần nhất.', reason='Cần xác minh danh tính trước khi mở khóa tài khoản.')
                elif index in (4, 5, 6):
                    api.action(tid, 'resolve', user, solution={4:'Đã cấu hình lại tài khoản Outlook và gửi thử tệp PDF thành công.',
                        5:'Đã sửa bộ cài Office, kiểm tra bảng chấm công mở và lưu bình thường.',
                        6:'Đã vệ sinh cụm mực và hiệu chỉnh chất lượng bản in.'}[index])
                    if index == 5:
                        api.action(tid, 'confirm-close', 'requester')
                    if index == 6:
                        api.action(tid, 'reopen', 'requester', reason='Bản in đầu rõ, từ trang thứ ba chữ lại bị mờ. Nhờ IT kiểm tra tiếp.')
                else:
                    api.action(tid, 'progress', user, remaining_minutes=20, note='Đã kiểm tra đường giấy, đang vệ sinh cảm biến máy in.')
            api.action(ids[7], 'request-info', question='Bạn gửi giúp IT tên thiết bị, vị trí và ảnh thông báo lỗi.', reason='Mô tả chưa đủ để xác định thiết bị và phạm vi xử lý.')
            title, description, _, _ = SAMPLES[9]
            created = api.call('POST', '/tickets', 'requester', dict(title='[DEMO 10] '+title, description=description, impact='LOW', urgency='LOW'))
            ids.append(created.get('ticket_id', created.get('id')))
            listing = api.call('GET', '/tickets?mine=true&page_size=100', 'requester')
            assert listing['total'] == 10
            assert api.call('GET', '/tickets?assigned=true', 'tech2')['total'] >= 1
            summary = [dict(id=tid, title=api.detail(tid)['title'], status=api.detail(tid)['ticket_status'], dispatch=api.detail(tid)['dispatch_status']) for tid in ids]
            with engine.connect() as conn:
                active = list(conn.execute(select(assignments.c.ticket_id).where(assignments.c.ended_at.is_(None))).scalars())
                assert len(active) == len(set(active))
            for resource in api.call('GET', '/technicians/workload', 'manager')['items']:
                assert not resource['overloaded']
            after = fingerprint_main()
            assert before == after, 'Main database changed during preparation'
            assert protected == protected_files(), 'Protected source/config changed during preparation'
            save('verification.json', dict(result='PASS', main_database_unchanged=True, protected_files=len(protected),
                ticket_count=10, real_offline_analysis=9, retained_pending_analysis=1,
                unique_active_owner=True, workload_within_capacity=True, tickets=summary))
            save('manifest.json', dict(schema=schema, prepared=True, tickets=summary,
                ui='http://127.0.0.1:5174', api='http://127.0.0.1:8002', worker_running=False))
            print('Prepared 10 demo tickets. Main database fingerprint unchanged.')
    finally:
        if worker is not None and worker.poll() is None:
            stop = LOCAL / 'worker/stop'
            stop.parent.mkdir(parents=True, exist_ok=True)
            stop.write_text('stop', encoding='utf-8')
            worker.wait(timeout=30)
        if engine is not None:
            engine.dispose()
        admin.close()


if __name__ == '__main__':
    prepare()
