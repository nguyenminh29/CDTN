"""P2 dev/validation only. Never opens test inputs, gold or dataset authoring code."""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def runtime_hashes():
    paths = [ROOT / 'configs' / name for name in ['taxonomy-v1.json', 'policy-v1.json',
              'references-v1.json', 'nlp-rules-v1.json']]
    paths += list((ROOT / 'backend/app/nlp').glob('*.py'))
    paths += [ROOT / 'backend/app/nlp/model-lock.json', ROOT / 'backend/app/schemas/nlp.py']
    return {str(p.relative_to(ROOT)): sha(p) for p in sorted(paths)}


def metrics(rows, labels):
    annotated = [r for r in rows if labels[r['sample_id']]['gold_category'] is not None]
    specialists = [r for r in annotated if labels[r['sample_id']]['gold_category'] != 'OTHER']
    auto = [r for r in rows if r['result']['gate']['auto_ready']]
    error_rows = []
    category_errors = skill_errors = unsafe = 0
    for row in auto:
        y = labels[row['sample_id']]
        a = row['result']['analysis']
        cat_bad = a['category'] != y['gold_category']
        skill_bad = skillset(a['required_skills']) != skillset(y['gold_required_skills'])
        priority_bad = row['result']['policy_result']['priority'] != y['gold_priority']
        bad = bool(y['gold_review_reasons']) or cat_bad or skill_bad or priority_bad
        category_errors += cat_bad
        skill_errors += skill_bad
        unsafe += bad
        if bad:
            error_rows.append(row['sample_id'])
    critical = [r for r in rows if labels[r['sample_id']]['critical_label']]
    review_gold = [r for r in rows if labels[r['sample_id']]['gold_review_reasons']]
    correct_category = sum(r['result']['analysis']['category'] == labels[r['sample_id']]['gold_category'] for r in annotated)
    raw_correct = sum(bool(r['result']['analysis']['category_ranking']) and
        r['result']['analysis']['category_ranking'][0]['code'] == labels[r['sample_id']]['gold_category'] for r in specialists)
    tp = fp = fn = exact = 0
    for r in specialists:
        predicted = skillset(r['result']['analysis']['required_skills'])
        gold = skillset(labels[r['sample_id']]['gold_required_skills'])
        tp += len(predicted & gold)
        fp += len(predicted - gold)
        fn += len(gold - predicted)
        exact += predicted == gold
    per_class = {}
    for category in ['NETWORK', 'HARDWARE', 'SOFTWARE', 'ACCOUNT_ACCESS', 'EMAIL_COLLAB', 'OTHER']:
        true_positive = sum(labels[r['sample_id']]['gold_category'] == category == r['result']['analysis']['category'] for r in annotated)
        false_positive = sum(labels[r['sample_id']]['gold_category'] != category == r['result']['analysis']['category'] for r in annotated)
        false_negative = sum(labels[r['sample_id']]['gold_category'] == category != r['result']['analysis']['category'] for r in annotated)
        per_class[category] = 2 * true_positive / (2 * true_positive + false_positive + false_negative) if (2 * true_positive + false_positive + false_negative) else None
    critical_detected = sum('CRITICAL' in r['result']['analysis']['flags'] for r in critical)
    return {'total': len(rows), 'auto_count': len(auto), 'coverage': len(auto) / len(rows),
        'information_pass_count': sum(r['result']['gate']['information_pass'] for r in rows),
        'unsafe_auto_count': unsafe, 'unsafe_auto_ids': error_rows,
        'selective_error': unsafe / len(auto) if auto else None,
        'auto_category_errors': category_errors, 'auto_skill_errors': skill_errors,
        'auto_critical_count': sum(r['result']['gate']['auto_ready'] for r in critical),
        'critical_gold_count': len(critical), 'critical_detected_count': critical_detected,
        'critical_recall': critical_detected / len(critical) if critical else None,
        'critical_false_positive_count': sum('CRITICAL' in r['result']['analysis']['flags'] and not labels[r['sample_id']]['critical_label'] for r in rows),
        'review_gold_count': len(review_gold),
        'review_gold_routed_to_review': sum(not r['result']['gate']['auto_ready'] for r in review_gold),
        'category_accuracy': correct_category / len(annotated) if annotated else None,
        'category_correct': correct_category, 'category_denominator_nonnull_gold': len(annotated),
        'ambiguous_null_gold_count': len(rows) - len(annotated),
        'raw_top_specialist_correct': raw_correct, 'raw_top_specialist_denominator': len(specialists),
        'raw_top_specialist_accuracy': raw_correct / len(specialists) if specialists else None,
        'category_f1_by_class': per_class,
        'category_macro_f1': sum(v for v in per_class.values() if v is not None) / sum(v is not None for v in per_class.values()),
        'skill_tp': tp, 'skill_fp': fp, 'skill_fn': fn,
        'skill_precision': tp / (tp + fp) if tp + fp else None,
        'skill_recall': tp / (tp + fn) if tp + fn else None,
        'skill_exact_count': exact, 'skill_exact_denominator_specialist_gold': len(specialists),
        'reason_counts': dict(Counter(reason for r in rows for reason in r['result']['gate']['reasons']))}


def skillset(skills):
    return {(s['code'], s['min_level']) for s in skills if s['mandatory']}


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    parser = argparse.ArgumentParser()
    parser.add_argument('--split', choices=['dev', 'validation'], required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--dev-freeze', help='Required when selecting thresholds on validation')
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    output.relative_to((ROOT / 'evidence').resolve())
    output.mkdir(parents=True, exist_ok=False)
    frozen = runtime_hashes()
    policy = read(ROOT / 'configs/policy-v1.json')
    protocol = {'version': 'nlp-selection-v1', 'grid': policy['nlp_threshold_grid'],
        'defined_before_validation': True,
        'eligibility': 'zero unsafe_auto_count and zero auto_critical_count on validation',
        'unsafe_auto': 'gold review required OR routed category wrong OR mandatory skill/min_level set wrong OR policy priority wrong',
        'selection': 'eligible max auto_count; ties higher tau_margin, then higher tau_score',
        'no_eligible_candidate': 'do not write candidate or close G1; return to dev in a new version',
        'test_access': 'No paths in test/ may be opened for content; existing hashes only',
        'limits': 'Synthetic single-author grouped validation, not an operational risk guarantee; P9 remains locked'}
    if args.split == 'validation':
        if not args.dev_freeze:
            parser.error('--dev-freeze required for validation')
        dev_freeze = read((ROOT / args.dev_freeze).resolve())
        if frozen != dev_freeze['runtime_hashes'] or protocol != dev_freeze['selection_protocol']:
            raise ValueError('Rule/reference/runtime changed after development freeze')
    write(output / 'freeze.json', {'runtime_hashes': frozen, 'selection_protocol': protocol})
    write(output / 'selection-protocol.json', protocol)
    for name in frozen:
        target = output / 'runtime-snapshot' / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes((ROOT / name).read_bytes())
    inputs_path = ROOT / f'datasets/foundation-v1/{args.split}/inputs.jsonl'
    labels_path = ROOT / f'datasets/foundation-v1/{args.split}/labels.jsonl'
    # These explicit split paths are the only ticket/label content opened.
    inputs = [json.loads(line) for line in inputs_path.read_text(encoding='utf-8').splitlines()]
    labels = {y['ticket_sample_id']: y for line in labels_path.read_text(encoding='utf-8').splitlines() for y in [json.loads(line)]}
    opened = []
    test_root = (ROOT / 'datasets/foundation-v1/test').resolve()
    def enforce_data_boundary(event, arguments):
        if event == 'open' and isinstance(arguments[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(arguments[0])).resolve()
            if path.is_relative_to(test_root) or path.name == 'foundation_dataset_source.py':
                raise RuntimeError('Holdout/authoring content access forbidden in P2 inference')
            if path.is_relative_to(ROOT / 'datasets/foundation-v1'):
                opened.append(str(path.relative_to(ROOT)))
        if event in {'socket.connect', 'socket.getaddrinfo'}:
            raise RuntimeError('Network forbidden in P2 inference')
    sys.addaudithook(enforce_data_boundary)
    os.environ['HF_HUB_OFFLINE'] = os.environ['TRANSFORMERS_OFFLINE'] = '1'
    os.environ['HF_HUB_DISABLE_TELEMETRY'] = '1'
    from app.nlp.service import NLPService
    from app.schemas.contracts import AnalysisRequest
    from app.schemas.nlp import Thresholds
    service = NLPService(thresholds=Thresholds(tau_score=0.65, tau_margin=0.07))
    features = []
    timings = []
    for i, row in enumerate(inputs, start=1):
        req = AnalysisRequest(ticket_id=i, input_revision=1, title=row['title'], description=row['description'],
            impact=row['impact'], urgency_reported=row['urgency_reported'], versions=service.versions)
        started = perf_counter()
        features.append(service.features(req))
        timings.append(perf_counter() - started)
    grid, predictions = [], {}
    for score in protocol['grid']['tau_score']:
        for margin in protocol['grid']['tau_margin']:
            thresholds = Thresholds(tau_score=score, tau_margin=margin)
            rows = []
            for sample, feature in zip(inputs, features):
                created_at = datetime.fromisoformat(sample['created_at'].replace('Z', '+00:00'))
                result = service.run_features(feature, created_at=created_at, thresholds=thresholds)
                rows.append({'sample_id': sample['ticket_sample_id'], 'incident_group_id': sample['incident_group_id'],
                             'result': result.model_dump(mode='json')})
            key = f'{score:.2f}-{margin:.2f}'
            value = {'key': key, 'tau_score': score, 'tau_margin': margin, **metrics(rows, labels)}
            grid.append(value)
            predictions[key] = rows
    eligible = [v for v in grid if v['unsafe_auto_count'] == v['auto_critical_count'] == 0]
    selected = max(eligible, key=lambda v: (v['auto_count'], v['tau_margin'], v['tau_score'])) if eligible else None
    # Development can be inspected even if no candidate meets validation selection criteria.
    chosen = selected or min(grid, key=lambda v: (v['unsafe_auto_count'], -v['tau_score'], -v['tau_margin']))
    write(output / 'threshold-grid.json', grid)
    with (output / 'threshold-grid.csv').open('w', encoding='utf-8', newline='') as stream:
        columns = ['tau_score', 'tau_margin', 'total', 'auto_count', 'coverage', 'unsafe_auto_count',
                   'selective_error', 'auto_category_errors', 'auto_skill_errors', 'auto_critical_count', 'critical_recall']
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction='ignore')
        writer.writeheader()
        writer.writerows(grid)
    with (output / 'predictions.jsonl').open('w', encoding='utf-8') as stream:
        for row in predictions[chosen['key']]:
            stream.write(json.dumps(row, ensure_ascii=False) + '\n')
    # Per-grid routes/requirements retained too, so every aggregate is independently reproducible.
    with (output / 'grid-predictions.jsonl').open('w', encoding='utf-8') as stream:
        for key, rows in predictions.items():
            for row in rows:
                stream.write(json.dumps({'threshold_key': key, **row}, ensure_ascii=False) + '\n')
    errors = []
    for row in predictions[chosen['key']]:
        gold = labels[row['sample_id']]
        a = row['result']['analysis']
        if a['category'] != gold['gold_category'] or skillset(a['required_skills']) != skillset(gold['gold_required_skills']) or gold['critical_label'] != ('CRITICAL' in a['flags']):
            errors.append({'sample_id': row['sample_id'], 'gold_category': gold['gold_category'],
                'routed_category': a['category'], 'top_category': a['category_ranking'][0]['code'] if a['category_ranking'] else None,
                'gold_skills': sorted(skillset(gold['gold_required_skills'])), 'predicted_skills': sorted(skillset(a['required_skills'])),
                'gold_review': gold['gold_review_reasons'], 'predicted_reasons': row['result']['gate']['reasons'],
                'auto_ready': row['result']['gate']['auto_ready']})
    write(output / 'errors.json', errors)
    summary = {'run_id': f'NLP-P2-{args.split.upper()}-20261105-v1', 'split': args.split,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(), 'input_sha256': sha(inputs_path), 'label_sha256': sha(labels_path),
        'sample_count': len(inputs), 'incident_groups': len({r['incident_group_id'] for r in inputs}),
        'runtime_hashes': frozen, 'selection_protocol': protocol, 'selected': selected,
        'reported_thresholds': {'tau_score': chosen['tau_score'], 'tau_margin': chosen['tau_margin']},
        'reported_metrics': chosen, 'error_rows': len(errors), 'reference_cache': service.cache_info,
        'versions': service.versions.model_dump(mode='json'), 'inference_seconds_per_sample': timings,
        'holdout_content_access': 'denied by Python audit hook; no test predictions or labels opened',
        'dataset_content_opened_by_runner': [str(inputs_path.relative_to(ROOT)), str(labels_path.relative_to(ROOT))],
        'post_import_dataset_opens': opened, 'offline': True,
        'limits': ['P2 development/validation only, not P9 final experiment',
                   'Synthetic single-annotator labels; paired/grouped examples are not independent enterprise observations',
                   'Zero observed selective errors is not a guarantee; false reviews and missed signals remain possible']}
    write(output / 'summary.json', summary)
    if runtime_hashes() != frozen:
        raise RuntimeError('Runtime/config changed during inference')
    if args.split == 'validation' and selected:
        write(output / 'candidate.json', {'version': 'nlp-candidate-v1', 'status': 'VALIDATION_CANDIDATE_NOT_P9_FROZEN',
            'thresholds': summary['reported_thresholds'], 'versions': summary['versions'], 'runtime_hashes': frozen,
            'validation_run': summary['run_id'], 'selection_protocol': protocol,
            'validation_evidence': str((output / 'summary.json').relative_to(ROOT)),
            'metrics': selected, 'test_used': False})
    print(json.dumps({'split': args.split, 'selected': selected, 'errors': len(errors)}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
