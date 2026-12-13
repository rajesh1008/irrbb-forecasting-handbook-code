"""Synthetic U15. Explicit first-release and latest policies, whole pounds."""
from pathlib import Path
from fractions import Fraction as F
from itertools import product
from collections import Counter
from datetime import date,timedelta
import json,csv
import exposure13
D=date.fromisoformat
def load():return json.loads(Path('fixtures/bands15.json').read_text())
def savings(bp,days=90,blocks=20):
    if any(type(x)!=int for x in (bp,days,blocks)) or not(0<=bp<=100 and 0<=days<=90 and 0<=blocks<=20):raise ValueError('outside stress grid')
    return 63900-F(bp*days*blocks,10)
def bootstrap():
    return Counter(sum(x)//4 for x in product([20,40,60,80],repeat=4))
def score(lo,hi,y):
    if any(type(x)!=int for x in (lo,hi,y)) or lo>hi:raise ValueError('invalid bounds or outcome')
    below=max(lo-y,0);above=max(y-hi,0)
    return dict(inside=int(below+above==0),below=below,above=above,width=hi-lo,score=hi-lo+10*(below+above))
def assess(d,cut,radius=2000,policy='first'):
    if type(cut)!=date or type(radius)!=int or radius<0 or policy not in ('first','latest'):raise ValueError('request')
    if (d['entity'],d['currency'],d['target'],d['lead'],d['issued_cut'],d['available'],d['nominal'])!=('Quay','GBP','monthly accrued NII','next calendar month','17:00 UTC','12:00 UTC',80):raise ValueError('scope')
    expected={f'2028-{i:02}' for i in range(1,13)}
    cards={r['month']:r for r in d['cards']}
    if set(cards)!=expected or len(d['cards'])!=12:raise ValueError('roster')
    events={k:{} for k in cards}
    for r in d['releases']:
        k=r['month'];v=r['version']
        if k not in cards or type(v)!=int or v in events[k] or type(r['value'])!=int:raise ValueError('event')
        if D(r['release']).strftime('%Y-%m')<=k:raise ValueError('premature')
        events[k][v]=r
    out=[]
    for k in sorted(cards):
        card=cards[k];c=card['centre'];issued=D(card['issued'])
        if type(c)!=int or issued!=D(k+'-01')-timedelta(days=1):raise ValueError('issue')
        if issued>cut:continue
        ev=events[k]
        if sorted(ev)!=list(range(1,len(ev)+1)) or any(D(ev[i]['release'])<=D(ev[i-1]['release']) for i in range(2,len(ev)+1)):raise ValueError('version order')
        known=[ev[i] for i in sorted(ev) if D(ev[i]['release'])<=cut]
        row=dict(month=k,cut=str(cut),issued=str(issued),policy=policy,centre=c,lo=c-radius,hi=c+radius,status='pending')
        if known:
            y=known[0 if policy=='first' else -1]
            row.update(**{j:y[j] for j in ('release','version','value')},status='scored',**score(c-radius,c+radius,y['value']))
        out.append(row)
    q=[r for r in out if r['status']=='scored'];n=len(q)
    sums={key:sum(r[key] for r in q) for key in ('inside','below','above','width','score')}
    return dict(rows=out,n=n,pending=len(out)-n,sums=sums,coverage=F(sums['inside'],n) if n else None,mean_score=F(sums['score'],n) if n else None)
def run():
    z=exposure13.run()['rolling'][3]
    assert z['delta']==savings(50) and sum(z['gross_change'][:3])==63900
    d=load();cases={}
    for day in ['2028-12-31','2029-01-05','2029-01-12','2029-01-20']:
        for policy in ['first','latest']:
            for radius in (2000,2500,3000):
                cases[f'{day}/{policy}/{radius}']=assess(d,D(day),radius,policy)
    Path('evidence/bands15.json').write_text(json.dumps(dict(cases=cases,bootstrap=sorted(bootstrap().items()),rates=[(b,t,savings(b,t)) for b in (25,50,75) for t in (90,59,0)]),default=str,indent=2)+'\n')
    a=cases['2029-01-20/first/2000']['rows']
    with open('evidence/quay15.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(a[0]));w.writeheader();w.writerows(a)
    print(sorted(bootstrap().items()))
    for k,v in cases.items():
        if 'latest' in k and '01-20' not in k:continue
        print(k,v['coverage'],v['sums'])
if __name__=='__main__':run()
