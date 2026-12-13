"""Annual teaching instruments. Run at project root with python3 curve7.py."""
from fractions import Fraction as F
from pathlib import Path
from decimal import Decimal as D, localcontext
import json,csv
cfg=json.loads(Path('fixtures/curve7.json').read_text())
T=cfg['dates']
M=cfg['cash']
Q=cfg['quotes']

def strip(q, cash=M):
    n=len(q)
    if not n or n!=len(cash):raise ValueError('quote count')
    out=[]
    for i,(v,r) in enumerate(zip(q,cash)):
        if len(r)!=n or any(r[i+1:]) or r[i]<=0:raise ValueError('schedule')
        x=(F(v)-sum(a*b for a,b in zip(out,r)))/r[i]
        if x<=0:raise ValueError('residual')
        out.append(x)
    return out

def holdings(receipts,cash=M):
    # Eliminate latest payment first. This path does not consume any discount factors.
    h=[F(0)]*len(cash)
    for i in reversed(range(len(h))):
        h[i]=(F(receipts[i])-sum(h[j]*cash[j][i] for j in range(i+1,len(h))))/cash[i][i]
    return h

def dot(x,y):
    if len(x)!=len(y):raise ValueError('dimensions')
    return sum(F(a)*F(b) for a,b in zip(x,y))

def forwards(ds):
    return [(T[i],T[i+1],p/d-1) for i,(p,d) in enumerate(zip([F(1)]+ds,ds))]

def rebuild(rows):
    if len(rows)!=len(T)-1:raise ValueError('missing year')
    p=F(1)
    ds=[]
    for i,(a,b,r) in enumerate(rows):
        if (a,b)!=(T[i],T[i+1]) or r<=-1:raise ValueError('interval')
        p/=1+F(r)
        ds.append(p)
    return ds

def check(rows,q):
    ds=rebuild(rows)
    if [dot(r,ds) for r in M]!=list(map(F,q)):raise ValueError('repricing failure')
    return ds

def dec(x):
    return D(x.numerator)/D(x.denominator)

def interpolate(a,b,t,span,method):
    if span<=0 or t<0 or t>span or min(a,b)<=0:raise ValueError('domain')
    w=D(t)/D(span)
    if method=='price':return a+(b-a)*w
    if method!='log':raise ValueError('method')
    if w==0 or w==1:return a if w==0 else b
    return (a.ln()*(1-w)+b.ln()*w).exp()

def coupons(a,h,b):
    n=D(10)**7
    x,y=a/h-1,h/b-1
    first=n*x*h
    last=n*y*b
    tol=D('1e-25')
    assert abs(first+last-n*(a-b))<tol
    assert abs(first+last/2+n*(h+b)/2-n*a)<tol
    return dict(september=n*x,march=n*y,first=first,last=last,pv=first+last,
                shortfall=max(D(0),345000-n*x),partial=first+last/2,
                margin=first+last+50000*(h+b),
                capped=n*(min(x,D('.0345'))*h+min(y,D('.0345'))*b))

def loan(ds,index=625,policy=550,role='index',fixing=None):
    if role!='index':raise ValueError('incompatible reference')
    future=(index if fixing is None else fixing)+125
    plan=(policy+25+125 if fixing is None else future)*990
    return [594000,future*990,plan,dot(ds[:2],[594000,9900000+future*990])]

def hedge(obs,cap=None):
    return min(obs+125,cap if cap is not None else obs+125)*990+(625-obs)*990

def convert(rate,years,basis):
    if years<=0:raise ValueError('period')
    if basis=='continuous':return (rate*years).exp()
    if basis=='simple':return 1+rate*years
    if basis=='effective':return (1+rate)**years
    raise ValueError('unknown basis')

def run():
    out={}
    curves={k:strip(q) for k,q in Q.items()}
    with open('evidence/forward7.csv','w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['case','currency','start','end','cost_per_security','unit_cost_exact','annual_return_exact','percent_display','recovered_unit_price','replicating_units_per_final_million'])
        for k,ds in curves.items():
            rows=forwards(ds)
            back=check(rows,Q[k])
            h=holdings([0,0,1000000])
            assert dot(Q[k],h)==ds[-1]*1000000
            for i,(a,b,r) in enumerate(rows):
                writer.writerow([k,'INR' if k=='INR' else 'GBP',a,b,Q[k][i],ds[i],r,round(dec(r)*100,8),back[i],h[i]])
    days=curves['base']
    a,b,c=map(dec,days)
    out['rounding_gbp']={places:dec((rebuild([(s,e,round(r*100,places)/100) for s,e,r in forwards(days)])[-1]-days[-1])*10**6) for places in (2,4,6)}
    out['loan']={k:[*r[:3],dec(r[-1])] for k,r in dict(original=loan(days),price=loan(curves['short']),projection=loan(days,635),both=loan(curves['short'],635),plan=loan(days,policy=560),observed=loan(days,fixing=590)).items()}
    out['errors']=[990*(v-590) for v in (575,625,F(70000,99))]
    out['hedge']=[[v,hedge(v),hedge(v,700)] for v in (400,590,800)]
    out['interest_group']=[742500+400000*F(85,100),693000+440000*F(85,100),693000+440000*F(90,100)]
    out['domestic']=[dot(days[:2],[60000,1060000]),dec(600/sum(days[:2]))]
    out['INR']=[dot(M[1],[curves['INR'][0],curves['INR'][0]*F(99,106),0]),30000000*F(7,100),30000000*(forwards(curves['INR'])[1][-1]+F(1,100))]
    out['offers']={}
    for k,cost in cfg['offer'].items():
        x,y=map(dec,curves[k][:2])
        v=[interpolate(x,y,1,2,m)*1000000-cost for m in ('price','log')]
        out['offers'][k]=[cost,*v,'cover' if min(v)>=0 else 'refer']
    out['coupons']={m:coupons(a,interpolate(a,b,1,2,m),b) for m in ('price','log')}
    out['coupons']['broken']=coupons(a,a,b)
    u=a/b
    out['unit_errors']=[9900000*(convert(r,D(1),basis)-u) for r,basis in [(u.ln(),'simple'),(u-1,'continuous')]]
    # Full mixed-penny quote grid and all 101 weights on each adjacent pair.
    count=0
    for p in range(9900,10101,10):
        for q in range(9900,10101,10):
            quotes=[F(p,100),F(q,100),100]
            ds=strip(quotes)
            assert check(forwards(ds),quotes)==ds
            for receipts in [[0,0,10**6],[10**6]*3,[594000,10642500,0]]:
                assert dot(holdings(receipts),quotes)==dot(receipts,ds)
            count+=1
    out['quote_cases']=count
    gaps=[]
    for ds in curves.values():
        for x,y in zip(ds,ds[1:]):
            for i in range(101):
                line,log=[interpolate(dec(x),dec(y),i,100,m) for m in ('price','log')]
                assert line>=log-D('1e-35')
                if i==50:assert abs(log-(dec(x)*dec(y)).sqrt())<D('1e-35')
                gaps.append((line-log)*1000000)
    out['weight_cases']=len(gaps)
    out['maximum_gap_in_grid']=max(gaps)
    rows=forwards(days)
    reverse=[rows[0],(*rows[1][:2],rows[2][2]),(*rows[2][:2],rows[1][2])]
    out['failed_reprice']=[dot(row,rebuild(reverse)) for row in M]
    out['exceptions']=[]
    for raw,op in [
        ([100,100,12],lambda v:strip(v)),
        (reverse,lambda v:check(v,Q["base"])),
        (rows[:2],lambda v:rebuild(v)),
        ({"role":"placement","bp":F(70000,99)},lambda v:loan(days,v["bp"],role=v["role"])),
        ({"amount":"0.070707","basis":None},lambda v:convert(D(v["amount"]),D(1),v["basis"])),
        ({"elapsed":3,"span":2},lambda v:interpolate(a,b,v["elapsed"],v["span"],"price"))]:
        try:op(raw)
        except ValueError as err:out["exceptions"].append(dict(raw=raw,reason=str(err),decision='withhold'))
        else:raise AssertionError(raw)
    return out

def report():
    with localcontext() as ctx:
        ctx.prec=42
        return run()

if __name__=='__main__':
    result=report()
    Path('evidence/curve7.json').write_text(json.dumps(result,default=str,indent=2))
    print(result['quote_cases'],result['weight_cases'],result['offers'])
