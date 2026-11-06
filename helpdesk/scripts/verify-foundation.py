"""Audit P0/P1 artifacts. Default never opens holdout labels or loads the encoder."""
from collections import Counter
from datetime import datetime, timezone
from itertools import product
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'backend'))
from app.schemas.configuration import load_configuration
from app.schemas.dataset import Annotation, DevelopmentScenario, TicketInput
from foundation_common import ROOT, file_hash

PROJECT = ROOT.parent
OUT = ROOT / 'evidence/2026-11-05/P0-P1-foundation'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def lines(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines() if line]


def normalized(text):
    return ' '.join(re.findall(r'\w+', unicodedata.normalize('NFC', text).casefold()))


def candidate_pairs(snapshot):
    """Tiny fixture arithmetic oracle, not a reusable assignment engine or solver."""
    active = {'ASSIGNED', 'IN_PROGRESS', 'WAITING_REQUESTER'}
    pairs, capacities, slots = {}, {}, {}
    for tech in snapshot.technicians:
        old = [a for a in snapshot.existing_assignments if a.technician_id == tech.technician_id and a.ticket_status in active]
        minutes = max(0, int((min(tech.shift_end, snapshot.horizon_end) - max(tech.shift_start, snapshot.as_of)).total_seconds() // 60))
        capacity = min(tech.capacity_minutes, minutes)
        capacities[tech.technician_id] = max(0, capacity - sum(a.remaining_minutes for a in old))
        slots[tech.technician_id] = max(0, tech.max_active - len(old))
    for ticket in snapshot.tickets:
        pairs[ticket.ticket_id] = []
        for tech in snapshot.technicians:
            skills = {s.code: s.level for s in tech.skills}
            if (tech.account_active and 'TECHNICIAN' in tech.roles and tech.department_id == snapshot.department_id
                and tech.available and not tech.on_leave and tech.shift_start <= snapshot.as_of < tech.shift_end
                and all(skills.get(s.code, 0) >= s.min_level for s in ticket.effective.required_skills if s.mandatory)
                and ticket.effective.estimated_minutes <= capacities[tech.technician_id] and slots[tech.technician_id] > 0):
                pairs[ticket.ticket_id].append(tech.technician_id)
    return pairs, capacities, slots


def feasible(snapshot, assignment, capacities, slots, pairs):
    tickets = {t.ticket_id: t for t in snapshot.tickets}
    return (all(j in pairs.get(i, []) for i, j in assignment.items())
        and all(sum(tickets[i].effective.estimated_minutes for i, owner in assignment.items() if owner == j) <= c for j, c in capacities.items())
        and all(sum(owner == j for owner in assignment.values()) <= n for j, n in slots.items()))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    taxonomy, policy = load_configuration(ROOT / 'configs')
    manifest = read(ROOT / 'datasets/foundation-v1/manifest.json')
    assert all(file_hash(p) == digest for p, digest in manifest['files_sha256'].items())
    label_lock = read(ROOT / 'datasets/foundation-v1/test/label-lock.json')
    assert label_lock['labels_sha256'] == file_hash('datasets/foundation-v1/test/labels.locked.jsonl')
    inputs = {s: [TicketInput(**r) for r in lines(ROOT / f'datasets/foundation-v1/{s}/inputs.jsonl')] for s in ('dev', 'validation', 'test')}
    assert {s: len(rows) for s, rows in inputs.items()} == {'dev': 100, 'validation': 40, 'test': 60}
    all_inputs = sum(inputs.values(), [])
    assert len({r.ticket_sample_id for r in all_inputs}) == 200
    assert len({r.incident_group_id for r in all_inputs}) == 100
    overlaps = {}
    for a, b in [('dev', 'validation'), ('dev', 'test'), ('validation', 'test')]:
        for key in ('incident_group_id', 'family_id'):
            overlap = {getattr(r, key) for r in inputs[a]} & {getattr(r, key) for r in inputs[b]}
            assert not overlap
            overlaps[f'{a}:{b}:{key}'] = len(overlap)
    texts = {s: {normalized(r.title + ' ' + r.description) for r in rows} for s, rows in inputs.items()}
    assert not (texts['dev'] & texts['validation'] or texts['dev'] & texts['test'] or texts['validation'] & texts['test'])
    pilot = read(PROJECT / 'work/feasibility-20261017/dataset.json')
    pilot_text = {normalized(r['description']) for r in pilot}
    exact_pilot_overlap = [r.ticket_sample_id for r in all_inputs if normalized(r.description) in pilot_text]
    assert not exact_pilot_overlap
    near_pairs = []
    for a, b in [('dev', 'validation'), ('dev', 'test'), ('validation', 'test')]:
        for left in inputs[a]:
            l = set(normalized(left.title + ' ' + left.description).split())
            for right in inputs[b]:
                r = set(normalized(right.title + ' ' + right.description).split())
                similarity = len(l & r) / len(l | r)
                if similarity >= 0.65:
                    near_pairs.append({'left': left.ticket_sample_id, 'right': right.ticket_sample_id, 'token_jaccard': round(similarity, 4)})
    # Labels are opened for dev/validation only. Test labels were structurally checked during construction.
    label_rows = {}
    skill_ids = {s.code: s.id for s in taxonomy.skills}
    for split in ('dev', 'validation'):
        rows = [Annotation(**r) for r in lines(ROOT / f'datasets/foundation-v1/{split}/labels.jsonl')]
        label_rows[split] = {r.ticket_sample_id: r for r in rows}
        assert set(label_rows[split]) == {r.ticket_sample_id for r in inputs[split]}
        for item in inputs[split]:
            gold = label_rows[split][item.ticket_sample_id]
            assert gold.incident_group_id == item.incident_group_id
            assert all(skill_ids[s.code] == s.skill_id for s in gold.gold_required_skills)
            if item.impact and item.urgency_reported:
                expected = policy.priority_matrix[item.impact][item.urgency_reported]
                assert gold.gold_priority == expected
                assert (gold.due_at - item.created_at).total_seconds() / 60 == policy.resolution_sla_minutes[expected]
    refs = read(ROOT / 'configs/references-v1.json')['references']
    dev_inputs = {r.ticket_sample_id: r for r in inputs['dev']}
    for reference in refs:
        sample = dev_inputs[reference['ticket_sample_id']]
        gold = label_rows['dev'][sample.ticket_sample_id]
        assert reference['source_split'] == 'dev' and not gold.gold_review_reasons
        assert reference['category'] == gold.gold_category
        assert reference['title'] == sample.title and reference['description'] == sample.description
        assert not any(k in reference for k in ('solution', 'gold_required_skills', 'due_at'))
    assert len(refs) == 50 and set(Counter(r['category'] for r in refs).values()) == {10}
    cases = read(ROOT / 'datasets/scenarios-v1/scenarios.json')['cases']
    parsed = [DevelopmentScenario(**case) for case in cases]
    assert len(parsed) == 24 and len({c.scenario_id for c in parsed}) == 24
    assert {f'S-{i:02d}' for i in range(1, 13)} <= {code for c in parsed for code in c.covers}
    scenario_checks = []
    for case in parsed:
        snapshot, expected = case.snapshot, case.expected
        existing = {a.ticket_id: a.technician_id for a in snapshot.existing_assignments}
        assert all(existing.get(i) == j for i, j in expected.preserved_owners)
        pairs, capacities, slots = candidate_pairs(snapshot)
        kind = 'schema_and_expected_contract_only'
        if expected.stage == 'dispatch':
            kind = 'schema_plus_tiny_fixture_arithmetic'
            ids = [t.ticket_id for t in snapshot.tickets]
            options = [[None] + pairs[i] for i in ids]
            solutions = [dict((i, j) for i, j in zip(ids, choice) if j is not None) for choice in product(*options)]
            solutions = [s for s in solutions if feasible(snapshot, s, capacities, slots, pairs)]
            best_count = max(map(len, solutions), default=0)
            if expected.assigned_count is not None:
                assert best_count == expected.assigned_count, case.scenario_id
            if expected.assignments is not None:
                assert dict(expected.assignments) in solutions, case.scenario_id
            assert all(i not in assignment for assignment in solutions for i in expected.must_remain_unassigned if not pairs[i])
        scenario_checks.append({'scenario_id': case.scenario_id, 'check': kind, 'result': 'PASS',
                                'not_application_acceptance': True})
    before = read(OUT / 'before-hashes.json')
    changes = [p for p, old in before.items() if not (PROJECT / p).exists() or hashlib.sha256((PROJECT / p).read_bytes()).hexdigest() != old]
    plan_path = str(Path('research') / '10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md')
    assert set(changes) <= {plan_path}, changes
    retained = {}
    for task in ('P0-02', 'P0-03'):
        folder = ROOT / f'evidence/2026-11-05/{task}'
        verification = read(folder / 'verification.json')
        records = read(folder / verification['artifact_manifest'])
        selected = [r for r in records if ('requirements' in r['path'] or r['path'].endswith('package-lock.json') or
                        r['path'].startswith(('helpdesk/backend/app/', 'helpdesk/frontend/src/', 'helpdesk/tests/')))]
        mismatches = [r['path'] for r in selected if hashlib.sha256((PROJECT / r['path']).read_bytes()).hexdigest() != r['sha256']]
        assert not mismatches, (task, mismatches)
        retained[task] = {'historical_result': verification.get('status'), 'source_and_lock_files_checked': len(selected), 'mismatches': mismatches}
    encoder = read(ROOT / 'evidence/2026-11-05/P2-01-final/verification.json')
    selected = {p: h for p, h in encoder['files_sha256'].items() if ('backend\\app\\nlp' in p or 'test_nlp_encoder' in p)}
    assert all(hashlib.sha256((PROJECT / p).read_bytes()).hexdigest() == h for p, h in selected.items())
    retained['P2-01'] = {'historical_result': encoder['result'], 'files_checked': len(selected), 'encoder_rerun': False}
    retained['P0-01'] = {'inventory_present': (ROOT / 'docs/implementation/inventory.md').exists(), 'historical_result': read(ROOT / 'evidence/2026-11-04/P0-01/verification.json')['passed']}
    report = {'evidence_id': 'FOUNDATION-20261105-v1', 'checked_at': datetime.now(timezone.utc).isoformat(),
        'result': 'PASS', 'retained_done': retained, 'reference_changes_this_stage': changes,
        'dataset_samples': 200, 'incident_groups': 100, 'split_counts': manifest['split_counts'],
        'group_family_overlap': overlaps, 'normalized_exact_cross_split_overlap': 0, 'exact_pilot_description_overlap': len(exact_pilot_overlap),
        'near_duplicate_screen': {'method': 'token-set Jaccard >= 0.65 across splits', 'candidate_pairs': near_pairs,
                                'limit': 'lexical screen only; does not prove absence of all semantic similarity'},
        'reference_counts': dict(Counter(r['category'] for r in refs)),
        'holdout': {'label_hash_matches_lock': True, 'labels_opened_by_this_audit': False, 'predictions_or_metrics_computed': False},
        'scenario_checks': scenario_checks, 'all_S01_to_S12_covered': True,
        'not_run': ['environment installation/smoke', 'encoder/inference', 'reference embeddings or ranking', 'rule/gate', 'solver', 'API commands', 'DB writes or migration'],
        'preserved_sources_count': len([p for p in before if p.startswith('sources')]),
        'manifest_sha256': file_hash('datasets/foundation-v1/manifest.json')}
    (OUT / 'artifact-check.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'result': 'PASS', 'samples': 200, 'groups': 100, 'references': len(refs), 'scenario_count': len(cases),
                      'near_duplicate_candidates': len(near_pairs), 'retained_done': retained}, ensure_ascii=False))


if __name__ == '__main__':
    main()
