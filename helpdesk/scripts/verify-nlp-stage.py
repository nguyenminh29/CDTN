"""Independent P2 evidence/integrity checks. Holdout access is hashing only."""
from collections import Counter
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'evidence/2026-11-05/P2-02-04'
sys.path.insert(0, str(ROOT / 'backend'))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def skills(rows):
    return {(s['code'], s['min_level']) for s in rows if s['mandatory']}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    from app.schemas.nlp import PipelineResult
    from app.nlp.preprocess import render
    from app.schemas.configuration import load_configuration
    taxonomy, policy = load_configuration(ROOT / 'configs')
    catalog = {s.code: s.id for s in taxonomy.skills}
    candidate = read(ROOT / 'configs/nlp-candidate-v1.json')
    assert candidate == read(OUT / 'validation-v1/candidate.json')
    assert all(sha(ROOT / name) == value for name, value in candidate['runtime_hashes'].items())
    dev_freeze = read(OUT / 'dev-v2/freeze.json')
    val_freeze = read(OUT / 'validation-v1/freeze.json')
    assert dev_freeze == val_freeze
    assert dev_freeze['selection_protocol'] == candidate['selection_protocol']
    for name in ['dev-v1', 'dev-v2', 'validation-v1']:
        freeze = read(OUT / name / 'freeze.json')
        assert all(sha(OUT / name / 'runtime-snapshot' / p) == value for p, value in freeze['runtime_hashes'].items())
    reference_rows = read(ROOT / 'configs/references-v1.json')['references']
    dev_inputs = {r['ticket_sample_id']: r for line in (ROOT / 'datasets/foundation-v1/dev/inputs.jsonl').read_text(encoding='utf-8').splitlines() for r in [json.loads(line)]}
    assert len(reference_rows) == 50 and set(Counter(r['category'] for r in reference_rows).values()) == {10}
    for ref in reference_rows:
        sample = dev_inputs[ref['ticket_sample_id']]
        assert ref['source_split'] == 'dev' and ref['incident_group_id'] == sample['incident_group_id']
        assert (ref['title'], ref['description']) == (sample['title'], sample['description'])
    summaries = {}
    for split, run in [('dev', 'dev-v2'), ('validation', 'validation-v1')]:
        inputs = {r['ticket_sample_id']: r for line in (ROOT / f'datasets/foundation-v1/{split}/inputs.jsonl').read_text(encoding='utf-8').splitlines() for r in [json.loads(line)]}
        labels = {r['ticket_sample_id']: r for line in (ROOT / f'datasets/foundation-v1/{split}/labels.jsonl').read_text(encoding='utf-8').splitlines() for r in [json.loads(line)]}
        summary = read(OUT / run / 'summary.json')
        grid = read(OUT / run / 'threshold-grid.json')
        rows_by_grid = {}
        for line in (OUT / run / 'grid-predictions.jsonl').read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            result = PipelineResult.model_validate(row['result'])
            sample = inputs[row['sample_id']]
            assert result.analysis.input_revision == 1
            assert result.analysis.versions.model_dump(mode='json') == summary['versions']
            assert all(catalog[s.code] == s.skill_id for s in result.analysis.required_skills)
            assert all(s.evidence in render(sample['title'], sample['description']) for s in result.analysis.required_skills if s.source == 'RULE')
            if result.token_count > 128:
                assert 'TEXT_TOO_LONG' in result.analysis.flags and not result.gate.auto_ready
                assert not result.analysis.category_ranking and not result.truncation_applied
            if result.policy_result.priority:
                priority = policy.priority_matrix[sample['impact']][sample['urgency_reported']]
                created = datetime.fromisoformat(sample['created_at'].replace('Z', '+00:00'))
                assert result.policy_result.priority == priority
                assert result.policy_result.due_at == created + timedelta(minutes=policy.resolution_sla_minutes[priority])
            if result.gate.auto_ready:
                assert result.gate.information_pass and result.policy_result.effective_data is not None
                assert not set(result.gate.reasons) & set(policy.review_blockers)
            rows_by_grid.setdefault(row['threshold_key'], []).append(row)
        for item in grid:
            rows = rows_by_grid[item['key']]
            assert len(rows) == len(inputs) and len({r['sample_id'] for r in rows}) == len(inputs)
            auto = [r for r in rows if r['result']['gate']['auto_ready']]
            bad = 0
            for row in auto:
                gold = labels[row['sample_id']]
                a = row['result']['analysis']
                bad += bool(gold['gold_review_reasons'] or a['category'] != gold['gold_category']
                    or skills(a['required_skills']) != skills(gold['gold_required_skills'])
                    or row['result']['policy_result']['priority'] != gold['gold_priority'])
            assert len(auto) == item['auto_count'] and bad == item['unsafe_auto_count']
            assert item['coverage'] == len(auto) / len(inputs)
            assert item['selective_error'] == (bad / len(auto) if auto else None)
        eligible = [v for v in grid if v['unsafe_auto_count'] == v['auto_critical_count'] == 0]
        expected = max(eligible, key=lambda v: (v['auto_count'], v['tau_margin'], v['tau_score']))
        assert expected == summary['selected']
        chosen = rows_by_grid[expected['key']]
        summaries[split] = {'samples': len(inputs), 'grid_rows_checked': len(grid), 'auto_count': expected['auto_count'],
            'auto_incident_groups': len({r['incident_group_id'] for r in chosen if r['result']['gate']['auto_ready']}),
            'coverage': expected['coverage'], 'selective_error': expected['selective_error'],
            'critical_detected': expected['critical_detected_count'], 'critical_gold': expected['critical_gold_count']}
    before = read(OUT / 'before-hashes.json')
    changed = [name for name, value in before.items() if sha(ROOT.parent / name) != value]
    allowed = {str(Path('research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md')),
               str(Path('helpdesk/docs/runbook.md')), str(Path('helpdesk/docs/implementation/nlp-model.md'))}
    assert set(changed) <= allowed, changed
    held = read(OUT / 'input-audit.json')['test_hashes']
    assert all(sha(ROOT.parent / name) == value for name, value in held.items())
    assert all(sha(ROOT / name) == value for name, value in read(ROOT / 'configs/config-lock-v1.json')['files_sha256'].items())
    import numpy as np
    with np.load(OUT / 'reference-embeddings.npz', allow_pickle=False) as saved:
        vectors = saved['embeddings']
        assert vectors.shape == (50, 384) and np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-5)
    db = read(OUT / 'db-audit.json')
    assert db['status'] == 'CONNECTED' and not db['database_writes']
    assert db['metadata']['datadir_matches_project'] and db['tables'] == []
    log = (OUT / 'pytest-final.log').read_text(encoding='utf-8-sig')
    assert '66 passed' in log and 'warning' not in log.lower()
    result = {'result': 'PASS', 'evidence_id': 'NLP-P2-20261105-v1', 'summaries': summaries,
        'runtime_matches_frozen_validation': True, 'all_24_grid_aggregates_recomputed_independently': True,
        'predictions_contract_catalog_evidence_policy_checks': 'PASS', 'reference_vectors_shape': [50, 384],
        'test_contents_parsed': False, 'test_integrity_hash_only': True, 'test_files_unchanged': held,
        'original_config_lock_preserved': True, 'changed_preexisting_files': changed,
        'pytest_passed': 66, 'database': db, 'next_stage_not_implemented': 'P3 onward',
        'gate': 'G1 functional acceptance only; validation coverage 4/40, no operational quality guarantee'}
    target = OUT / 'artifact-check.json'
    if target.exists():
        raise RuntimeError('Refusing to overwrite artifact-check.json')
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'result': 'PASS', 'summaries': summaries, 'preexisting_changes': changed}, ensure_ascii=False))


if __name__ == '__main__':
    main()
