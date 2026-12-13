"""H1. Projected earnings before and after the first eligible observation."""
import calendar12 as c
from pathlib import Path
import json

def compare(d,idx,a,shock_start=None,bp=100,protected=()):
    if d!=c.load():raise ValueError('use the frozen teaching register')
    expected=c.make(d,'original','R1')
    if len(idx)!=len(expected) or any(idx.get((k,t))!=(p,r,g) for _,_,k,t,p,r,g in expected):
        raise ValueError('base does not reproduce R1')
    valid={(k,t) for k,dates in d['resets'].items() for t in dates}
    protected=list(protected)
    if any(type(x)!=tuple or len(x)!=2 or not all(type(v)==str for v in x) for x in protected):
        raise ValueError('invalid fixing format')
    if len(set(protected))!=len(protected) or not set(protected)<=valid:raise ValueError('unrecognised fixing')
    start=a if shock_start is None else shock_start
    if type(start)!=type(c.D('2028-01-01')) or type(a)!=type(start):raise ValueError('unsupported date')
    if start>a or start<c.D('2028-01-01') or a.day!=1 or type(bp)!=int or bp%2:raise ValueError('unsupported case')
    end=c.add_months(a,12)
    if end>c.D(d['exclusive_end']):raise ValueError('short horizon')
    first={'cash':start}
    for k in ('mortgage','savings'):
        first[k]=min((c.D(t) for t in d['resets'][k] if c.D(t)>=start and (k,t) not in protected),default=end)
    base=c.window(c.monthly(idx),a)
    alt=[0]*5;gross=[]
    for j,k in enumerate(c.names):
        for t in c.days(a,end):
            p,r,g=idx[k,t]
            change=(bp//2 if k=='savings' else bp) if t>=first.get(k,end) else 0
            alt[j]+=p*(r+change)//3650000
        gross.append(alt[j]-base[j])
    return dict(origin='2027-12-31',ticket='original',issue='R1',plan=d['plan'],currency=d['ccy'],rule='H1',basis_points=bp,
        start=a,shock_start=start,excluded_end=end,protected=protected,base=base,changed=alt,gross_change=gross,
        base_net=c.total(base),changed_net=c.total(alt),delta=c.total(alt)-c.total(base))

def run():
    d=c.load();idx=c.check(d,c.make(d,'original','R1'),'original','R1')
    jan=c.D('2028-01-01');apr=c.D('2028-04-01')
    return dict(rolling=[compare(d,idx,c.add_months(jan,i)) for i in range(13)],
        carried=compare(d,idx,apr,jan),protected=compare(d,idx,apr,protected=[('mortgage','2028-07-01')]),
        zero=compare(d,idx,apr,bp=0))

if __name__=='__main__':
    out=run()
    Path('evidence/exposure13.json').write_text(json.dumps(out,indent=2,default=str)+'\n')
    print([z['delta'] for z in out['rolling']])
