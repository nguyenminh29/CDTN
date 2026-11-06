"""P1-01..03 authoring/split/reference construction; no model/ranking/threshold tuning."""
from collections import Counter
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.schemas.dataset import Annotation, TicketInput
from foundation_common import ROOT, canonical, file_hash, write_artifact
from foundation_dataset_source import FAMILIES, REVIEW_FAMILIES


def main():
    policy = json.loads((ROOT / 'configs/policy-v1.json').read_text(encoding='utf-8'))
    grouped = []
    for category, lines in FAMILIES.items():
        entries = [line.split('|') for line in lines.strip().splitlines()]
        assert len(entries) == 16
        for index, (family, task, title, first, second) in enumerate(entries):
            split = 'dev' if index < 8 else 'validation' if index < 11 else 'test'
            impact, urgency = [('LOW', 'MEDIUM'), ('LOW', 'LOW'), ('MEDIUM', 'MEDIUM'), ('LOW', 'HIGH')][index % 4]
            grouped.append((split, family, task, category, [], title, first, second, impact, urgency))
    for line in REVIEW_FAMILIES.strip().splitlines():
        split, family, task, category, reason, title, first, second, impact, urgency = line.split('|')
        if first == 'LONG_A':
            first = 'Ứng dụng hiển thị lỗi khi mở chức năng báo cáo. ' * 90
            second = 'Màn hình báo cáo của phần mềm không hoàn thành thao tác mở. ' * 90
        grouped.append((split, family, task, category, [reason], title, first, second, impact, urgency))
    assert len(grouped) == 100
    assert len({group[1] for group in grouped}) == 100
    inputs, labels = {s: [] for s in ('dev', 'validation', 'test')}, {s: [] for s in ('dev', 'validation', 'test')}
    for number, (split, family, task, category, reasons, title, first, second, impact, urgency) in enumerate(grouped, 1):
        impact = None if impact == '-' else impact
        urgency = None if urgency == '-' else urgency
        category = None if category == '-' else category
        group_id = f'foundation-{family}'
        for variant, description in enumerate((first, second), 1):
            sample_id = f'FND-{number:03d}-{variant}'
            created = datetime(2026, 11, 5, 2, 0, tzinfo=timezone.utc) + timedelta(minutes=number)
            item = TicketInput(ticket_sample_id=sample_id, incident_group_id=group_id, family_id=family, split=split,
                title=title, description=description, impact=impact, urgency_reported=urgency, created_at=created)
            task_policy = policy['tasks'].get(task)
            requirements = [] if task_policy is None else [dict(skill, source='GOLD_PROTOTYPE') for skill in task_policy['required_skills']]
            priority = policy['priority_matrix'][impact][urgency] if impact and urgency else None
            due = created + timedelta(minutes=policy['resolution_sla_minutes'][priority]) if priority else None
            annotation = Annotation(ticket_sample_id=sample_id, incident_group_id=group_id, gold_category=category,
                gold_required_skills=requirements, gold_review_reasons=reasons, critical_label='CRITICAL' in reasons,
                gold_priority=priority, estimated_minutes=task_policy['estimated_minutes'] if task_policy else None,
                due_at=due, policy_version=policy['version'],
                annotation_evidence=f'Nhóm tự tạo {family}; yêu cầu tối thiểu theo task {task}; review={reasons or "không"}. Nhãn prototype, chưa phản biện độc lập.')
            inputs[split].append(item.model_dump(mode='json'))
            labels[split].append(annotation.model_dump(mode='json'))
    file_hashes = {}
    for split in inputs:
        input_path = f'datasets/foundation-v1/{split}/inputs.jsonl'
        label_path = f'datasets/foundation-v1/{split}/' + ('labels.locked.jsonl' if split == 'test' else 'labels.jsonl')
        file_hashes[input_path] = write_artifact(input_path, inputs[split], jsonl=True)
        file_hashes[label_path] = write_artifact(label_path, labels[split], jsonl=True)
    references = []
    dev_labels = {r['ticket_sample_id']: r for r in labels['dev']}
    for category in FAMILIES:
        eligible = [r for r in inputs['dev'] if dev_labels[r['ticket_sample_id']]['gold_category'] == category
                    and not dev_labels[r['ticket_sample_id']]['gold_review_reasons']]
        # One per incident first, then a few paraphrases; exactly ten per specialist category.
        chosen = eligible[::2] + eligible[1::2][:2]
        assert len(chosen) == 10
        for row in chosen:
            references.append({'reference_id': f'REF-{row["ticket_sample_id"]}', 'category': category,
                'ticket_sample_id': row['ticket_sample_id'], 'incident_group_id': row['incident_group_id'],
                'title': row['title'], 'description': row['description'], 'source_split': 'dev'})
    ref_file = 'configs/references-v1.json'
    file_hashes[ref_file] = write_artifact(ref_file, {'version': 'references-v1', 'taxonomy_version': 'taxonomy-v1',
                'selection': 'dev only; authored categories; no model-based selection', 'references': references})
    all_inputs = sum(inputs.values(), [])
    group_sets = {s: {r['incident_group_id'] for r in rows} for s, rows in inputs.items()}
    overlaps = {f'{a}:{b}': len(group_sets[a] & group_sets[b]) for a, b in [('dev', 'validation'), ('dev', 'test'), ('validation', 'test')]}
    assert not any(overlaps.values())
    assert {s: len(rows) for s, rows in inputs.items()} == {'dev': 100, 'validation': 40, 'test': 60}
    manifest_path = ROOT / 'datasets/foundation-v1/manifest.json'
    created_at = json.loads(manifest_path.read_text(encoding='utf-8'))['created_at'] if manifest_path.exists() else datetime.now(timezone.utc).isoformat()
    manifest = {'dataset_version': 'foundation-v1', 'source': 'author_created_synthetic', 'created_by': 'codex_assistant_synthetic',
        'created_at': created_at, 'license_permission': 'new text authored for this project; no real user or enterprise records',
        'sample_count': len(all_inputs), 'incident_group_count': len(grouped),
        'split_method': 'preassigned incident families; pairs of paraphrases stay together; no random split', 'split_seed': None,
        'split_counts': {s: len(rows) for s, rows in inputs.items()}, 'group_counts': {s: len(rows) for s, rows in group_sets.items()},
        'category_counts': {s: dict(Counter(r['gold_category'] or 'UNDETERMINED_REVIEW' for r in rows)) for s, rows in labels.items()},
        'review_reason_counts': {s: dict(Counter(reason for r in rows for reason in r['gold_review_reasons'])) for s, rows in labels.items()},
        'critical_counts': {s: sum(r['critical_label'] for r in rows) for s, rows in labels.items()},
        'group_overlap_counts': overlaps, 'rubric_version': 'rubric-v1', 'rubric_path': 'docs/implementation/annotation-rubric.md', 'reviewers': [],
        'label_status': 'PROTOTYPE_SINGLE_ANNOTATOR', 'label_freeze': 'after authoring and structural audit, before any NLP development/validation on this dataset',
        'test_status': 'LOCKED_NOT_EVALUATED; labels were created/structurally validated in P1, not a blind human test',
        'reference_version': 'references-v1', 'reference_counts': dict(Counter(r['category'] for r in references)),
        'policy_version': 'policy-v1', 'policy_sha256': file_hash('configs/policy-v1.json'),
        'authoring_source_sha256': file_hash('scripts/foundation_dataset_source.py'), 'files_sha256': file_hashes,
        'known_limitations': ['Synthetic single-author labels, no external adjudication or enterprise ground truth.',
            'Taxonomy and technical vocabulary overlap across splits by design; family grouping prevents known episode paraphrase leakage, not all semantic similarity.',
            'Two paraphrases per group are correlated; report counts and group-aware uncertainty.',
            'OTHER is fallback; ambiguous samples use null category rather than forced certainty.',
            'No pilot rows imported; historical pilot test is consumed and excluded from this holdout.',
            'Freeze is a protocol/hash control, not encryption or access-control security.'],
    }
    write_artifact('datasets/foundation-v1/manifest.json', manifest)
    write_artifact('datasets/foundation-v1/test/label-lock.json', {'dataset_version': 'foundation-v1',
        'labels_sha256': file_hashes['datasets/foundation-v1/test/labels.locked.jsonl'],
        'inputs_sha256': file_hashes['datasets/foundation-v1/test/inputs.jsonl'],
        'allowed_next_use': 'hash integrity checks only until P9 protocol/config is frozen; no tuning or predictions in P0/P1/P2',
        'authoring_exception': 'construction script validates label structure before freeze; no model is loaded'})
    print('Prepared 200 new synthetic samples in 100 groups, 100/40/60 split, 50 dev-only references; no NLP execution')


if __name__ == '__main__':
    main()
