"""B8.1. Standard library, rational bp and local currency. Execute from project root."""
from fractions import Fraction as F
from pathlib import Path
from datetime import date
from itertools import accumulate
import json,csv
cfg=json.loads(Path('fixtures/behaviour8.json').read_text())
card=cfg['card']
M=10**6
def notice(rows,cut,day):
    valid=[]
    for d,p,k,e,r in rows:
        for v in (d,p,k,e,cut,day):date.fromisoformat(v)
        if not d<=p<=k or p>e or type(r)!=int:raise ValueError('notice')
        if k<=cut and e<=day:valid.append((e,r))
    if not valid:raise ValueError('missing starting rate')
    if len(set(e for e,r in valid))!=len(valid):raise ValueError('ambiguous')
    return max(valid)[1]

def changes(levels):
    return [b-a for a,b in zip(levels,levels[1:])]
def rows(m,y,prev=0):
    if prev is None or len(m)!=len(y) or any(type(v)!=int for v in m+y+[prev]):raise ValueError('missing or invalid month')
    return list(zip(m,[prev]+m[:-1],y))

def fit(data,directional=False):
    # Eliminate the current coefficient(s) from the lag equation.
    groups=range(2 if directional else 1)
    blocks=[[r for r in data if not directional or int(r[0]<0)==i] for i in groups]
    A=[sum(x*x for x,z,y in g) for g in blocks]
    C=[sum(x*z for x,z,y in g) for g in blocks]
    P=[sum(x*y for x,z,y in g) for g in blocks]
    if not all(A):raise ValueError('missing direction')
    B=sum(z*z for x,z,y in data)
    Q=sum(z*y for x,z,y in data)
    den=B-sum(F(c*c,a) for c,a in zip(C,A))
    if not den:raise ValueError('unidentified')
    lag=(Q-sum(F(c*p,a) for c,p,a in zip(C,P,A)))/den
    now=[(p-c*lag)/a for c,p,a in zip(C,P,A)]
    return now[0],now[-1],lag

def cost(balance,bp,months=1):return F(balance*bp*months,120000)
def predict(k,x,z):return k[int(x<0)]*x+k[2]*z
def sse(data,k):return sum((y-predict(k,x,z))**2 for x,z,y in data)
L=tuple(F(card[key]) for key in ('current_up','current_down','previous'))
H=(F(1,4),F(1,4),F(1,2))

def path(moves,start=200,floor=100,k=L,prev=0,restrict=False,shadow=False):
    if prev is None or start<floor:raise ValueError('state')
    result=[]
    state=paid=F(start)
    bound=card['max_input']
    def limit(v):return max(-bound,min(bound,v)) if restrict else v
    for x in moves:
        if type(x)!=int or type(prev)!=int:raise ValueError('invalid input')
        z=prev
        delta=predict(k,limit(x),limit(z))
        proposal=state+delta
        price=max(F(floor),proposal)
        result.append(dict(x=x,z=z,used=[limit(x),limit(z)],delta=delta,proposal=proposal,
                           paid=price,change=price-paid,blocked=price-proposal,
                           touch=price==floor,review=bool(x*z or max(abs(x),abs(z))>bound)))
        prev,paid,state=x,price,proposal if shadow else price
    return result

def score(k):
    y=cfg['observed']
    p=path(cfg['trial'],k=k)
    levels=[v['paid'] for v in p]
    return dict(k=k,levels=levels,mae=sum(abs(v['change']-a) for v,a in zip(p,y))/len(y),
                error=cost(80*M,sum(levels)-sum(accumulate(y,initial=200))+200))

def book(amount,month,savings=True,instant=False,cap=100*M):
    if not 0<=amount<=60*M or not 0<=month<=12 or cap<0:raise ValueError('eligibility')
    prices=[r['paid'] for r in path([-40]+[0]*11)] if savings else [200]*12
    if instant:prices=[prices[-1]]*12
    total=0
    for i,p in enumerate(prices):
        back=amount if i>=month else 0
        placed=min(back,cap)
        idle=back-placed
        loan=100*M-back
        assert loan+placed+idle==100*M
        total+=cost(loan,500)+cost(placed,350)-cost(80*M,p)
    return total

def switch(balance,bp):
    return cost(balance,500-bp,12)>1560

def voluntary(opening,due,extra):
    if not 0<=due<=opening or not 0<=extra<=opening-due:raise ValueError('principal')
    return F(extra,opening-due) if due<opening else None

def run():
    h=cfg['history']
    v=changes(h['reference'])
    data=rows(v[1:],changes(h['paid']),v[0])
    mixed=data+[(20,20,21)]
    e,l=[rows(cfg['moves'],cfg[t]) for t in ('early','late')]
    k=fit(data)
    assert k==H and fit(l,True)==L
    cases={'earlier':e,'pooled':e+l,'later':l}
    result={'training':data,'lag':k,'sse':[sse(data,j) for j in [(0,0,0),(k[0],k[1],0),k]],
            'mixed':[fit(mixed),sse(mixed,fit(mixed))],
            'trial':{name:score(fit(g,True)) for name,g in cases.items()},
            'common_error':sse(e,fit(e)),'intercept_error':sum((y-predict(fit(e),x,z)+F(15,8))**2 for x,z,y in e)}
    n=cfg['notices']
    p=[notice(n,'2027-05-31',f'2027-{m:02d}-01') for m in (4,5,6)]
    result['annual_notice']=cost(80*M,p[0]+p[1]+10*p[2])
    result['mix']=[cost(60*M,230,12)+cost(b*M,310,12) for b in (20,16)]
    result['exceptions']=[]
    for key,raw,fn in [
        ('singular',rows([20]*4,[15]*4,20),fit),
        ('opening',n[1:],lambda r:notice(r,'2027-04-30','2027-04-30')),
        ('ambiguous',n+n[:1],lambda r:notice(r,'2027-05-31','2027-06-01')),
        ('gap',[20,None,10],path),
        ('ineligible',61*M,lambda a:book(a,3))]:
        try:fn(raw)
        except ValueError as err:result['exceptions'].append([key,raw,str(err)])
        else:raise AssertionError(key)
    result['paths']={name:path(moves,**kw) for name,moves,kw in [
        ('fresh',[-40,0,20,0],dict(start=112,k=H)),('shadow',[-40,0,20,0],dict(start=112,k=H,shadow=True)),
        ('raw',[100,0],{}),('limited',[100,0],dict(restrict=True)),('diagnostic',[30,-20,0],{}),
        ('X',[-40,0,20],dict(start=120,floor=110)),('Y',[-40,0,20],dict(start=120,floor=100))]}
    x,y=[[v['paid'] for v in result['paths'][key]] for key in ('X','Y')]
    actual=y[:2]+[y[1]]
    saving=cost(36*M,360-sum(actual))
    result['worksheet']={'X':cost(36*M,sum(x)),'Y_immediate':cost(36*M,sum(y)),
                         'Y_effective':cost(36*M,sum(actual)),'pending':y[2],
                         'net':[saving-cost(a*M,100,2) for a in (8,5)]}
    grid=[]
    for h0 in range(81):
        a,b=path([-h0,0],112,100,H)
        cuts=[112-a['paid'],112-b['paid']]
        assert cuts==[min(12,F(h0,4)),min(12,F(3*h0,4))]
        grid.append([h0,*map(float,cuts)])
    result['cuts']=grid
    result['prepay']=[sum(b for b in [100000,200000,400000] if switch(b,400)),voluntary(10*M,200000,490000),1-F(95,100)**12]
    result['four']=[book(a,t,s) for a,t in [(0,3),(30*M,3)] for s in (False,True)]
    result['boundaries']=[book(14*M,3),book(14*M,3,instant=True),book(30*M,9)]
    checked=0
    with open('evidence/receipt8.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['GBP','after_month','capacity_GBP','annual_NII_GBP_exact','versus_base'])
        for amount in range(0,60*M+1,M):
            for t in range(13):
                for cap in (10*M,100*M):
                    actual=book(amount,t,cap=cap)
                    independent=3400000+F(460000,3)-F((amount*500-min(cap,amount)*350)*(12-t),120000)
                    assert actual==independent
                    w.writerow([amount,t,cap,actual,actual-3400000]);checked+=1
    result['cases']=checked
    euro=cost(50*M,24)
    result['transfers']=[euro,cost(80*M,50)+euro*F(85,100),cost(50*M,26)*F(85,100),cost(200*M,10,2),cost(300*M,600,3)+cost(200*M,1210)]
    return result

if __name__=='__main__':
    r=run()
    Path('evidence/behaviour8.json').write_text(json.dumps(r,default=str,indent=2))
    print(r['trial'],r['four'],r['cases'])
