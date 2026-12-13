"""V11.2. Synthetic undrawn offers and cash. All arithmetic in millions."""
from fractions import Fraction as F
from pathlib import Path
from itertools import accumulate
from datetime import date,datetime
import json
import volume11 as v

def load(name='offers11'):
    return json.loads(Path('fixtures/'+name+'.json').read_text())

def register(rows,cut):
    asof=datetime.fromisoformat(cut)
    active={};omitted=[];seen=set()
    for key,day,receipt,op,s in sorted(rows,key=lambda z:(z[1],z[2])):
        dt=date.fromisoformat(day)
        if dt>asof.date() or datetime.fromisoformat(receipt)>asof:
            omitted.append([key,day,receipt,op,s]);continue
        if (key,receipt) in seen:raise ValueError('duplicate receipt')
        seen.add((key,receipt))
        a=F(s)
        if a<=0:raise ValueError('amount')
        if op=='apply':continue
        if op=='offer':
            if key in active:raise ValueError('conflicting offer')
            active[key]=[dt,a]
        elif op in ('accept','cancel'):
            if key not in active or active[key][1]!=a:raise ValueError('unmatched event')
            if op=='cancel':del active[key]
        else:raise ValueError(op)
    buckets=[F(0)]*3
    for dt,a in active.values():
        age=(asof.year-dt.year)*12+asof.month-dt.month
        if not 0<=age<3:raise ValueError('expired')
        buckets[2-age]+=a
    return buckets,omitted

def rates(history,kind,cut):
    if len(history)!=3 or kind not in ('amount','count','pool'):raise ValueError('history')
    if [r[0] for r in history]!=sorted(set(r[0] for r in history)):raise ValueError('order')
    for day,*vals in history:
        if date.fromisoformat(day)>date.fromisoformat(cut[:10]):raise ValueError('future')
        if len(vals)!=6 or any(type(n)!=int or n<0 for n in vals):raise ValueError('missing or negative')
    for start in (1,4):
        previous=None
        for r in history:
            n,p,l=r[start:start+3]
            if not n or previous not in (None,n) or n<p+l:raise ValueError('stock')
            previous=n-p-l
        if previous:raise ValueError('expiry')
    pos=1 if kind=='count' else 4
    amounts=[r[pos:pos+3] for r in history]
    if kind=='pool':amounts=[list(map(sum,zip(*amounts)))]*3
    return [(F(p,n),F(l,n) if i<2 else 1-F(p,n)) for i,(n,p,l) in enumerate(amounts)]

def roll(waiting,issue,curve):
    if len(waiting)!=3 or len(issue)!=2 or min(*waiting,*issue)<0:raise ValueError('dimensions')
    ledger=[];pay=[F(0)]*3;remaining=0;lost=0
    # j=0 is the group with just one opportunity left. j=3 first pays in May.
    for j,initial in enumerate([*waiting,*issue]):
        a=F(initial)
        for month in range(max(0,j-2),min(j+1,3)):
            age=2+month-j
            p,l=curve[age]
            draw,exit_=a*p,a*l
            end=a-draw-exit_
            if min(draw,exit_,end)<0 or (age==2 and end):raise ValueError('transition')
            ledger.append([j,month,age+1,a,draw,exit_,end])
            pay[month]+=draw;lost+=exit_;a=end
        remaining+=a
    assert sum(pay)+lost+remaining==sum(waiting)+sum(issue)
    return dict(ledger=ledger,pay=pay,remaining=remaining,lost=lost)

def path(d,pay):
    b=v.fit(d['eligible_history'],d['origin'])
    return v.card(d,list(accumulate((p-r for p,r in zip(pay,d['collections'],strict=True)),initial=b))[1:])

def queue(ready,staff=(8,8,9),ceilings=(105,98,101),promises=(0,0,0),withdraw=(0,0,0)):
    rows=[];waiting=0;loans=100
    for new,limit,cap,pledge,out,back in zip(ready,staff,ceilings,promises,withdraw,[6,11,3],strict=True):
        loans-=back
        if cap<loans or min(new,limit,pledge,out)<0:raise ValueError('opening constraint')
        total=waiting+new
        p=min(total,limit,cap-loans)
        if p<pledge:raise ValueError('commitment')
        waiting=total-p-out
        if waiting<0:raise ValueError('withdrawal')
        rows.append(dict(ready=total,financial=cap-loans,paid=p,withdrawn=out,queue=waiting,old_paid=min(p,total-new)))
        loans+=p
    return rows

def staged(limit,releases,relinquished):
    available=limit;funded=0;out=[]
    for p,l in zip(releases,relinquished,strict=True):
        if min(p,l)<0 or p+l>available:raise ValueError('authority')
        funded+=p;available-=p+l;out.append((funded,available))
    return out

def india(releases,collections=(80,60,100),flows=(10,-30,20)):
    staged(300,releases,[0]*3)
    d=dict(v.load(),currency='INR',entity='Branch',eligible_history=[['2027-03-31',1000]],cash=100,
           equity=200,savings=900,limit=40,reserve=70,collections=collections,saving_flows=flows)
    return path(d,releases)

def group(extra=0):
    mortgage=60-8+12+extra;cash=52+16-mortgage
    r=F(9,10);base=F(85,100)
    return dict(total=101+r*mortgage,local=1+base*(mortgage-60),fx=(r-base)*mortgage,
                assets=106+r*(cash+mortgage),claims=84+r*52+4+18+r*16,local_gap=max(0,4-cash))

def forecast(data):
    w,late=register(data['register'],data['cut'])
    d=v.load();f=data['applications']
    if sum(f['ready'])+f['overlap']!=f['requested']:raise ValueError('application coverage')
    a,b=f['ready'];rate=F(f['offered'],f['decided'])
    scenarios=dict(data['experiments'],sales=[a*rate,(b+f['future'])*rate],documents=[a*rate,(b+f['future']-3)*rate])
    out=dict(opening=w,late=late,plans={},trial={},transfers={'group':group(),'late':group(2),'branch':india([120,100,80]),'delay':india([120,70,110]),'letter':india([300,0,0]),'retention':india([120,100,80],flows=(10,0,-10))})
    for kind in ('amount','pool','count'):
        curve=rates(data['history'],kind,data['cut'])
        for key,issue in (scenarios.items() if kind=='amount' else [(kind,[10,10])]):
            p=roll(w,issue,curve);p['book']=path(d,p['pay']);out['plans'][key]=p
        t=data['trial'];out['trial'][kind]=roll(t['waiting'],t['issue'],curve)['pay']
    out['queue']=queue(out['plans']['busy']['pay'])
    return out

def evaluate(out,y,t):
    return dict(march={k:v.score(out['plans'][k]['book'],y,3) for k in ('central','count','pool')},
                trial={k:sum(abs(a-b) for a,b in zip(p,t,strict=True)) for k,p in out['trial'].items()})

if __name__=='__main__':
    result=forecast(load())
    scores=evaluate(result,load('outcome11')['loans'],load('trial11')['trial_payments'])
    print(scores)
    Path('evidence/pipeline11.json').write_text(json.dumps(dict(result,scores=scores),indent=1,default=lambda f:int(f) if f.denominator==1 else str(f))+'\n')
