import copy,json,math,random,time,statistics
from pathlib import Path
from collections import defaultdict,Counter
from ortools.sat.python import cp_model
ROOT=Path(__file__).resolve().parent
WEIGHT={2:9,3:3,4:1};Q=1000
SKILLS=['NET_BASIC','WIFI_VPN','DNS_CONNECTIVITY','PC_HARDWARE','PRINTER_SUPPORT','APP_SUPPORT','OS_SUPPORT','IDENTITY_ACCESS','PERMISSION_SUPPORT','EMAIL_SUPPORT','COLLAB_SUPPORT']
ALGORITHMS=['random','round_robin','least_workload','skill_first','OR_coverage_skill','OR_load','OR_full','OR_lex_priority']

def tech(id,skills,h=240,load=0,n=0,limit=4,available=True):
    return dict(id=id,skills=skills,h=h,load=load,n=n,limit=limit,available=available)
def ticket(id,req,d=60,p=3,due=480):return dict(id=id,req=req,d=d,p=p,due=due)
def capacity(j):return max(0,j['h']-j['load'])
def slots(j):return max(0,j['limit']-j['n'])
def eligible(i,j):
    return j['available'] and all(j['skills'].get(k,0)>=v for k,v in i['req'].items()) and bool(i['req']) and capacity(j)>=i['d'] and slots(j)>0
def costs(i,j):
    fit=sum(j['skills'].get(k,0)/5 for k in i['req'])/len(i['req'])
    skill=round(1000*(1-fit))
    risk=min(1000,round(1000*max(0,j['load']+i['d']-min(i['due'],j['h']))/240))
    return skill,risk

def metrics(s,assignment,actual_factor=1):
    ti={i['id']:i for i in s['tickets']};tj={j['id']:j for j in s['techs']}
    loads={k:j['load'] for k,j in tj.items()};counts={k:j['n'] for k,j in tj.items()};errors=[]
    # Independent validation: no calls to eligibility/filter helper.
    for iid,jid in assignment.items():
        if iid not in ti or jid not in tj:errors.append('UNKNOWN_ID');continue
        i,j=ti[iid],tj[jid]
        if not j['available']:errors.append('UNAVAILABLE')
        if not i['req'] or any(j['skills'].get(k,0)<v for k,v in i['req'].items()):errors.append('SKILL')
        loads[jid]+=i['d'];counts[jid]+=1
    for jid,j in tj.items():
        # Existing overload is allowed, additional reservation is not.
        if loads[jid]-j['load']>max(0,j['h']-j['load']):errors.append('MINUTES')
        if counts[jid]-j['n']>max(0,j['limit']-j['n']):errors.append('SLOTS')
    util=[loads[j['id']]/j['h'] for j in s['techs'] if j['available'] and j['h']>0]
    lateness={};guarded={};skillvals=[]
    for j in s['techs']:
        queue=sorted([ti[iid] for iid,jid in assignment.items() if jid==j['id']],key=lambda i:(i['p'],i['due'],i['id']))
        clock=j['load']*actual_factor
        guarded_clock=j['load']*actual_factor
        for i in queue:
            clock+=i['d']*actual_factor
            lateness[i['id']]=max(0,clock-i['due'])
            if guarded_clock+i['d']*actual_factor<=i['due']:
                guarded[i['id']]=j['id'];guarded_clock+=i['d']*actual_factor
            skillvals.append(1-costs(i,j)[0]/1000)
    totalp=sum(WEIGHT[i['p']] for i in s['tickets'])
    return dict(n=len(ti),assigned=len(assignment),assigned_rate=len(assignment)/len(ti) if ti else None,
        weighted_coverage=sum(WEIGHT[ti[iid]['p']] for iid in assignment)/totalp if totalp else None,
        hard_violations=len(errors),violation_reasons=errors,max_util=max(util,default=0),
        std_util=statistics.pstdev(util) if util else 0,mean_skill_fit=statistics.mean(skillvals) if skillvals else None,
        projected_late_assigned=sum(v>0 for v in lateness.values()),projected_late_minutes=sum(lateness.values()),
        guarded_assigned=len(guarded),guarded_review=len(assignment)-len(guarded),
        guarded_weighted_coverage=sum(WEIGHT[ti[iid]['p']] for iid in guarded)/totalp if totalp else None)

def propose(s,algorithm,seed=0,time_limit=2):
    start=time.perf_counter()
    if len({i['id'] for i in s['tickets']})!=len(s['tickets']):raise ValueError('DUPLICATE_TICKET')
    if len({j['id'] for j in s['techs']})!=len(s['techs']):raise ValueError('DUPLICATE_TECHNICIAN')
    for i in s['tickets']:
        if not isinstance(i['d'],int) or i['d']<=0:raise ValueError('INVALID_DURATION')
        if i['p'] not in WEIGHT or not i['req']:raise ValueError('INVALID_TICKET_POLICY')
        if any(not 1<=level<=5 for level in i['req'].values()):raise ValueError('INVALID_REQUIRED_LEVEL')
    for j in s['techs']:
        if any(j[k]<0 for k in ['h','load','n','limit']):raise ValueError('INVALID_RESOURCE')
    ti={i['id']:i for i in s['tickets']};tj={j['id']:j for j in s['techs']};assignment={}
    if not algorithm.startswith('OR_'):
        state=copy.deepcopy(s['techs']);rng=random.Random(seed);cursor=0
        for i in sorted(s['tickets'],key=lambda i:(i['p'],i['due'],i['id'])):
            candidates=[j for j in state if eligible(i,j)]
            if not candidates:continue
            if algorithm=='random':chosen=rng.choice(candidates)
            elif algorithm=='least_workload':chosen=min(candidates,key=lambda j:(j['load'],j['load']/j['h'],j['id']))
            elif algorithm=='skill_first':chosen=min(candidates,key=lambda j:(costs(i,j)[0],j['load'],j['id']))
            else:
                ordered=state[cursor:]+state[:cursor]
                chosen=next(j for j in ordered if eligible(i,j));cursor=(state.index(chosen)+1)%len(state)
            assignment[i['id']]=chosen['id'];chosen['load']+=i['d'];chosen['n']+=1
        result=dict(assignment=assignment,solver_status='NOT_APPLICABLE',solve_ms=0)
    else:
        model=cp_model.CpModel();pairs=sorted({(i['id'],j['id']) for i in s['tickets'] for j in s['techs'] if eligible(i,j)})
        x={key:model.new_bool_var('x_'+str(key)) for key in pairs}
        u={iid:model.new_bool_var('u_'+iid) for iid in ti}
        for iid in ti:model.add(sum(var for (a,b),var in x.items() if a==iid)+u[iid]==1)
        for jid,j in tj.items():
            model.add(sum(ti[iid]['d']*var for (iid,b),var in x.items() if b==jid)<=capacity(j))
            model.add(sum(var for (a,b),var in x.items() if b==jid)<=slots(j))
        if algorithm=='OR_queue_deadline':
            ordered=sorted(s['tickets'],key=lambda i:(i['p'],i['due'],i['id']))
            for jid,j in tj.items():
                prefix=[]
                for i in ordered:
                    if (i['id'],jid) not in x:continue
                    prefix.append(i['d']*x[i['id'],jid])
                    model.add(j['load']+sum(prefix)<=min(i['due'],j['h'])).only_enforce_if(x[i['id'],jid])
        ratiojs=[j for j in s['techs'] if j['available'] and j['h']>0]
        zmax=max([math.ceil(Q*(j['load']+capacity(j))/j['h']) for j in ratiojs],default=0)
        z=model.new_int_var(0,zmax,'max_ratio')
        for j in ratiojs:
            model.add(Q*(j['load']+sum(ti[iid]['d']*var for (iid,b),var in x.items() if b==j['id']))<=j['h']*z)
        alpha,beta,gamma=(1,0,0) if algorithm=='OR_coverage_skill' else ((1,2,0) if algorithm=='OR_load' else (1,2,2))
        U=sum(WEIGHT[ti[iid]['p']]*var for iid,var in u.items())
        V=alpha*sum(costs(ti[iid],tj[jid])[0]*var for (iid,jid),var in x.items())+beta*z+gamma*sum(WEIGHT[ti[iid]['p']]*costs(ti[iid],tj[jid])[1]*var for (iid,jid),var in x.items())
        vmax=alpha*len(ti)*1000+beta*zmax+gamma*sum(WEIGHT[i['p']] for i in ti.values())*1000
        solver=cp_model.CpSolver();solver.parameters.num_search_workers=1;solver.parameters.random_seed=seed
        solvetime=0.;stage_status=[]
        if algorithm=='OR_lex_priority':
            objectives=[sum(u[iid] for iid,i in ti.items() if i['p']==p) for p in (2,3,4)]+[V]
        else:objectives=[(vmax+1)*U+V]
        for expr in objectives:
            model.minimize(expr);solver.parameters.max_time_in_seconds=0 if time_limit==0 else max(.001,time_limit-solvetime)
            t=time.perf_counter();status=solver.solve(model);solvetime+=time.perf_counter()-t
            stage_status.append(solver.status_name(status))
            if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):break
            if status!=cp_model.OPTIMAL:break
            if algorithm=='OR_lex_priority':model.add(expr==round(solver.objective_value))
        if status in (cp_model.OPTIMAL,cp_model.FEASIBLE):
            assignment={iid:jid for (iid,jid),var in x.items() if solver.value(var)}
        result=dict(assignment=assignment,solver_status=solver.status_name(status),stage_status=stage_status,
            solve_ms=solvetime*1000,objective=solver.objective_value if assignment or status in (cp_model.OPTIMAL,cp_model.FEASIBLE) else None,
            best_bound=solver.best_objective_bound,objective_M=vmax+1,variables=len(x)+len(u)+1)
    result.update(metrics(s,result['assignment']));result['algorithm']=algorithm;result['seed']=seed
    result['total_ms']=(time.perf_counter()-start)*1000
    assert result['hard_violations']==0,(s['id'],result)
    return result

def controlled():
    return [
        dict(id='scarce_skill',tickets=[ticket('T1',{'NET_BASIC':3}),ticket('T2',{'PC_HARDWARE':3})],techs=[tech('A',{'NET_BASIC':5,'PC_HARDWARE':5},60),tech('B',{'NET_BASIC':3},60)]),
        dict(id='balance',tickets=[ticket('T1',{'NET_BASIC':3})],techs=[tech('A',{'NET_BASIC':4},120,60,1),tech('B',{'NET_BASIC':4},120)]),
        dict(id='weighted_not_strict_priority',tickets=[ticket('H',{'NET_BASIC':3},100,2)]+[ticket(f'L{k:02}',{'NET_BASIC':3},10,4) for k in range(10)],techs=[tech('A',{'NET_BASIC':4},100,limit=11)]),
        dict(id='batch_sla_proxy_blindspot',tickets=[ticket('T1',{'NET_BASIC':3},60,3,90),ticket('T2',{'NET_BASIC':3},60,3,90)],techs=[tech('A',{'NET_BASIC':4},120)]),
        dict(id='no_skill',tickets=[ticket('T1',{'PRINTER_SUPPORT':3}),ticket('T2',{'NET_BASIC':3})],techs=[tech('A',{'NET_BASIC':4},120)]),
        dict(id='existing_overload',tickets=[ticket('T1',{'NET_BASIC':3})],techs=[tech('A',{'NET_BASIC':5},60,90,2),tech('B',{'NET_BASIC':3},120)]),
        dict(id='unavailable',tickets=[ticket('T1',{'NET_BASIC':3})],techs=[tech('A',{'NET_BASIC':5},120,available=False),tech('B',{'NET_BASIC':3},120)]),
        dict(id='slots',tickets=[ticket('T1',{'NET_BASIC':3}),ticket('T2',{'NET_BASIC':3})],techs=[tech('A',{'NET_BASIC':5},240,0,3,4)]),
        dict(id='risk_changes_choice',tickets=[ticket('T1',{'NET_BASIC':3},60,2,80)],techs=[tech('A',{'NET_BASIC':5},240,90,1),tech('B',{'NET_BASIC':3},120)])]

def synthetic(seed,regime):
    r=random.Random(seed);n={'normal':10,'scarce':16,'overloaded':20}[regime];nt=8
    js=[]
    for j in range(nt):
        keys=r.sample(SKILLS,r.randint(3,7));levels={k:r.choice([3,4,5]) for k in keys}
        if regime=='scarce' and j>0:levels.pop('PRINTER_SUPPORT',None)
        h=r.choice([180,240,300]);load=r.choice([0,30,60,90,120])
        js.append(tech(f'J{j}',levels,h,load,r.choice([0,1,2]),r.choice([4,5,6]),r.random()>.12))
    ts=[]
    for i in range(n):
        k='PRINTER_SUPPORT' if regime=='scarce' and i%4==0 else r.choice(SKILLS)
        ts.append(ticket(f'T{i:02}',{k:3},r.choice([30,45,60,90,120]),r.choice([2,3,3,4]),r.choice([90,180,240,480,1440])))
    return dict(id=f'{regime}_{seed}',regime=regime,seed=seed,tickets=ts,techs=js)

def run():
    snapshots=controlled()+[synthetic(20261017+k,regime) for regime in ['normal','scarce','overloaded'] for k in range(20)]
    outcomes=[]
    for pos,s in enumerate(snapshots):
        for algo in ALGORITHMS:
            for seed in (range(10) if algo=='random' else [0]):
                out=propose(s,algo,seed);out['snapshot_id']=s['id'];out['regime']=s.get('regime','controlled');outcomes.append(out)
        if pos%10==0:print('Engine snapshots',pos+1,'/',len(snapshots),flush=True)
    fields=['assigned_rate','weighted_coverage','max_util','std_util','mean_skill_fit','projected_late_assigned','guarded_assigned','guarded_weighted_coverage','total_ms','solve_ms']
    summary=[]
    for regime in ['normal','scarce','overloaded']:
        for algo in ALGORITHMS:
            subset=[o for o in outcomes if o['regime']==regime and o['algorithm']==algo]
            item=dict(regime=regime,algorithm=algo,runs=len(subset),hard_violations=sum(o['hard_violations'] for o in subset),statuses=dict(Counter(o['solver_status'] for o in subset)))
            for field in fields:
                values=[o[field] for o in subset if o[field] is not None]
                item[field]=statistics.mean(values) if values else None
            times=sorted(o['total_ms'] for o in subset);item['p95_total_ms']=times[math.ceil(.95*len(times))-1]
            summary.append(item)
    checks={}
    for sid in ['scarce_skill','weighted_not_strict_priority','batch_sla_proxy_blindspot']:
        checks[sid]=[o for o in outcomes if o['snapshot_id']==sid and o['algorithm'] in ['skill_first','OR_full','OR_lex_priority']]
    probe=propose(controlled()[0],'OR_full',time_limit=0)
    checks['time_limit_zero']=probe
    # Duration uncertainty uses a separate projection; it is not a new solver run.
    uncertainty=[]
    for s in snapshots[9:]:
        o=next(o for o in outcomes if o['snapshot_id']==s['id'] and o['algorithm']=='OR_full')
        for factor in [.75,1,1.25,1.5]:
            m=metrics(s,o['assignment'],factor)
            uncertainty.append(dict(snapshot_id=s['id'],regime=s['regime'],actual_duration_factor=factor,projected_late=m['projected_late_assigned']))
    result=dict(snapshots=len(snapshots),random_seeds_per_snapshot=10,summary=summary,checks=checks,total_runs=len(outcomes),hard_violations=sum(o['hard_violations'] for o in outcomes))
    for name,data in [('assignment_snapshots.json',snapshots),('assignment_outcomes.json',outcomes),('assignment_results.json',result),('duration_sensitivity.json',uncertainty)]:
        (ROOT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':run()
