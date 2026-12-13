"""Expand an explicit management plan. Amounts are net interest, whole GBP per month."""
from datetime import date
import calendar,json
from pathlib import Path
def load():
    return json.loads(Path('fixtures/windows.json').read_text())
def month(s):
    t=date.fromisoformat(s)
    if t.day!=calendar.monthrange(t.year,t.month)[1]:raise ValueError('close required')
    return t.year*12+t.month-1
def label(m):
    y,j=divmod(m,12)
    return f'{y:04d}-{j+1:02d}'
def matrix(p,revision=0):
    v,t=map(month,(p['origin'],p['projected']))
    if v>t:raise ValueError('past projection')
    series={}
    for first,n,gbp,source in p['blocks']:
        k=date.fromisoformat(first+'-01')
        if type(n)!=int or n<=0 or type(gbp)!=int:raise ValueError('bad block')
        for m in range(k.year*12+k.month-1,k.year*12+k.month-1+n):
            if m in series:raise ValueError('duplicate month')
            if source!=('observed' if m<=v else 'plan'):raise ValueError('vintage mismatch')
            series[m]=[label(m),source,gbp+(revision if m//12==2027 and m>v else 0)]
    out={}
    for name,start in [('rolling',t-11),('origin_forward',v+1),('projected_forward',t+1)]:
        try:rows=[series[m] for m in range(start,start+12)]
        except KeyError as e:raise ValueError('missing month') from e
        total=sum(x[2] for x in rows)
        out[name]=dict(months=rows,observed=sum(x[1]=='observed' for x in rows),total=total,
                       headroom=total-p['hurdle_gbp'],eligible=name=='projected_forward')
    return out
if __name__=='__main__':
    data={str(n):matrix(load(),n) for n in (0,5000)}
    Path('evidence/windows.json').write_text(json.dumps(data,indent=2))
    for n,x in data.items():print(n,[r['total'] for r in x.values()])
