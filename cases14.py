"""V14 transfers, annual compounding and dated claims. No floating point inputs."""
from fractions import Fraction as F
from pathlib import Path
import json
def pv(amount,years,bp):
    if type(bp)!=int or bp<=-10000 or type(years)!=int or years<0:raise ValueError('annual rate or horizon')
    return amount*F(10000,10000+bp)**years
def pair(asset,n,debt,m,start,end):
    a=pv(asset,n,start);b=pv(debt,m,start)
    x=pv(asset,n,end);y=pv(debt,m,end)
    approx=(m*b-n*a)*F(end-start,10000+start)
    return dict(base=[a,b,a-b],changed=[x,y,x-y],delta=x-y-a+b,linear=approx,ratio=(x-y-a+b)/(a-b) if a!=b else None)
def rupee(n,bp):
    amount=100000000*F(11,10)**n
    z=pair(amount,n,110000000,1,1000,bp)
    return dict(**z,receipt=amount,refer=min(z['delta'],z['linear']) < -3550000)
def retail(extra,x,y):
    if type(extra)!=int or not 0<=extra<=160000:raise ValueError('principal')
    return (50000+extra-8000)*F(x,100)+((160000-extra)*F(105,100)-208000)*F(y,100)
def group(fx=85,local=False):
    result=[]
    for g,h,u,v,k in [(96,90,97,92,85),(95,87,95,87,fx)]:
        gb=1200*h-1800*g
        eu=1300*v-200*u
        internal=1000*u
        parent=gb+internal*F(k,100)
        sub=(eu-(1000*({97:96,95:93}[u]) if local else internal))*F(k,100)
        result.append([parent,sub,parent+sub,gb+eu*F(k,100)])
    return result
def willow(immediate=False,far=5):
    out=[]
    for amount,price,move in [(120000,72,3),(132000,63,far)]:
        a=amount*F(price,90);b=90000 if immediate else 81000
        x=a-amount*F(move,100);y=b if immediate else b-1800
        out.append([a-b,x-y,x-y-a+b])
    return out
def run():
    return dict(annual_GBP={r:pair(100000,5,100000,3,500,r) for r in (200,400,500,600,800)},
        mortgage_GBP={e:[retail(e,x,y) for x,y in [(95,88),(96,91),(94,85)]] for e in (0,30000,60000)},
        group_GBP=[group(),group(local=True),group(90)],
        office_INR=[rupee(n,bp) for n,bp in ((3,1100),(3,1200),(3,1400),(2,1200),(4,1200))],
        willow_GBP=[willow(),willow(True),willow(far=4)])
if __name__=='__main__':
    Path('evidence/cases14.json').write_text(json.dumps(run(),default=str,indent=2)+'\n')
