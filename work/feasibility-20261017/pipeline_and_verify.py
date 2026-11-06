import itertools,json,math,random,hashlib,statistics
from pathlib import Path
from collections import Counter,defaultdict
from ortools.sat.python import cp_model
from assignment_experiment import propose,metrics,tech,ticket,costs,eligible,capacity,slots,WEIGHT,Q,synthetic

ROOT=Path(__file__).resolve().parent
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def dump(name,obj):(ROOT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def exact_check(algorithm='OR_full'):
    checks=[]
    for seed in range(30):
        s=synthetic(seed,'normal');s['tickets']=s['tickets'][:4];s['techs']=s['techs'][:3]
        ti={i['id']:i for i in s['tickets']};tj={j['id']:j for j in s['techs']}
        choices=[[None]+[j['id'] for j in s['techs'] if eligible(i,j)] for i in s['tickets']]
        zmax=max([math.ceil(Q*(j['load']+capacity(j))/j['h']) for j in s['techs'] if j['available'] and j['h']>0],default=0)
        vmax=len(ti)*1000+2*zmax+2*sum(WEIGHT[i['p']] for i in ti.values())*1000;M=vmax+1
        def objective(a):
            loads={jid:j['load'] for jid,j in tj.items()};counts={jid:j['n'] for jid,j in tj.items()}
            for iid,jid in a.items():loads[jid]+=ti[iid]['d'];counts[jid]+=1
            if any(loads[jid]-j['load']>capacity(j) or counts[jid]-j['n']>slots(j) for jid,j in tj.items()):return None
            z=max([math.ceil(Q*loads[jid]/j['h']) for jid,j in tj.items() if j['available'] and j['h']>0],default=0)
            U=sum(WEIGHT[i['p']] for iid,i in ti.items() if iid not in a)
            V=sum(costs(ti[iid],tj[jid])[0]+2*WEIGHT[ti[iid]['p']]*costs(ti[iid],tj[jid])[1] for iid,jid in a.items())+2*z
            return M*U+V
        vals=[]
        for values in itertools.product(*choices):
            a={i['id']:j for i,j in zip(s['tickets'],values) if j is not None}
            val=objective(a)
            if val is not None and (algorithm!='OR_queue_deadline' or metrics(s,a)['projected_late_assigned']==0):vals.append(val)
        got=propose(s,algorithm)
        computed=objective(got['assignment']);expected=min(vals)
        assert computed==expected,(seed,computed,expected)
        checks.append(dict(seed=seed,enumerated_feasible=len(vals),expected=expected,actual=computed,status=got['solver_status']))
    # Explicit invalid/infeasible status examples, not normal assignment models.
    m=cp_model.CpModel();a=m.new_bool_var('a');m.add(a==0);m.add(a==1)
    solver=cp_model.CpSolver();status=solver.solve(m)
    assert status==cp_model.INFEASIBLE
    contradiction=solver.status_name(status)
    m=cp_model.CpModel();a=m.new_int_var(0,10,'a');m.add(10**18*a<=10)
    invalid_diagnostic=m.validate()
    assert invalid_diagnostic
    status=solver.solve(m);assert status==cp_model.MODEL_INVALID
    return dict(exhaustive_cases=len(checks),all_match=True,cases=checks,
        explicit_contradiction_status=contradiction,overflow_status=solver.status_name(status),overflow_diagnostic=invalid_diagnostic)

def resource_pool():
    categories=[['NET_BASIC','WIFI_VPN','DNS_CONNECTIVITY'],['PC_HARDWARE','PRINTER_SUPPORT'],['APP_SUPPORT','OS_SUPPORT'],['IDENTITY_ACCESS','PERMISSION_SUPPORT'],['EMAIL_SUPPORT','COLLAB_SUPPORT']]
    js=[]
    for idx,keys in enumerate(categories):
        js.append(tech(f'S{idx}',{k:4 for k in keys},240,0,0,4))
    # Flex technician overlaps three domains; every method receives the same profile.
    js.append(tech('FLEX',{'NET_BASIC':3,'PC_HARDWARE':3,'APP_SUPPORT':3},240,60,1,4))
    return js

def pipeline():
    data=read('dataset.json');test=[r for r in data if r['split']=='test'];gold={r['id']:r for r in test}
    preds=read('nlp_predictions.json');r=random.Random(20261017);r.shuffle(test)
    batches=[test[k:k+20] for k in range(0,len(test),20)];results=[];raw=[]
    for method in ['gold_input','max_reference','mean_top3','centroid']:
        lookup={p['id']:p for p in preds if p['method']==method}
        for algorithm in ['least_workload','skill_first','OR_full']:
            totals=Counter();timings=[]
            for batchid,batch in enumerate(batches):
                tickets=[]
                for row in batch:
                    passed=not row['gold_review'] if method=='gold_input' else lookup[row['id']]['auto_pass']
                    if not passed:continue
                    req=row['gold_skills'] if method=='gold_input' else lookup[row['id']]['skills']
                    tickets.append(ticket(row['id'],{s:3 for s in req},60,3,480))
                s=dict(id=f'{method}_{batchid}',tickets=tickets,techs=resource_pool())
                out=propose(s,algorithm);raw.append(dict(method=method,batch=batchid,**out));timings.append(out['total_ms'])
                totals['gate_passed']+=len(tickets);totals['assigned']+=out['assigned'];totals['hard_violations_inferred']+=out['hard_violations']
                js={j['id']:j for j in s['techs']}
                for iid,jid in out['assignment'].items():
                    row=gold[iid]
                    if row['gold_review']:totals['review_required_but_assigned']+=1
                    enough=bool(row['gold_skills']) and all(js[jid]['skills'].get(skill,0)>=3 for skill in row['gold_skills'])
                    if not enough:totals['gold_skill_violation']+=1
                    category_ok=method=='gold_input' or lookup[iid]['raw_category']==row['category']
                    skill_ok=method=='gold_input' or lookup[iid]['skills']==row['gold_skills']
                    if not row['gold_review'] and enough and category_ok and skill_ok:totals['correct_auto_assigned']+=1
            results.append(dict(method=method,algorithm=algorithm,total_input=60,gold_normal=50,gold_review=10,
                **{k:totals[k] for k in ['gate_passed','assigned','hard_violations_inferred','review_required_but_assigned','gold_skill_violation','correct_auto_assigned']},
                correct_auto_rate_all=totals['correct_auto_assigned']/60,mean_batch_ms=statistics.mean(timings)))
    dump('pipeline_outcomes.json',raw);dump('pipeline_results.json',results)
    return results

def main():
    verification=exact_check();dump('verification_results.json',verification)
    result=pipeline()
    # Evidence records existing-document hashes; existing files are never written.
    project=ROOT.parent.parent
    hashes={p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in sorted((project/'research').glob('*.md')) if not p.name.startswith('07_')}
    dump('existing_document_hashes.json',hashes)
    manifest=dict(dataset_version='pilot-synthetic-20261017-v1',source='author_created_synthetic',samples=150,
        split={'reference':50,'validation':40,'test':60},incident_groups=150,
        split_method='pre-authored separate lists; not random paraphrases of one seed; no exact text/group overlap',
        label_status='single-author prototype labels; no external adjudication; semantic template overlap may remain',
        test_status='exploratory pilot; now consumed, new independent holdout required before adopting a changed method',
        scripts={p.name:hashlib.file_digest(p.open('rb'),'sha256').hexdigest() for p in ROOT.glob('*.py')},
        source_files=hashes)
    dump('experiment_manifest.json',manifest)
    errors=[];byid={r['id']:r for r in read('dataset.json')}
    for p in read('nlp_predictions.json'):
        if p['gold_review'] and p['auto_pass'] or not p['gold_review'] and (p['raw_category']!=p['gold_category'] or p['skills']!=p['gold_skills']):
            errors.append(dict(text=byid[p['id']]['description'],**p))
    dump('nlp_errors.json',errors)
    print(json.dumps(dict(exhaustive_cases=verification['exhaustive_cases'],all_match=verification['all_match'],pipeline=result),indent=2))
if __name__=='__main__':main()
