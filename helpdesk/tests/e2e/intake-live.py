"""Actual local API/worker/solver smoke for this isolated candidate only."""
from pathlib import Path
import argparse,json,time,urllib.request,urllib.error,uuid
import pymysql

APP=Path(__file__).resolve().parents[2];RT=APP.parent
parser=argparse.ArgumentParser()
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--leave-assigned',action='store_true')
parser.add_argument('--finish-ticket',type=int)
args=parser.parse_args()
assert RT.name=='intake-promotion-rehearsal-20261202-01'
cfg=json.loads((APP/'.local/db.json').read_text(encoding='utf-8'))
assert cfg['port']==50317 and cfg['database']=='helpdesk_p5_test_fa56dd5b850c'
URL=json.loads((RT/'processes.json').read_text(encoding='utf-8'))['api_url']
secret=json.loads((RT/'private/auth.json').read_text(encoding='utf-8'))['demo_password']
passwords=json.loads((RT/'private/account-passwords.json').read_text(encoding='utf-8'))
assert URL=='http://127.0.0.1:53901'
class Client:
    def __init__(self,email):
        self.token=None
        self.token=self.call('/api/v1/auth/token',dict(email=email,password=passwords[email]))['access_token']
    def request(self,path,payload=None):
        headers={'Content-Type':'application/json'}
        if self.token:headers['Authorization']='Bearer '+self.token
        if payload is not None:headers['Idempotency-Key']=uuid.uuid4().hex
        req=urllib.request.Request(URL+path,data=json.dumps(payload).encode() if payload is not None else None,headers=headers)
        try:
            with urllib.request.urlopen(req,timeout=15) as response:return response.status,json.loads(response.read())
        except urllib.error.HTTPError as error:return error.code,json.loads(error.read())
    def call(self,path,payload=None,status=200):
        actual,body=self.request(path,payload)
        assert actual==status,(path,actual)
        return body
requester=Client('requester@helpdesk.demo');supervisor=Client('supervisor@helpdesk.demo')
def get(tid,client=requester):return client.call(f'/api/v1/tickets/{tid}')
def wait(tid,predicate):
    deadline=time.monotonic()+150
    while time.monotonic()<deadline:
        ticket=get(tid)
        if predicate(ticket):return ticket
        time.sleep(.25)
    raise RuntimeError('RESTORE_WORKER_TIMEOUT')
if args.finish_ticket:
    tid=args.finish_ticket
else:
    created=requester.call('/api/v1/tickets',dict(title='Smoke bản khôi phục: Wi-Fi',description='Máy tính không bắt được mạng, lỗi đang xảy ra.',impact='LOW',urgency='LOW',intake_answers=dict(service='Wi-Fi',symptom='Máy không tìm thấy tên Wi-Fi văn phòng.')),status=201)
    tid=created['id']
current=wait(tid,lambda t:t['ticket_status'] in ('ASSIGNED','IN_PROGRESS','RESOLVED','CLOSED'))
staff=get(tid,supervisor)
assert staff['information_source']=='STRUCTURED_INTAKE'
with pymysql.connect(**cfg) as connection:
    with connection.cursor() as q:
        q.execute('SELECT u.email,a.source FROM ticket_assignments a JOIN technicians t ON t.id=a.technician_id JOIN users u ON u.id=t.user_id WHERE a.ticket_id=%s ORDER BY a.id DESC LIMIT 1',(tid,))
        email,source=q.fetchone()
assert source=='AUTO'
if not args.leave_assigned:
    technician=Client(email)
    for action in ('accept','start','resolve','confirm-close'):
        current=get(tid)
        if action=='accept' and current['ticket_status']!='ASSIGNED':continue
        if action=='accept' and get(tid,supervisor)['assignment']['accepted_at'] is not None:continue
        if action=='start' and current['ticket_status']!='ASSIGNED':continue
        if action=='resolve' and current['ticket_status']!='IN_PROGRESS':continue
        if action=='confirm-close' and current['ticket_status']!='RESOLVED':continue
        payload=dict(expected_version=current['row_version'])
        if action=='resolve':payload['solution']='Đã kiểm tra và xử lý trong bản khôi phục.'
        client=requester if action=='confirm-close' else technician
        client.call(f'/api/v1/tickets/{tid}/{action}',payload)
    assert get(tid)['ticket_status']=='CLOSED'
results=dict(status='PASS',schema=cfg['database'],ticket_id=tid,code=current['code'],technician_email=email,
    information_source='STRUCTURED_INTAKE',assignment_source='AUTO',final=get(tid)['ticket_status'])
if not args.finish_ticket:
    inquiry=requester.call('/api/v1/tickets',dict(title='Hỏi cách xử lý',description='Nếu VPN lỗi thì phải báo ai? Hiện tôi chưa gặp lỗi.',impact='LOW',urgency='LOW'),status=201)['id']
    wait(inquiry,lambda t:t.get('intake_status',{}).get('status')=='REVIEW')
    assert get(inquiry)['dispatch_status']=='REVIEW_REQUIRED' and get(inquiry,supervisor)['assignment'] is None
    assert Client('requester2@helpdesk.demo').request(f'/api/v1/tickets/{tid}')[0]==404
    results.update(inquiry_id=inquiry,inquiry_review=True,other_requester_denied=True)
assert not args.output.exists(),'DO_NOT_OVERWRITE_EVIDENCE'
args.output.write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print('Actual API/worker/solver smoke PASS:',results['schema'],results['final'])
