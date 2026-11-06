"""Finish this stage's evidence and check plan/link/protected-file consistency."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from foundation_common import ROOT, file_hash, write_artifact

PROJECT = ROOT.parent
OUT = ROOT / 'evidence/2026-11-05/P0-P1-foundation'
PLAN = PROJECT / 'research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md'


def main():
    config_files = ['taxonomy-v1.json', 'policy-v1.json', 'resources-v1.json', 'references-v1.json', 'contracts-v1.schema.json']
    write_artifact('configs/config-lock-v1.json', {'version': 'foundation-config-lock-v1',
        'source': 'P0-P1 synthetic initial configuration; thresholds and policy parameters not validated',
        'files_sha256': {f'configs/{name}': file_hash(f'configs/{name}') for name in config_files},
        'rubric_sha256': file_hash('docs/implementation/annotation-rubric.md')})
    before = json.loads((OUT / 'before-hashes.json').read_text(encoding='utf-8'))
    changed = [p for p, digest in before.items() if not (PROJECT / p).is_file() or hashlib.sha256((PROJECT / p).read_bytes()).hexdigest() != digest]
    assert set(changed) == {str(PLAN.relative_to(PROJECT))}, changed
    reference_now = {str(p.relative_to(PROJECT)) for folder in ('research', 'sources') for p in (PROJECT / folder).rglob('*') if p.is_file()}
    reference_before = {p for p in before if p.startswith(('research', 'sources'))}
    assert reference_now == reference_before
    plan = PLAN.read_text(encoding='utf-8')
    tasks = re.findall(r'^\| (P\d{1,2}-\d{2}) \|.*\| ([^|]*) \|$', plan, re.M)
    done = [task for task, status in tasks if status.startswith('DONE')]
    expected_done = ['P0-01', 'P0-02', 'P0-03', 'P0-04', 'P0-05', 'P1-01', 'P1-02', 'P1-03', 'P1-04', 'P2-01']
    assert len(tasks) == 51 and done == expected_done
    assert '10/51' in plan and 'G0 đã đạt' in plan
    assert all(not status.startswith('DONE') for task, status in tasks if task in ('P2-02', 'P2-03', 'P2-04'))
    log = (OUT / 'pytest.log').read_text(encoding='utf-8-sig')
    tests_passed = int(re.search(r'(\d+) passed', log).group(1))
    assert tests_passed == 28 and ' failed' not in log
    audit = json.loads((OUT / 'artifact-check.json').read_text(encoding='utf-8'))
    assert audit['result'] == 'PASS' and not audit['near_duplicate_screen']['candidate_pairs']
    docs = [PLAN, ROOT / 'docs/implementation/contracts.md', ROOT / 'docs/implementation/policy-seed.md',
            ROOT / 'docs/implementation/annotation-rubric.md', ROOT / 'datasets/foundation-v1/README.md', ROOT / 'datasets/scenarios-v1/README.md']
    missing = []
    count = 0
    for document in docs:
        for target in re.findall(r'\]\(([^)]+)\)', document.read_text(encoding='utf-8')):
            if '://' in target or target.startswith('#'):
                continue
            count += 1
            path = (document.parent / target.split('#')[0]).resolve()
            if not path.exists() and path != OUT / 'verification.json':
                missing.append({'document': str(document.relative_to(PROJECT)), 'target': target})
    assert not missing, missing
    files = set()
    for folder in ('backend/app/schemas', 'configs', 'datasets'):
        files.update(p for p in (ROOT / folder).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files.update(docs)
    for name in ('foundation_common.py', 'foundation_dataset_source.py', 'prepare-foundation-config.py',
                 'prepare-foundation-data.py', 'prepare-foundation-scenarios.py', 'verify-foundation.py', 'finalize-foundation-evidence.py'):
        files.add(ROOT / 'scripts' / name)
    files.add(ROOT / 'tests/test_foundation_contracts.py')
    files.update(p for p in OUT.iterdir() if p.is_file() and p.name not in ('verification.json', 'artifact-manifest.json'))
    records = [{'path': str(p.relative_to(PROJECT)), 'bytes': p.stat().st_size,
                'sha256': hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(files)]
    (OUT / 'artifact-manifest.json').write_text(json.dumps(records, ensure_ascii=False, indent=2), encoding='utf-8')
    verification = {'evidence_id': 'FOUNDATION-20261105-v1', 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'result': 'PASS', 'tasks_completed': ['P0-04', 'P0-05', 'P1-01', 'P1-02', 'P1-03', 'P1-04'],
        'retained_done': audit['retained_done'], 'core_task_count': 51, 'core_tasks_done': done,
        'gate': 'G0; no other gate accepted', 'pytest_passed': tests_passed,
        'checks': {'existing_source_locks_encoder_and_references_preserved_except_plan': True,
                   'group_split_reference_catalog_policy_and_fixture_checks': True,
                   'holdout_labels_hash_checked_not_opened_by_audit': True, 'no_NLP_solver_DB_or_environment_rerun': True,
                   'local_links_resolve': True},
        'changed_preexisting_files': changed, 'local_link_count': count,
        'artifact_manifest': 'artifact-manifest.json', 'artifact_manifest_sha256': hashlib.sha256((OUT / 'artifact-manifest.json').read_bytes()).hexdigest(),
        'artifact_count': len(records), 'git_commit': None,
        'limits': ['Synthetic single-annotator prototype labels; no independent expert review or enterprise representativeness.',
                   'Test was authored/structurally validated during P1 then hash-locked; not a blind human study.',
                   'Leakage checks are family/group/exact-text and lexical screening, not proof of all semantic independence.',
                   'Scenario expected outcomes and tiny arithmetic checks are not production solver/API/DB acceptance.',
                   'P2-02..04, P3 and later implementation not started in this stage; G1 not accepted.',
                   'Historical evidence remains historical: no claim DB was re-inspected or encoder re-benchmarked now.'],
        'next': 'P2-02 -> P2-03 -> P2-04 in the NLP stage; keep holdout locked'}
    (OUT / 'verification.json').write_text(json.dumps(verification, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({'result': 'PASS', 'done': len(done), 'tests': tests_passed, 'artifacts': len(records), 'links': count, 'gate': 'G0'}))


if __name__ == '__main__':
    main()
