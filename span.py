"""Stitch extracts only from the same monthly history. All values in whole GBP."""
from pathlib import Path
from datetime import datetime
import json
import windows,pairing
def path():
    p=windows.load()
    amounts={}
    for name in ('origin_forward','projected_forward'):
        for m,status,b in windows.matrix(p)[name]['months']:
            if status!='plan' or amounts.get(m,b)!=b:raise ValueError('plan mismatch')
            amounts[m]=b
    pair=pairing.load()
    a,b=pairing.levels(pair,p)
    yearly=pairing.compare([a,b],a['key'])
    monthly,remainder=divmod(yearly,12)
    if remainder:raise ValueError('fractional GBP')
    return dict(origin=p['origin'],plan=pair['plan'],entity=pair['entity'],unit='GBP',policy=pair['policy'],
                model=pair['model'],shock='up100',start='2026-12',history='continuous-1'),{
                    m:(x,x+monthly) for m,x in amounts.items() if m>='2026-12'}
def extract(key,data,close,h):
    if type(h)!=int or h<1:raise ValueError('horizon')
    t=windows.month(close)
    months=[windows.label(t+i+1) for i in range(h)]
    if not all(m in data for m in months):raise ValueError('uncovered month')
    return dict(key=dict(key),close=close,h=h,rows=[[m,*data[m]] for m in months])
def totals(data):
    b=sum(x for x,y in data.values())
    s=sum(y for x,y in data.values())
    return dict(base=b,shock=s,delta=s-b)
def join(key,data,*views):
    if not views:raise ValueError('no windows')
    seen={};n=0
    for v in views:
        if v['key']!=key:raise ValueError('different path')
        if v!=extract(key,data,v['close'],v['h']):raise ValueError('extract disagrees with monthly source')
        for m,x,y in v['rows']:
            n+=1
            seen[m]=(x,y)
    months=sorted(seen)
    for a,b in zip(months,months[1:]):
        y,k=map(int,a.split('-'))
        if windows.label(y*12+k)!=b:raise ValueError('gap between extracts')
    return dict(months=months,repeated=n-len(seen),**totals(seen))
def records():
    return json.loads(Path('fixtures/vintages.json').read_text())
def instant(s):
    v=datetime.fromisoformat(s)
    if v.utcoffset() is None:raise ValueError('offset required')
    return v
def recover(rows,origin,cutoff):
    origin_m=windows.month(origin)
    w=windows.load()
    if origin_m>windows.month(w['projected']):raise ValueError('origin after projection')
    t=instant(cutoff)
    eligible=[r for r in rows if r['origin']==origin and r['approved'] is True and instant(r['available'])<=t]
    if not eligible:raise ValueError('no approved version')
    latest=max(x['revision'] for x in eligible)
    selected=[x for x in eligible if x['revision']==latest]
    if len(selected)!=1:raise ValueError('ambiguous version')
    r=selected[0]
    strip=windows.matrix(w,r['extra_per_month'])['projected_forward']
    return dict(origin=origin,cutoff=cutoff,version=r['id'],available=r['available'],close=w['projected'],
                months=strip['months'],base=strip['total'],headroom=strip['headroom'],shock=strip['total']+totals({m:v for m,v in path()[1].items() if m.startswith('2027-')})['delta'])
def run():
    k,d=path()
    a=extract(k,d,'2026-11-30',12)
    b=extract(k,d,'2026-12-31',12)
    out={'first':a,'second':b,'combined':join(k,d,a,b),
         'split':join(k,d,extract(k,d,'2026-11-30',1),b)}
    for name,bad in [('origin',dict(k,origin='2026-06-30')),('start',dict(k,start='2027-01'))]:
        try:join(k,d,a,dict(b,key=bad))
        except ValueError as err:out[name]=str(err)
        else:raise AssertionError(name)
    out['reports']=[recover(records(),v,t) for v,t in [('2026-03-31','2026-03-31T18:00Z'),('2026-06-30','2026-06-30T18:00Z'),('2026-06-30','2026-07-02T09:00Z')]]
    Path('evidence/span.json').write_text(json.dumps(out,indent=2))
    print(out['combined'],[(x['version'],x['base']) for x in out['reports']])
if __name__=='__main__':run()
