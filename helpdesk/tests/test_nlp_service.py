"""P2 regressions; no validation examples or holdout content used as test fixtures."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import unicodedata

import numpy as np
import pytest

from app.nlp.encoder import LocalMiniLMEncoder
from app.nlp.policy import evaluate_gate
from app.nlp.preprocess import render
from app.nlp.ranking import rank_categories, reference_embeddings
from app.nlp.rules import RuleEngine
from app.nlp.service import NLPService
from app.schemas.contracts import AnalysisRequest, EffectiveTicketData
from app.schemas.configuration import load_configuration
from app.schemas.enums import Reason
from app.schemas.nlp import PipelineResult, Thresholds

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 11, 5, 2, tzinfo=timezone.utc)


@pytest.fixture(scope='module')
def service(tmp_path_factory):
    os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
    return NLPService(cache_dir=tmp_path_factory.mktemp('references'), clock=lambda: NOW,
                      thresholds=Thresholds(tau_score=0.45, tau_margin=0.03))


def request(service, title='Lỗi kết nối VPN', description='Máy trạm không kết nối được VPN nội bộ.', **updates):
    return AnalysisRequest(ticket_id=101, input_revision=2, title=title, description=description,
        impact=updates.pop('impact', 'LOW'), urgency_reported=updates.pop('urgency_reported', 'MEDIUM'),
        versions=service.versions, **updates)


def test_normalize_preserves_accents_negation_error_and_template():
    text = render(unicodedata.normalize('NFD', '  Không\tđăng nhập '), ' Lỗi   VPN 0x80070005\nDNS ')
    assert text == 'Tiêu đề: Không đăng nhập\nMô tả: Lỗi VPN 0x80070005 DNS'


def test_max_reference_uses_second_distinct_category_and_keeps_negative_cosine():
    refs = [dict(category='NETWORK', reference_id='N1'), dict(category='NETWORK', reference_id='N2'),
            dict(category='SOFTWARE', reference_id='S1')]
    ranked = rank_categories(np.array([1, 0]), refs, np.array([[-0.1, 0], [-0.2, 0], [-0.7, 0]]))
    assert [r.code for r in ranked] == ['NETWORK', 'SOFTWARE']
    assert ranked[0].score == -0.1 and ranked[1].score == -0.7
    assert ranked[0].supporting_reference_ids == ('N1',)


def test_real_analyze_roundtrips_contract_and_has_supporting_reference(service):
    result = service.run(request(service), created_at=NOW)
    assert PipelineResult.model_validate_json(result.model_dump_json()) == result
    assert len(result.analysis.category_ranking) == 5
    ranking = result.analysis.category_ranking
    assert result.analysis.margin == ranking[0].score - ranking[1].score
    ids = {r['reference_id'] for r in service.references['references']}
    assert all(set(r.supporting_reference_ids) <= ids for r in ranking)
    assert result.analysis.versions == service.versions
    assert 'priority' not in result.analysis.model_dump()
    assert result.token_count <= 128 and not result.truncation_applied


def test_reference_cache_reused_and_content_change_invalidates_key(service, tmp_path):
    source = ROOT / 'configs/references-v1.json'
    data, first, meta1 = reference_embeddings(service.encoder, source, tmp_path)
    _, second, meta2 = reference_embeddings(service.encoder, source, tmp_path)
    assert not meta1['cache_hit'] and meta2['cache_hit']
    assert np.array_equal(first, second)
    data['references'][0]['description'] += ' Cổng Ethernet.'
    changed = tmp_path / 'references.json'
    changed.write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
    _, _, meta3 = reference_embeddings(service.encoder, changed, tmp_path)
    assert meta1['key'] != meta3['key']


def test_corrupt_cache_and_one_category_are_rejected(service, tmp_path):
    source = ROOT / 'configs/references-v1.json'
    data, _, meta = reference_embeddings(service.encoder, source, tmp_path)
    Path(meta['path']).write_bytes(b'broken archive')
    with pytest.raises((ValueError, OSError)):
        reference_embeddings(service.encoder, source, tmp_path)
    data['references'] = [r for r in data['references'] if r['category'] == 'NETWORK']
    single = tmp_path / 'one-category.json'
    single.write_text(json.dumps(data), encoding='utf-8')
    with pytest.raises(ValueError, match='two specialist categories'):
        reference_embeddings(service.encoder, single, tmp_path)


@pytest.mark.parametrize('field', ['impact', 'urgency_reported'])
def test_missing_policy_input_blocks_high_similarity(service, field):
    result = service.run(request(service, **{field: None}), created_at=NOW)
    assert Reason.INCOMPLETE_INFO in result.gate.reasons
    assert result.policy_result.effective_data is None
    assert result.policy_result.priority is None and not result.gate.auto_ready


def test_long_text_keeps_critical_signal_and_does_not_encode(service, monkeypatch):
    def must_not_encode(*args):
        raise AssertionError('oversize text must not reach encode')
    monkeypatch.setattr(service.encoder, 'encode', must_not_encode)
    result = service.run(request(service, description='Toàn công ty không vào được VPN. ' + 'VPN ' * 200), created_at=NOW)
    assert {Reason.TEXT_TOO_LONG, Reason.CRITICAL} <= set(result.gate.reasons)
    assert result.analysis.category_ranking == () and result.analysis.margin is None
    assert not result.gate.auto_ready


@pytest.mark.parametrize('impact,urgency', [('HIGH', 'HIGH'), ('LOW', 'MEDIUM')])
def test_critical_matrix_or_text_stays_out_of_normal_auto(service, impact, urgency):
    result = service.run(request(service, description='Toàn công ty không kết nối được VPN.',
                                 impact=impact, urgency_reported=urgency), created_at=NOW)
    assert Reason.CRITICAL in result.gate.reasons and not result.gate.auto_ready


def test_rules_preserve_failure_negation_but_ignore_healthy_mentions(service):
    assert service.rules.tasks('VPN không kết nối được.', 'NETWORK', service.policy)
    assert not service.rules.tasks('Tôi không dùng VPN.', 'NETWORK', service.policy)
    assert not service.rules.tasks('VPN vẫn hoạt động bình thường.', 'NETWORK', service.policy)
    flags, suggestion, _ = service.rules.signals('Không gấp, vẫn làm việc được.', 'LOW', 'HIGH')
    assert suggestion.value == 'LOW' and Reason.URGENCY_CONFLICT in flags
    flags, suggestion, _ = service.rules.signals('Cần kiểm tra Excel.', 'LOW', 'MEDIUM')
    assert suggestion is None
    assert Reason.CRITICAL not in service.rules.signals('Không có ransomware, không mất dữ liệu.', 'LOW', 'LOW')[0]
    assert Reason.CRITICAL not in service.rules.signals('Phần mềm nghiệp vụ cần sửa thiết lập mã hóa Unicode.', 'LOW', 'LOW')[0]


def test_unknown_rule_task_rejected_before_inference(tmp_path):
    taxonomy, policy = load_configuration(ROOT / 'configs')
    rule = json.loads((ROOT / 'configs/nlp-rules-v1.json').read_text(encoding='utf-8'))
    rule['tasks'][0]['task'] = 'UNKNOWN_SKILL_TASK'
    path = tmp_path / 'rules.json'
    path.write_text(json.dumps(rule), encoding='utf-8')
    with pytest.raises(ValueError, match='Unknown task'):
        RuleEngine(path, taxonomy, policy)


@pytest.mark.parametrize('title,description,reason', [
    ('Thực đơn', 'Nhờ thay thực đơn căn tin.', Reason.OTHER),
    ('Chưa rõ', 'Chưa rõ lỗi kết nối hay quyền truy cập.', Reason.AMBIGUOUS),
    ('Hai sự cố độc lập', 'Có hai việc riêng cần giải quyết.', Reason.POSSIBLE_MULTI_ISSUE)])
def test_scope_ambiguity_multi_issue_have_no_invented_skills(service, title, description, reason):
    result = service.run(request(service, title, description), created_at=NOW)
    assert reason in result.analysis.flags
    assert result.analysis.category == 'OTHER' and not result.analysis.required_skills
    assert not result.gate.auto_ready


def test_policy_uses_reported_urgency_created_at_and_never_extends_deadline(service):
    req = request(service)
    features = service.features(req)
    result = service.run_features(features, created_at=NOW, existing_due_at=NOW + timedelta(minutes=1))
    assert result.policy_result.priority == service.policy.priority_matrix[req.impact][req.urgency_reported]
    assert result.policy_result.due_at == NOW + timedelta(minutes=1)
    assert not result.analysis.urgency_suggestion


def test_model_failure_routes_review_without_losing_ticket_or_critical(service, monkeypatch):
    def failed(*args):
        raise RuntimeError('synthetic inference fault')
    monkeypatch.setattr(service.encoder, 'encode', failed)
    result = service.run(request(service, impact='HIGH', urgency_reported='HIGH'), created_at=NOW)
    assert result.analysis.ticket_id == 101 and result.analysis.input_revision == 2
    assert {Reason.NLP_ERROR, Reason.CRITICAL} <= set(result.gate.reasons)
    assert not result.gate.auto_ready


def test_version_mismatch_rejected(service):
    req = request(service).model_copy(update={'versions': service.versions.model_copy(update={'rule_version': 'stale'})})
    with pytest.raises(ValueError, match='versions differ'):
        service.analyze(req)


def test_manual_marker_only_replaces_confidence_and_resolved_information(service):
    from app.schemas.contracts import effective_fingerprint
    result = service.run(request(service), created_at=NOW)
    # Build a corrected complete effective record, no supervisor command is invoked.
    task = service.policy.tasks['VPN_ACCESS']
    values = dict(category='NETWORK', required_skills=[s.model_dump(mode='json') for s in task.required_skills],
        impact='LOW', urgency='MEDIUM', priority='P3_MEDIUM', estimated_minutes=45,
        due_at=(NOW + timedelta(minutes=1440)).isoformat().replace('+00:00', 'Z'),
        policy_version='policy-v1', input_revision=2, row_version=3, information_source='MANUAL_VALIDATED')
    values['effective_data_hash'] = effective_fingerprint(values)
    values['validation'] = dict(input_revision=2, effective_data_hash=values['effective_data_hash'],
                                validated_by=5, validated_at=NOW)
    effective = EffectiveTicketData(**values)
    analysis = result.analysis.model_copy(update={'review_required': True,
        'review_reasons': (Reason.LOW_SCORE, Reason.LOW_MARGIN, Reason.AMBIGUOUS)})
    assert not evaluate_gate(analysis, effective, service.policy).auto_ready
    cleared = evaluate_gate(analysis, effective, service.policy, resolved_information_reasons=(Reason.AMBIGUOUS,))
    assert cleared.auto_ready and cleared.manual_validation_used
    critical = evaluate_gate(analysis, effective, service.policy,
        resolved_information_reasons=(Reason.AMBIGUOUS, Reason.CRITICAL), external_reasons=(Reason.CRITICAL,))
    assert not critical.auto_ready
    resource = evaluate_gate(analysis, effective, service.policy,
        resolved_information_reasons=(Reason.AMBIGUOUS,), external_reasons=(Reason.NO_CAPACITY,))
    assert resource.auto_ready  # information-ready, never a claim of actual assignment
    stale = analysis.model_copy(update={'input_revision': 3})
    assert not evaluate_gate(stale, effective, service.policy).auto_ready
    flagged = analysis.model_copy(update={'review_reasons': (), 'flags': (Reason.CRITICAL,)})
    assert not evaluate_gate(flagged, effective, service.policy).auto_ready


def test_validated_candidate_is_loaded_and_bound_to_runtime(service, tmp_path):
    candidate_path = ROOT / 'configs/nlp-candidate-v1.json'
    candidate = json.loads(candidate_path.read_text(encoding='utf-8'))
    selected = NLPService(encoder=service.encoder, cache_dir=tmp_path / 'cache')
    assert selected.thresholds.model_dump() == candidate['thresholds']
    assert selected.versions.model_dump(mode='json') == candidate['versions']
    for name in ['taxonomy-v1.json', 'policy-v1.json', 'references-v1.json', 'nlp-rules-v1.json']:
        (tmp_path / name).write_bytes((ROOT / 'configs' / name).read_bytes())
    candidate['runtime_hashes']['configs/nlp-rules-v1.json'] = '0' * 64
    (tmp_path / 'nlp-candidate-v1.json').write_text(json.dumps(candidate), encoding='utf-8')
    with pytest.raises(ValueError, match='runtime/config hash mismatch'):
        NLPService(config_dir=tmp_path, encoder=service.encoder, cache_dir=tmp_path / 'bad-cache')


def test_threshold_inclusivity_is_greater_or_equal(service):
    features = service.features(request(service))
    score = features.ranking[0].score
    margin = score - features.ranking[1].score
    analysis, _ = service.analyze_features(features, Thresholds(tau_score=score, tau_margin=margin))
    assert Reason.LOW_SCORE not in analysis.flags and Reason.LOW_MARGIN not in analysis.flags
