"""B1 synthetic response to H1. Exact integer GBP for whole GBP365,000 blocks."""
from pathlib import Path
import json,csv
import calendar12 as c
import exposure13 as h
from datetime import date
D=c.D
d=c.load()
idx=c.check(d,c.make(d,'original','R1'),'original','R1')
starts=[c.add_months(D('2028-01-01'),i) for i in range(13)]
apr=starts[3]
unit=365000
def cell(a=apr,bp=100,n=4,liquid=0,leave=None,back=None,quote=500,protected=(),trace=None):
    if any(type(v)!=int for v in (n,liquid,quote)) or not 0<=liquid<=n<=20:raise ValueError('amount')
    z=h.compare(d,idx,a,bp=bp,protected=protected)
    end=z['excluded_end']
    leave=c.add_months(a,6) if leave is None else leave
    if type(leave)!=date or leave<a or (back is not None and (type(back)!=date or back<=leave)):raise ValueError('dates')
    # Locate the first open savings fixing independently of the H1 loop.
    eligible=[D(t) for t in d['resets']['savings'] if D(t)>=a and ('savings',t) not in z['protected']]
    save=lost=cost=count=0
    for t in c.days(a,end):
        active=leave<=t and (back is None or t<back)
        out=n if active else 0
        use=liquid if active else 0
        new=out-use
        cash,rc,_=idx['cash',t];dep,rs,_=idx['savings',t]
        rs+=bp//2 if eligible and t>=min(eligible) else 0
        rc+=bp
        if use*unit>cash or out*unit>dep:raise ValueError('unfunded')
        amounts=[idx[k,t][0] for k in c.names]
        amounts[2]-=unit*use;amounts[3]-=unit*out
        if sum(amounts[:3])!=sum(amounts[3:])+new*unit:raise ValueError('imbalance')
        s,l,q=out*rs,use*rc,new*quote
        if any(x%10 for x in (s,l,q)):raise ValueError('fractional pounds outside fixture')
        save+=s//10;lost+=l//10;cost+=q//10;count+=int(out>0)
        if trace is not None:trace.append([t,*amounts,new*unit,s//10,l//10,q//10])
    gross=z['changed']+[cost];gross[2]-=lost;gross[3]-=save
    level=sum(gross[:3])-sum(gross[3:])
    extra=level-z['changed_net']
    if extra!=save-lost-cost:raise ValueError('bridge')
    return dict(**z,entity=d['entity'],cut=d['tickets']['original'][1],unit='GBP',basis=d['basis'],model='B1',leave=leave,back=back,blocks=n,liquid=liquid,quote=quote,days=count,saved=save,lost=lost,cost=cost,response_gross=gross,level=level,increment=extra,combined=level-z['base_net'])
def grid():
    return [cell(a,b,n=4 if b==100 else 0) for a in starts for b in (-100,0,100)]
def canon(v):return json.dumps(v,default=str,sort_keys=True,allow_nan=False)
def accept(rows):
    expected={(str(x['start']),x['basis_points']):canon(x) for x in grid()}
    for row in rows:
        if canon(row)!=expected.pop((str(row['start']),row['basis_points']),None):raise ValueError('unknown, duplicate or mismatched cell')
    if expected:raise ValueError('missing')
    return len(rows)
def run():
    rows=grid();accept(rows)
    trace=[];cell(trace=trace)
    with open('evidence/departure13.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['day',*c.names,'replacement','saving','lost','cost']);w.writerows(trace)
    cases=dict(mixed=cell(liquid=2),cash=cell(liquid=4),forced=cell(bp=0,quote=350),returned=cell(back=D('2029-01-01')),protected=cell(protected=[('mortgage','2028-07-01')]),large=cell(n=13),late=cell(leave=D('2029-04-01')))
    Path('evidence/lattice13.json').write_text(json.dumps(dict(rows=rows,variants=cases),indent=2,default=str)+'\n')
    for v in rows[2::3]+list(cases.values()):print(*(v[k] for k in 'start base_net delta days saved lost cost increment combined level'.split()))
if __name__=='__main__':run()
