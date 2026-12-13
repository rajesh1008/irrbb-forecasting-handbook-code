"""Fixed five-leg synthetic contract book, E12.2. Gross amounts in GBP."""
from datetime import date,datetime,timedelta
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict
import csv,json,hashlib
from earnings12 import accrue

DAY=timedelta(days=1)
D=date.fromisoformat
names=('mortgage','business','cash','savings','line')
sign=(1,1,1,-1,-1)
def load():return json.loads(Path('fixtures/calendar12.json').read_text())

def add_months(day,n):
    year,m=divmod(day.month-1+n,12)
    return date(day.year+year,m+1,day.day)

def days(left,right):
    if left>=right:raise ValueError('empty range')
    for i in range((right-left).days):yield left+i*DAY

def select(d,ticket,issue):
    origin,cut,expected=d['tickets'][ticket]
    signed,received,*levels=d['versions'][issue]
    if not all(x.endswith('Z') for x in (cut,signed,received)):raise ValueError('cut zone')
    if max(map(datetime.fromisoformat,[signed,received]))>datetime.fromisoformat(cut):raise ValueError('late')
    if expected!=issue:raise ValueError('ticket mismatch')
    return D(origin)+DAY,dict(zip(('july','spring','january'),levels,strict=True))

def intervals(d,ticket,issue):
    left,levels=select(d,ticket,issue);right=D(d['exclusive_end'])
    if (d['ccy'],d['plan'],d['basis'],d['amount_unit'],set(d['legs']))!=('GBP','P1','simple ACT/365 fixed',3650000,set(names)):raise ValueError('scope')
    book={}
    for k,sgn in zip(names,sign):
        direction,events=d['legs'][k]
        if direction!=sgn:raise ValueError('sign')
        dates=[D(v[0]) for v in events]+[right]
        if dates!=sorted(set(dates)) or dates[0]>left:raise ValueError('event order')
        segments=[]
        for (s,n,r),stop in zip(events,dates[1:]):
            if stop<=left:continue
            segments.append((max(left,D(s)),stop,n*d['amount_unit'],levels[r] if isinstance(r,str) else r))
        book[k]=segments
    return book

def make(d,ticket,issue):
    rows=[]
    for k,segments in intervals(d,ticket,issue).items():
        for a,b,p,r in segments:
            for day in days(a,b):rows.append((ticket,issue,k,day,p,r,p*r//3650000))
    return rows

def check(d,rows,ticket,issue):
    left,_=select(d,ticket,issue);right=D(d['exclusive_end'])
    idx={};balance=defaultdict(int)
    for task,v,k,t,p,r,g in rows:
        if (task,v)!=(ticket,issue):raise ValueError('mixed issue')
        if (k,t) in idx:raise ValueError('duplicate')
        if k not in names or not left<=t<right:raise ValueError('outside')
        idx[k,t]=(p,r,g);balance[t]+=p*sign[names.index(k)]
    if len(idx)!=len(names)*(right-left).days:raise ValueError('missing day')
    if any(balance.values()):raise ValueError('balance')
    for k,seg in intervals(d,ticket,issue).items():
        total,detail=accrue(seg,left,right)
        for t,values in detail.items():
            if idx[k,t]!=values:raise ValueError('contract mismatch')
    return idx

def monthly(idx):
    m=defaultdict(lambda:[0]*5)
    for (k,t),(p,r,g) in idx.items():m[t.replace(day=1)][names.index(k)]+=g
    return dict(sorted(m.items()))

def total(gross):return sum(v*s for v,s in zip(gross,sign,strict=True))
def window(m,a):
    if a.day!=1:raise ValueError('whole months')
    keys=[add_months(a,i) for i in range(12)]
    for k in keys:
        if k not in m:raise ValueError('missing '+k.isoformat())
    return [sum(col) for col in zip(*(m[k] for k in keys),strict=True)]
def direct(idx,a,b):
    return [sum(idx[k,t][2] for t in days(a,b)) for k in names]

def run():
    d=load();summary={};allmonths=[];windows=[]
    for ticket,(_,_,issue) in d['tickets'].items():
        rows=make(d,ticket,issue);idx=check(d,rows,ticket,issue);m=monthly(idx)
        for a,v in m.items():allmonths.append([ticket,issue,a,*v,total(v)])
        values=[]
        for a in list(m)[:-11]:
            v=window(m,a);end=add_months(a,12)
            assert v==direct(idx,a,end)
            if values:assert total(v)-values[-1]==total(m[add_months(a,11)])-total(m[add_months(a,-1)])
            values.append(total(v));windows.append([ticket,issue,a,end,*v,total(v)])
        summary[ticket]=dict(rows=len(rows),values=values)
        if ticket=='original':
            summary['partial']=total(direct(idx,D('2028-04-16'),D('2029-04-16')))
            summary['weighted']=sum(total(v)*min(i+1,24-i) for i,v in enumerate(m.values()))
            save('days12',['ticket','issue','leg','day','GBP','bp','gross_GBP'],rows)
    save('months12',['ticket','issue','month',*names,'net'],allmonths)
    save('windows12',['ticket','issue','start','excluded_end',*names,'net'],windows)
    summary['input_sha256']=hashlib.sha256(Path('fixtures/calendar12.json').read_bytes()).hexdigest()
    summary['exceptions']={}
    for key,bad in [('absent',[r for r in make(d,'original','R1') if r[3]!=D('2028-02-29')]),
                    ('repeated',[(x,y,k,D('2028-02-28') if t==D('2028-02-29') else t,p,r,g) for x,y,k,t,p,r,g in make(d,'original','R1')]),
                    ('splice',[r for r in make(d,'original','R1') if r[3]<D('2028-10-01')]+[r for r in make(d,'discussion','R2') if r[3]>=D('2028-10-01')])]:
        try:check(d,bad,'original','R1')
        except ValueError as e:summary['exceptions'][key]=str(e)
        else:raise AssertionError(key)
    Path('evidence/calendar12.json').write_text(json.dumps(summary,indent=2))
    return summary
def save(name,headers,rows):
    with open('evidence/'+name+'.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(headers);w.writerows(rows)
if __name__=='__main__':print(run())
