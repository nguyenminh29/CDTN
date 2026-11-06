import json,copy
from pathlib import Path
from assignment_experiment import propose,ticket,tech
ROOT=Path(__file__).resolve().parent
def main():
    s=dict(id='multi_skill',tickets=[ticket('T',{'NET_BASIC':3,'WIFI_VPN':4})],techs=[tech('A',{'NET_BASIC':5,'WIFI_VPN':3}),tech('B',{'NET_BASIC':3,'WIFI_VPN':4})])
    out=propose(s,'OR_full');assert out['assignment']=={'T':'B'}
    checks=[dict(case='all_mandatory_minimum_levels',passed=True,assignment=out['assignment'])]
    no=copy.deepcopy(s);no['techs'][1]['h']=0;out=propose(no,'OR_full');assert not out['assignment']
    checks.append(dict(case='zero_capacity',passed=True,status=out['solver_status']))
    for key,mutator in [('negative_duration',lambda x:x['tickets'][0].update(d=-1)),('empty_requirements',lambda x:x['tickets'][0].update(req={})),('duplicate_id',lambda x:x['tickets'].append(copy.deepcopy(x['tickets'][0])))]:
        bad=copy.deepcopy(s);mutator(bad)
        try:propose(bad,'OR_full');raise AssertionError(key)
        except ValueError as exc:checks.append(dict(case=key,passed=True,error=str(exc)))
    (ROOT/'edge_verification_results.json').write_text(json.dumps(checks,indent=2),encoding='utf-8')
    print(json.dumps(checks))
if __name__=='__main__':main()
