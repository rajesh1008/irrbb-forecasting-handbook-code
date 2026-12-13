"""Enumerate a tiny synthetic timetable. Minute 0 = 08.49 UTC. No live actions."""
from itertools import product
from datetime import timedelta
from pathlib import Path
import json,mandate
TASKS=('treasury chart','treasury commentary','executive chart','executive commentary')
START=mandate.instant('2026-04-01T08:49Z')
def stamp(n):
    return (START+timedelta(minutes=n)).strftime('%H:%M')
def solve(staff,release=3,deadline=6):
    # Each worker maps to (available minute, allowed audiences).
    if any(type(x)!=int or x<0 for x in (release,deadline)):raise ValueError('clock')
    if any(type(t)!=int or t<0 or not set(roles)<={'treasury','executive'} for t,roles in staff.values()):
        raise ValueError('staff')
    choices=[[w for w,(_,roles) in staff.items() if task.split()[0] in roles] for task in TASKS]
    best=None;tested=0
    for assignment in product(*choices):
        tested+=1
        free={w:max(release,staff[w][0]) for w in staff}
        steps=[]
        for task,w in zip(TASKS,assignment):
            start=free[w];free[w]+=1
            steps.append(dict(task=task,who=w,start=stamp(start),end=stamp(start+1)))
        end=max(free[w] for w in assignment)+1
        if best is None or end<best['minutes']:
            best=dict(minutes=end,finish=stamp(end),steps=steps)
    if best is None:return dict(tested=0,feasible=False,reason='no authorised assignment')
    permission=mandate.packet()['permission']
    end=START+timedelta(minutes=best['minutes'])
    allowed=not mandate.inspect(permission,end,('H1',30))['failures']
    return dict(**best,tested=tested,permission=allowed,within=best['minutes']<=deadline,
                feasible=allowed and best['minutes']<=deadline)
def cases():
    t=(0,['treasury']);e=(0,['executive']);both=(0,['treasury','executive'])
    return {'two':dict(T=t,E=e),'absence':dict(T=t),'cover':dict(R=both),
            'late':dict(T=t,E=(4,['executive'])),'flex':dict(T=t,R=both)}
if __name__=='__main__':
    out={k:solve(v) for k,v in cases().items()}
    out['fast']=solve(cases()['cover'],release=1)
    Path('evidence/timing_review.json').write_text(json.dumps(out,indent=2))
    for k,v in out.items():print(k,v.get('finish'),v['feasible'],v['tested'])
