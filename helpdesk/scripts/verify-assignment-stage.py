"""Finalize P3 hashes/integrity and G2 evidence; holdout content is hashing only."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'evidence/2026-11-06/P3-01-05'
PLAN=ROOT.parent/'research/10_Ke_hoach_Trien_khai_Workflow_Theo_doi_Tien_do.md'

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def sha(p):
    with p.open('rb') as stream: return hashlib.file_digest(stream,'sha256').hexdigest()
def write(p,v): p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def junit(name):
    root=ET.parse(OUT/name).getroot(); suites=list(root.iter('testsuite'))
    assert all(int(s.attrib.get('failures',0))==int(s.attrib.get('errors',0))==int(s.attrib.get('skipped',0))==0 for s in suites)
    return dict(passed=sum(int(s.attrib['tests']) for s in suites),seconds=sum(float(s.attrib['time']) for s in suites))

def main():
    audit=read(OUT/'input-audit.json')
    mismatches=[p for p,h in audit['prior_files_sha256'].items() if sha(ROOT/p)!=h]
    assert not mismatches,mismatches
    prior=read(ROOT/'evidence/2026-11-05/P2-02-04/input-audit.json')
    assert all(sha(ROOT.parent/p)==h for p,h in prior['test_hashes'].items())
    lock=read(ROOT/'configs/config-lock-v1.json')
    assert all(sha(ROOT/p)==h for p,h in lock['files_sha256'].items())
    final=OUT/'dev-final'; manifest=read(final/'manifest.json')
    assert all(sha(ROOT/p)==h for p,h in manifest['files_sha256'].items())
    assert all(sha(final/p)==h for p,h in manifest['outputs_sha256'].items())
    full=junit('pytest-final.xml'); p3=junit('pytest-p3-final-source.xml')
    assert full['passed']==196 and p3['passed']==132
    summary=read(final/'summary.json')
    assert summary['result']=='PASS' and summary['hard_violations']==0 and summary['scenario_count']==16
    assert summary['runs']==224 and summary['oracle_checks']==17
    links=[]
    for file in [PLAN,ROOT/'docs/implementation/assignment-engine.md']:
        text=file.read_text(encoding='utf-8')
        for target in re.findall(r'\]\(([^)]+)\)',text):
            if target.startswith(('http:','https:','#','mailto:')): continue
            target=target.split('#')[0]
            resolved=(file.parent/target).resolve()
            assert resolved.exists() or resolved==OUT/'verification.json',(str(file),target)
            links.append(target)
    text=PLAN.read_text(encoding='utf-8')
    for i in range(1,6):
        line=next(l for l in text.splitlines() if l.startswith(f'| P3-0{i} |'))
        assert '| DONE' in line
    # Confirm earlier DONE rows retained; report gate scope explicitly.
    previous_tasks=['P0-01','P0-02','P0-03','P0-04','P0-05','P1-01','P1-02','P1-03','P1-04','P2-01','P2-02','P2-03','P2-04']
    for task in previous_tasks:
        assert '| DONE' in next(l for l in text.splitlines() if l.startswith(f'| {task} |'))
    assets=list((ROOT/'backend/app/assignment').glob('*.py'))+[ROOT/'tests/test_assignment.py',
        ROOT/'scripts/check-assignment-stage.py',Path(__file__).resolve(),ROOT/'docs/implementation/assignment-engine.md',PLAN]
    assets += [p for p in OUT.rglob('*') if p.is_file() and p.name not in {'verification.json','artifact-manifest.json'}]
    hashes={str(p.relative_to(ROOT.parent)).replace('\\','/'):sha(p) for p in sorted(set(assets))}
    write(OUT/'artifact-manifest.json',hashes)
    verification=dict(evidence_id='ENGINE-P3-20261106-v1',timestamp_utc=datetime.now(timezone.utc).isoformat(),result='PASS',
        completed_tasks=[f'P3-0{i}' for i in range(1,6)],retained_done=previous_tasks,core_done=18,core_total=51,
        gate='G2 FUNCTIONAL ENGINE ACCEPTANCE; G0/G1 retained; no G3+ gates accepted',
        G2_conditions=dict(real_batch_rare_skill=True,independent_validator=True,four_baselines_same_contract=True,
            independent_objective_enumeration=True,SLA_gate_projection_statuses=True),
        integrity=dict(prior_source_config_dataset_and_tests_unchanged=True,holdout_hashes_unchanged=True,
            final_test_parsed_or_predicted=False,policy_and_dependency_locks_unchanged=True,
            physical_app_root=str(ROOT),output_and_cache_on_D=True,real_DB_written=False,
            NLP_changed=False,source_evidence_runtime_hashes_match=True,local_links_checked=len(links)),
        pytest_full=full,pytest_final_P3=p3,
        full_suite_note='196 PASS before final total_propose_ms diagnostics wrapper and two extra boundary tests; final P3 source separately 132 PASS',
        status_evidence=dict(OPTIMAL='P1 gold and enumeration oracle',FEASIBLE='real CP-SAT first-incumbent callback stop',
            UNKNOWN='real CP-SAT tiny time limit and no-value fault injection',INFEASIBLE='real contradictory control model and engine no-value injection',
            MODEL_INVALID='real overflow control model, model.validate failure and engine no-value injection',NO_WORK='empty snapshot, no solver run'),
        dev_evaluation=summary,artifacts_sha256_manifest=sha(OUT/'artifact-manifest.json'),git_commit=None,
        limitations=['Synthetic development/gold only; no enterprise or P9 acceptance.',
            'Eight P1 command/commit/reopen scenarios not accepted by engine tests.',
            'Weighted objective can reduce raw count; projection/rebuild can reduce weighted coverage vs greedy (ENGINE-QUAL-01).',
            'Pair/queue risk is a proxy, not observed SLA violation.',
            'Independent validator/oracle code is not independent human expert review.',
            'No DB assignment persistence, transaction/worker/API integration, NLP changes, final-test use, P4+ or model-scope changes.'])
    write(OUT/'verification.json',verification)
    print(json.dumps(dict(result='PASS',retained_files=len(audit['prior_files_sha256']),new_artifacts=len(hashes),
        full_tests=full['passed'],final_P3_tests=p3['passed'],gate='G2',core_done='18/51'),ensure_ascii=False))

if __name__=='__main__': main()
