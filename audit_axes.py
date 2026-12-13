"""Investigation 1. Challenge C2 using a separate signed paper specification."""
import csv,json,itertools
from pathlib import Path
from fractions import Fraction as F
DATES=('2026-12-31','2027-03-31')
H=(6,12)
MOVES=('down','up')
KEYS=list(itertools.product(DATES,H,MOVES))
BASIS=dict(plan='P1',origin_at='2026-03-31T18:00Z',entity_id='D1',currency='GBP',metric_id='NII',
    cube_id='C2',model_id='M2',balance_policy='maintain',curve_set='zeroChange-v1',scenario_set='parallel-v1',baseline_id='flat')
def paper(key):
    day,h,sc=key
    size={DATES[0]:100,DATES[1]:120}[day]
    base=F(size*34000*h,12)
    delta=F(size*{'down':-6000,'up':6000}[sc]*h,12)
    if base.denominator!=1 or delta.denominator!=1:raise ValueError('rounding undefined')
    return (int(base),int(base+delta),int(delta))
def load():
    with open('evidence/C2.csv',newline='') as f:
        rows=list(csv.DictReader(f))
    for r in rows:
        for field in ('risk_horizon','base_gbp','shock_gbp','delta_gbp'):r[field]=int(r[field])
    return rows
def coord(r):return (r['projection_date'],r['risk_horizon'],r['scenario_id'])
def values(r):return (r['base_gbp'],r['shock_gbp'],r['delta_gbp'])
def transpose(rows):
    return [dict(r,projection_date=DATES[H.index(r['risk_horizon'])],risk_horizon=H[DATES.index(r['projection_date'])]) for r in rows]
def audit(rows):
    seen=set();faults=[]
    for r in rows:
        if any(r.get(k)!=v for k,v in BASIS.items()):raise ValueError('basis')
        k=coord(r)
        if k in seen or k not in KEYS or type(k[1])!=int:raise ValueError('coordinate')
        seen.add(k)
        a,b,c=values(r)
        if any(type(x)!=int for x in (a,b,c)) or b-a!=c:raise ValueError('arithmetic')
        if values(r)!=paper(k):faults.append(dict(key=k,expected=paper(k),received=values(r)))
    if seen!=set(KEYS):raise ValueError('coverage')
    return faults
def restore(source):
    if audit(source):raise ValueError('source failed')
    indexed={coord(x):x for x in source}
    return [dict(indexed[k]) for k in KEYS]
def signatures(rows):
    return sorted([*coord(x),x['delta_gbp']] for x in rows)
def run():
    clean=load()
    bad=transpose(clean)
    prev=json.loads(Path('evidence/axes.json').read_text())
    assert signatures(clean)==prev['correct'] and signatures(bad)==prev['transposed']
    faults=audit(bad)
    fixed=restore(clean[::-1])
    assert not audit(fixed) and len(faults)==4
    hits={}
    for n in range(1,9):
        samples=list(itertools.combinations(bad,n))
        hits[n]=[sum(any(values(r)!=paper(coord(r)) for r in batch) for batch in samples),len(samples)]
    out=dict(source=clean,candidate=bad,exceptions=faults,repaired=fixed,detection=hits)
    for name,rows in [('original',clean),('transposed',bad),('rebuilt',fixed)]:
        loss=-next(r['delta_gbp'] for r in rows if coord(r)==(DATES[0],12,'down'))
        out[name+'_review']=dict(loss=loss,investigate=loss>500000,eligible_for_review=not audit(rows))
    Path('evidence/axes_audit.json').write_text(json.dumps(out,indent=2))
    print(hits,out['original_review'],out['transposed_review'])
if __name__=='__main__':run()
