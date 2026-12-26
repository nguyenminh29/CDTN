from datetime import datetime,timezone
from types import SimpleNamespace
import pytest
from app.modules.analysis.contracts import Snapshot
from app.modules.analysis.intake.service import assess
from app.modules.analysis.intake.contracts import IntakeAnswers,candidate
from app.schemas.configuration import Policy
from app.schemas.nlp import PolicyResult
from app.platform.config import APP_ROOT

def test_unknown_input_fields_rejected():
    with pytest.raises(ValueError):IntakeAnswers(service='Wi-Fi',symptom='Không thấy tên mạng',accepted=True)

def snapshot(symptom='Máy không tìm thấy tên Wi-Fi văn phòng.'):
    policy=Policy.model_validate_json((APP_ROOT/'configs/policy-intake-v1.json').read_text(encoding='utf-8'))
    now=datetime.now(timezone.utc)
    ticket=dict(id=1,input_revision=1,row_version=1,title='Mạng',description='Máy không bắt được mạng',
        impact='LOW',urgency='LOW',priority='P4_LOW',created_at=now,due_at=now.replace(year=now.year+1),
        intake_answers=dict(service='Wi-Fi',symptom=symptom))
    return Snapshot(ticket,2,'a'*64,'b'*64,policy)

def base():
    return SimpleNamespace(analysis=SimpleNamespace(flags=(),review_reasons=()),gate=SimpleNamespace(auto_ready=False),
        policy_result=PolicyResult(policy_version='policy-intake-v1',task_codes=(),priority='P4_LOW',
            estimated_minutes=None,due_at=None,effective_data=None))

def test_structured_effective_hash_uses_canonical_utc():
    out=assess(snapshot(),base())
    assert out.intake['accepted']
    assert out.policy_result.effective_data.information_source=='STRUCTURED_INTAKE'

def test_question_not_accepted():
    out=assess(snapshot('Nếu Wi-Fi không nhận thì báo ai?'),base())
    assert not out.intake['accepted'] and out.intake['reason']=='INQUIRY_OR_HYPOTHETICAL'

def proof_fixture():
    import json
    from app.modules.analysis.configuration import analysis_hash
    from app.schemas.contracts import AnalysisResult
    from app.shared.hashing import canonical_hash
    snap=snapshot()
    snap=Snapshot(snap.ticket,snap.policy_id,snap.policy_hash,analysis_hash(snap.policy_hash),snap.policy)
    raw=AnalysisResult(ticket_id=1,input_revision=1,category='OTHER',
        category_ranking=({'code':'NETWORK','score':.4,'supporting_reference_ids':['unit-net']},
                          {'code':'HARDWARE','score':.3,'supporting_reference_ids':['unit-hw']}),
        classification_score=.4,margin=.1,required_skills=(),flags=('LOW_SCORE','LOW_MARGIN','OTHER'),
        review_required=True,review_reasons=('LOW_SCORE','LOW_MARGIN','OTHER'),
        versions=json.loads((APP_ROOT/'configs/nlp-candidate-v1.json').read_text())['versions'],
        analyzed_at=datetime.now(timezone.utc))
    original=base();original.analysis=raw
    out=assess(snap,original);proof=out.intake
    record=dict(analysis_id=9,ticket_id=1,input_revision=1,intake_input_id=1,
        config_hash=snap.config_hash,proof_json=proof,proof_hash=canonical_hash(proof),
        input=dict(id=1,answers_json=snap.ticket['intake_answers'],input_hash=proof['input_hash']))
    analysis=dict(id=9,ticket_id=1,input_revision=1,config_hash=snap.config_hash,
        raw_result_json={'analysis':raw.model_dump(mode='json'),'intake':proof})
    return snap,out,record,analysis

def test_proof_does_not_need_fake_cosine_or_manual_marker():
    from app.modules.analysis.intake.gate import persisted_passes
    snap,out,record,analysis=proof_fixture()
    assert persisted_passes(snap.ticket,out.policy_result.effective_data,analysis,snap.policy,snap.policy_hash,record)
    assert analysis['raw_result_json']['analysis']['classification_score']==.4
    assert out.policy_result.effective_data.validation is None


def test_queue_row_version_can_advance_without_invalidating_revision_proof():
    from app.modules.analysis.intake.gate import persisted_passes
    snap,out,record,analysis=proof_fixture()
    effective=out.policy_result.effective_data.model_copy(update={'row_version':8})
    current={**snap.ticket,'row_version':8}
    assert persisted_passes(current,effective,analysis,snap.policy,snap.policy_hash,record)
    assert not persisted_passes({**current,'input_revision':2},effective,analysis,snap.policy,snap.policy_hash,record)

@pytest.mark.parametrize('mutation',['revision','input','proof_hash','policy','analysis_revision','task'])
def test_forged_or_stale_proof_rejected(mutation):
    import copy
    from app.modules.analysis.intake.gate import persisted_passes
    snap,out,record,analysis=proof_fixture()
    ticket=dict(snap.ticket);record=copy.deepcopy(record);analysis=copy.deepcopy(analysis)
    policy_hash=snap.policy_hash
    if mutation=='revision':ticket['input_revision']=2
    if mutation=='input':ticket['description']='Tài khoản bị khóa'
    if mutation=='proof_hash':record['proof_hash']='0'*64
    if mutation=='policy':policy_hash='c'*64
    if mutation=='analysis_revision':analysis['input_revision']=2
    if mutation=='task':record['proof_json']['task']='VPN_ACCESS'
    assert not persisted_passes(ticket,out.policy_result.effective_data,analysis,snap.policy,policy_hash,record)

def test_disabled_feature_cannot_accept_structured_source(monkeypatch):
    import app.modules.analysis.intake.gate as gate
    snap,out,record,analysis=proof_fixture()
    monkeypatch.setattr(gate,'enabled',lambda policy:False)
    assert not gate.persisted_passes(snap.ticket,out.policy_result.effective_data,analysis,snap.policy,snap.policy_hash,record)


@pytest.mark.parametrize('service,symptom',[
    ('VPN công ty','Lỗi VPN đã được sửa thành công, tôi chỉ ghi nhận kết quả.'),
    ('VPN công ty','Lỗi VPN đã được khắc phục thành công từ hôm qua.'),
    ('Email / Outlook','Outlook từng bị lỗi gửi thư nhưng đã xử lý hoàn tất.'),
    ('Ứng dụng / phần mềm','Ứng dụng đã được sửa triệt để lỗi lưu phiếu.'),
])
def test_wifi_constants_do_not_change_nonwifi_resolved_screen(service,symptom):
    from app.modules.analysis.intake import rules
    result=rules.decide('Nhờ IT xem giúp, tôi chưa mô tả cụ thể.',service,symptom)
    assert result['task'] is None


def test_legacy_fingerprint_is_byte_compatible_and_ignores_new_identity(monkeypatch):
    import hashlib,json
    from app.modules.analysis.configuration import analysis_hash
    from app.modules.analysis.intake import contracts
    from app.shared.hashing import canonical_hash
    files=['configs/nlp-candidate-v1.json','configs/nlp-rules-v1.json','configs/references-v1.json','configs/taxonomy-v1.json','backend/app/nlp/model-lock.json']
    policy_hash=canonical_hash(json.loads((APP_ROOT/'configs/policy-v1.json').read_text()))
    expected=canonical_hash({'files':{p:hashlib.sha256((APP_ROOT/p).read_bytes()).hexdigest() for p in files},'policy':policy_hash})
    def forbidden():
        raise AssertionError('Legacy fingerprint must not depend on intake identity')
    monkeypatch.setattr(contracts,'identity',forbidden)
    assert analysis_hash(policy_hash)==expected


def test_intake_fingerprint_changes_with_candidate_identity(monkeypatch):
    from app.modules.analysis.configuration import analysis_hash
    from app.modules.analysis.intake import contracts
    policy_hash=contracts.intake_policy_hash()
    monkeypatch.setattr(contracts,'identity',lambda:'candidate-a')
    first=analysis_hash(policy_hash)
    monkeypatch.setattr(contracts,'identity',lambda:'candidate-b')
    assert analysis_hash(policy_hash)!=first


def test_legacy_pending_job_still_binds_after_intake_release(monkeypatch):
    import json
    from app.modules.analysis.service import bound_snapshot
    from app.modules.analysis.contracts import AnalysisJob
    from app.modules.analysis import service
    from app.modules.analysis.intake import repository
    from app.modules.analysis.configuration import analysis_hash
    from app.shared.hashing import canonical_hash
    policy=json.loads((APP_ROOT/'configs/policy-v1.json').read_text())
    policy_hash=canonical_hash(policy)
    monkeypatch.setattr(service.tickets,'snapshot',lambda c,tid:dict(id=tid,input_revision=1))
    monkeypatch.setattr(service.tickets,'policy',lambda c,pid:dict(id=1,config_json=policy,config_hash=policy_hash))
    monkeypatch.setattr(repository,'get_input',lambda *args:None)
    monkeypatch.setattr(service.tickets,'snapshot',lambda c,tid:dict(id=tid,input_revision=1,policy_version_id=1))
    key=f'nlp:9:1:{analysis_hash(policy_hash)}'
    assert bound_snapshot(None,AnalysisJob(1,9,1,key)) is not None
    assert bound_snapshot(None,AnalysisJob(1,9,1,'nlp:9:1:wrong-config')) is None


@pytest.mark.parametrize('host,port,schema',[
    ('localhost',50317,'helpdesk_p5_test_fa56dd5b850c'),
    ('127.0.0.1',50273,'helpdesk_p5_test_fa56dd5b850c'),
    ('127.0.0.1',50317,'helpdesk_p5_test_000000000000'),
])
def test_foreign_instance_or_schema_is_rejected(host,port,schema):
    from app.modules.analysis.intake.contracts import allowed_database
    assert not allowed_database(host,port,schema)


@pytest.mark.parametrize('mutation',['datadir','migration','binary'])
def test_worker_rejects_wrong_sql_instance_identity(mutation):
    from pathlib import Path
    from types import SimpleNamespace
    from app.worker.config import WorkerConfig,verify_database,WorkerConfigurationError
    config=WorkerConfig(db_config_file=APP_ROOT/'.local/db.json',
        schema_name='helpdesk_p5_test_fa56dd5b850c',runtime_dir=APP_ROOT/'.local/unit-worker')
    class Result:
        def __init__(self,value):self.value=value
        def one(self):return self.value
        def scalar_one(self):return self.value
    class Connection:
        def __enter__(self):return self
        def __exit__(self,*args):pass
        def exec_driver_sql(self,sql):
            if sql.startswith('SELECT @@version'):
                from app.modules.analysis.intake.contracts import integration_pin
                data=Path(integration_pin()['datadir']) if mutation!='datadir' else APP_ROOT/'.local/foreign-data'
                return Result(('8.4.13',3307,str(data),config.schema_name))
            if sql=='SELECT @@basedir':
                from app.modules.analysis.intake.contracts import integration_pin
                base=Path(integration_pin()['executable']).parents[1]
                return Result(str(base if mutation!='binary' else APP_ROOT/'foreign-mysql'))
            return Result('p4_002' if mutation=='migration' else 'p4_003_intake')
    engine=SimpleNamespace(url=SimpleNamespace(host='127.0.0.1',port=3307,database=config.schema_name),connect=lambda:Connection())
    with pytest.raises(WorkerConfigurationError):verify_database(engine,config)
