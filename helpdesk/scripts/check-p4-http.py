"""Start a temporary API only; real HTTP + project MySQL smoke without ticket writes."""
import json,socket,subprocess,sys,time
from pathlib import Path
import httpx
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/2026-11-06/P4-01-05'
with socket.socket() as sock:
    sock.bind(('127.0.0.1',0)); port=sock.getsockname()[1]
with (OUT/'http-api.log').open('w',encoding='utf-8') as log:
    process=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:create_app','--factory','--app-dir',str(ROOT/'backend'),'--host','127.0.0.1','--port',str(port),'--no-access-log'],cwd=ROOT,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW)
    try:
        with httpx.Client(base_url=f'http://127.0.0.1:{port}',timeout=4,trust_env=False) as client:
            deadline=time.monotonic()+20
            while True:
                try:
                    response=client.get('/health/live')
                    if response.status_code==200: break
                except httpx.HTTPError: pass
                if time.monotonic()>deadline: raise RuntimeError('API start timeout')
                time.sleep(.2)
            ready=client.get('/health/ready'); assert ready.status_code==200 and ready.json()['components']['policy']=='up'
            password=json.loads((ROOT/'.local/demo-auth.json').read_text(encoding='utf-8'))['password']
            records=[]
            for name in ('requester','requester2','tech2','supervisor','manager','admin'):
                token=client.post('/api/v1/auth/token',json={'email':name+'@helpdesk.demo','password':password})
                assert token.status_code==200
                headers={'Authorization':'Bearer '+token.json()['access_token']}
                me=client.get('/api/v1/users/me',headers=headers); assert me.status_code==200
                record={'account':name,'roles':me.json()['roles'],'me_status':me.status_code}
                workload=client.get('/api/v1/technicians/workload',headers=headers)
                record['workload_status']=workload.status_code
                records.append(record)
            api=client.get('/openapi.json').json()
            (OUT/'openapi.json').write_text(json.dumps(api,ensure_ascii=False,indent=2),encoding='utf-8')
            result={'result':'PASS','transport':'HTTP loopback; temporary API process','ready':ready.json(),'accounts':records,
                'route_count':len(api['paths']),'ticket_writes':False,'worker_started':False,'model_loaded':False}
            (OUT/'http-smoke.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
            print(json.dumps(result,ensure_ascii=False))
    finally:
        process.terminate()
        try: process.wait(timeout=8)
        except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=5)
