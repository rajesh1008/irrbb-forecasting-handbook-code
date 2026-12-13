"""Offline sterling replay. Money in GBP, input balances in millions, rates in bp."""
import hashlib,json
from datetime import date,datetime
from fractions import Fraction as F
from pathlib import Path
from itertools import accumulate

S=Path('fixtures/scenario10.json')
P=Path('fixtures/policy9.json')
def read():return json.loads(S.read_text())
def stamp(s):
    if not s.endswith('Z'):raise ValueError('UTC required')
    return datetime.fromisoformat(s)

def select(rows,ref,cut,ticket,ccy='GBP',purpose='management'):
    r,t=date.fromisoformat(ref),stamp(cut)
    live=[]
    for name,job,c,start,end,signed,received,unit,n in rows:
        if (job,c)!=(purpose,ccy):continue
        if not date.fromisoformat(start)<=r<date.fromisoformat(end):continue
        if max(stamp(signed),stamp(received))<=t:live.append((name,unit,n))
    if len(live)!=1:raise ValueError('eligible '+repr([x[0] for x in live]))
    name,unit,n=live[0]
    if name!=ticket:raise ValueError('vintage '+name)
    if unit!='bp' or type(n)!=int:raise ValueError('unit or size '+name)
    return n

def quotes(d,key='index'):
    if d['unit']!='bp':raise ValueError('quote unit')
    if set(d[key])!={'L','P'}:raise ValueError('indices')
    result=[]
    for c in ('L','P'):
        entries=sorted(d[key][c])
        if [i for i,n in entries]!=[0,3,6,9] or any(type(i)!=int or type(n)!=int for i,n in entries):
            raise ValueError('months or levels '+c)
        result.append([n for i,n in entries])
    return result

def book(early=False):
    d=json.loads(P.read_text())
    maturity,draw,transfers,spread=d['policies']['D']
    if (d['version'],d['ccy'],maturity,spread)!=('P9.1','GBP',1,0):raise ValueError('policy')
    if early:draw[1]+=10;draw[3]-=10
    loans=[100]+list(accumulate(draw[1:]))
    prem=list(accumulate(transfers))
    if min(draw)<0 or max(loans)>100 or max(prem)>80:raise ValueError('funding')
    return loans,prem

def earn(q,x,y,early=False,locked=None):
    """Gross flows, then a separate exposure check on each difference."""
    l,p=q
    loans,prem=book(early)
    base=[];higher=[];delta=[]
    for i in range(4):
        a,b=loans[i],prem[i]
        m=50 if i else 100
        h=0 if locked==i else x[i]
        base.append(25*(a*(m+l[i])-(80-b)*200-b*p[i]))
        higher.append(25*(a*(m+l[i]+h)-(80-b)*(200+F(x[i],2))-b*(p[i]+y[i])))
        # D exposure in £m reconstructed separately from the four fixed time buckets.
        weight=[60,30,55,70][i]+10*(early and i in (1,2))
        check=25*(weight*x[i]-[0,20,30,40][i]*y[i]-a*(x[i]-h))
        if higher[-1]-base[-1]!=check:raise AssertionError(i)
        delta.append(check)
    return dict(loans=loans,premium=prem,L=[a+b for a,b in zip(l,x)],P=[a+b for a,b in zip(p,y)],
                base=sum(base),shocked=sum(higher),quarter=delta,change=sum(delta))

def floor(w,shift=-100,minimum=100):
    if not 0<=w<=1:raise ValueError('outside')
    raw=40+120*w+shift
    node=(1-w)*max(0,40+shift)+w*max(0,160+shift)
    fix=max(0,raw)
    return [raw,node,fix,max(minimum,node+80),max(minimum,fix+80)]

def transfers():
    eur=lambda n:60*50*n-50*100*F(2,5)*n
    sterling=[150000,25000,62500,75000]
    by_q=[s+F(85,100)*e for s,e in zip(sterling,[100000,100000,-50000,-50000])]
    branch=lambda a,b:38500*a-80000*b
    return dict(group=by_q,local_revision=250000+F(85,100)*eur(100),
                joint_revision=250000+F(85,100)*eur(80),double_pass_error=50*100*24*F(85,100),
                branch=[branch(80,40),branch(100,50),branch(80,F(77,2))])

def run():
    d=read();rows=d['catalogue']
    if (d['entity'],d['ccy'],d['policy'],d['purpose'],d['close'],d['ticket'],d['cut'],d['window'],d['year_fraction'])!=(
        'Mereford domestic','GBP','P9.1/D','management','2027-03-31','M100','2027-03-31T18:00Z',['2027-04-01','2028-04-01'],'1/4'):
        raise ValueError('domestic ticket')
    a=select(rows,d['close'],d['cut'],d['ticket'])
    b=select(rows,'2027-04-01','2027-04-01T18:00Z','M80')
    if (a,b)!=(100,80):raise ValueError('unexpected size')
    q=quotes(d);u=quotes(d,'uneven')
    def flat(n):return [n]*4
    def both(n,base=q,early=False,locked=None):
        z=flat(n) if type(n)==int else n
        return earn(base,z,z,early,locked)
    fails={}
    for tag,kw in [('foreign',dict(ccy='EUR')),('wrong_edition',dict(ticket='M80')),
                   ('late',dict(purpose='correction',cut='2027-04-03T14:05Z',ticket='C100')),
                   ('overlap',dict(rows=rows+[rows[0]])),('unit',dict(rows=[rows[0][:7]+['',100]]))]:
        request=dict(rows=rows,ref=d['close'],cut=d['cut'],ticket=d['ticket'])
        try:select(**(request|kw))
        except ValueError as exc:fails[tag]=str(exc)
        else:raise AssertionError(tag)
    return dict(inputs={str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in [S,P,Path('scenario10.py')]},
        request=d,holds=fails,correction=select(rows,d['close'],'2027-04-03T14:15Z','C100',purpose='correction'),
        march=both(a),illustrations=dict(smaller=both(b),early=both(a,early=True),early_small=both(b,early=True)),
        locked_april=both(a,locked=0),locked_july=both(a,locked=1),uneven=both(a,u),
        copied=earn(u,[480-i for i in u[0]],[380-i for i in u[1]]),
        collision=earn(u,[101,98,100,100],flat(100)),twist=both([-60,-20,20,60]),
        swapped=both([-60,20,-20,60]),reverse=both([60,20,-20,-60]),delay=both([0,-60,-20,20]),
        basis=earn(q,flat(20),flat(60)),later=earn(q,flat(20),[0,0,60,60]),
        floor_grid={str(F(i,12)):floor(F(i,12)) for i in range(13)},transfers=transfers())

def encode(v):
    if isinstance(v,F):return int(v) if v.denominator==1 else str(v)
    raise TypeError(v)
if __name__=='__main__':
    record=run()
    Path('evidence/scenario10.json').write_text(json.dumps(record,indent=2,default=encode)+'\n')
    print(record['holds'],record['march']['change'])
