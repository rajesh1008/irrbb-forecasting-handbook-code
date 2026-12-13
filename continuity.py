"""H1 offline checks. Fixed synthetic review references. No publishing or real authentication."""
import csv, json, hashlib
from pathlib import Path
from itertools import product
from fractions import Fraction as F
from collections import defaultdict
from copy import deepcopy
import desk, mandate

def read(c):
    with open('evidence/'+c+'.csv',newline='') as f:
        return list(csv.DictReader(f))

def dependencies():
    p,t=desk.inputs()
    common={'P1':{k:p[k] for k in ('origin_at','entity_id','currency','balance_policy','snapshots','plan')},
            'D1':t,'zeroChange-v1':[p['curve_set'],p['baseline_id']],
            'parallel-v1':[p['scenario_set'],p['shocks_bp'],p['risk_months']]}
    return {c:{k:desk.digest(v) for k,v in {**common,m:[m,p['betas'][m]]}.items()}
            for c,m in [('C1','M1'),('C2','M2')]}

def contents(c):
    rows=read(c)
    for r in rows:
        for k in ('risk_horizon','base_gbp','shock_gbp','delta_gbp'):r[k]=int(r[k])
    return dict(cube=c,extract='X'+c[-1],workbook='W'+c[-1],rows=rows,commentary=list(map(desk.sentence,rows)))

def observations(c):
    pack=contents(c)
    return {role+'/'+view:desk.digest(desk.deliver(pack,view)) for role in desk.ROLES for view in ('chart','commentary')}

def snapshot():
    deps=dependencies()
    return {c:dict(deps=deps[c],pack=desk.digest(contents(c)),readers=observations(c)) for c in deps}

def reference():
    return json.loads(Path('fixtures/h1_reference.json').read_text())

def at(clock):
    return mandate.instant('2026-04-01T'+clock+'Z')

def review(case='recovered',events=(),clock='08:55',issued='08:25',old=None,
           chair=True,role='reporting controller',purpose='discussion',approved=True,links=None):
    p=mandate.packet()
    now=at(clock)
    p['check']=now.isoformat()
    p['permission'][1]=at(issued).isoformat()
    checks=mandate.audit(p)
    golden=reference()
    live=snapshot()
    if links is not None:
        for c in live: live[c]['deps']=links.get(c,{})
    failures={c:[] for c in live}
    common=[k for k,v in checks.items() if k!='response' and v['failures']]
    if now>at('08:55') or now<at('08:45'):common.append('outside decision window')
    if role!=p['owner'] or purpose!='discussion':common.append('outside mandate')
    for c in failures:
        failures[c].extend(common)
        if golden[c]!=live[c]:failures[c].append('reference mismatch')
    for label,known in events:
        if at(known)>now:continue
        unknown=all(label not in item['deps'] for item in golden.values())
        for c,item in golden.items():
            if unknown or label in item['deps']:failures[c].append('unresolved' if unknown else label)
    result=mandate.decide(p,case,mandate.bundle(case),job='failed' if case=='failed' else 'complete',
                         withdrawn=case=='correction')
    failures['C2'].extend(result['reasons'])
    if case=='correction':failures['C1'].append('correction scope unconfirmed')
    if old!=golden['C1']['readers']:failures['C1'].append('prior observations')
    if chair is not True or approved is not True:failures['C1'].append('prior authority')
    use=next((c for c in ['C2','C1'] if not failures[c]),None)
    note='H1 withheld. Reporting controller to update the secretary at 09.15 UTC.'
    if use:note=('Candidate M2' if use=='C2' else 'Restricted fallback M1')+' for discussion only'
    return dict(propose=use,notice=note,failures=failures,at=clock)
    
def pairs(left,right):
    expected=set(product(['2026-12-31','2027-03-31'],['6','12'],['down','up']))
    groups=defaultdict(list)
    outside=[]
    common=dict(plan='P1',origin_at='2026-03-31T18:00Z',entity_id='D1',currency='GBP',metric_id='NII',
        balance_policy='maintain',baseline_id='flat',curve_set='zeroChange-v1',scenario_set='parallel-v1')
    for i,rows in enumerate([left,right],1):
        for line,r in enumerate(rows,2):
            key=tuple(r.get(k) for k in ('projection_date','risk_horizon','scenario_id'))
            required=dict(common,cube_id='C'+str(i),model_id='M'+str(i))
            if key not in expected or any(r.get(k)!=v for k,v in required.items()):
                outside.append([i,line,r]);continue
            groups[key,i].append([line,r])
    ledger=[]
    for k in sorted(expected):
        a,b=groups[k,1],groups[k,2]
        item=dict(key=k,lines=[[n for n,r in side] for side in (a,b)])
        if len(a)==len(b)==1:
            x,y=a[0][1],b[0][1]
            if any(int(r['shock_gbp'])-int(r['base_gbp'])!=int(r['delta_gbp']) for r in [x,y]) or x['base_gbp']!=y['base_gbp']:
                item.update(issue='arithmetic or base')
            else:
                d=int(y['delta_gbp'])-int(x['delta_gbp'])
                item.update(change=d,investigate=abs(d)>=75000)
        else:item.update(issue='coverage')
        ledger.append(item)
    assert sum(len(v) for v in groups.values())+len(outside)==len(left)+len(right)
    return dict(rows=ledger,outside=outside,complete=not outside and all('change' in i for i in ledger))

def earnings(loans,deposits,cash=0):
    # GBP millions, teaching cash base 0%, reprices in full in alternative
    base=loans*50000-deposits*20000
    shock=loans*60000-deposits*25000+cash*10000
    return [base,shock,shock-base]

def room(delay,extra):
    gain=sum(F((100-(delay if m<3 else 0))*10000-80*(50+extra)*100,12) for m in range(12))
    assert gain==600000-2500*delay-8000*extra
    return [delay,extra,int(gain),gain<550000]

def run():
    a,b=read('C1'),read('C2')
    damaged=b[:-1]+[b[1]]
    old=observations('C1')
    late=[('P1','09:07')]
    first=review(events=late,old=old)
    log=[dict(event='decision',id='H1-A',time='08:55',decision=first,review_digest=desk.digest(reference())),
         dict(event='study deferred',id='H1-B',time='09:04',relates='H1-A'),
         dict(event='recall',id='H1-C',time='09:07',relates='H1-A',source='P1',uses=['H1-B']),
         dict(event='replacement proposed',id='H1-D',time='09:18',relates='H1-C',values=earnings(90,72))]
    for i,x in enumerate(log):x['previous']=desk.digest(log[i-1]) if i else None
    out=dict(warnings={k:review(events=[(k,'08:52')],old=old) for k in ('P1','M2','M1','zeroChange-v1','unknown')},
             boundary={t:review(events=[('P1',t)],old=old) for t in ('08:54','08:55','09:07')},
             delivery=review('stale',old=old),late=log,expired=review('stale',issued='08:24',old=old),
             coverage=pairs(a,b),both_missing=pairs(a[:-1],b[:-1]),duplicate=pairs(a,damaged),raw_damage=damaged,
             balances=[earnings(100,80),earnings(90,72),earnings(90,80),earnings(90,80,10)],
             grid=[room(i,j) for i,j in product(range(9),range(5))])
    desk.save('continuity.json',out)
    return out
if __name__=='__main__':print(run()['balances'])
