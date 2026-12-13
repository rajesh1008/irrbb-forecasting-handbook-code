"""Two complete annual periods. Exact GBP, positive dates after the anchor."""
from fractions import Fraction as Q
from pathlib import Path
import json
def fixture():
    return json.loads(Path('fixtures/price.json').read_text())
def discount(cash,bp,remaining=Q(1)):
    if type(bp)!=int or not 0<remaining<=1:raise ValueError('interval or basis points')
    growth=1+Q(bp,10000)*Q(remaining)
    if growth<=0:raise ValueError('non-positive growth')
    return Q(cash)/growth
def one(p,bp):
    asset=discount(p['principal']+p['interest'],bp)
    debt=discount(-p['funding_due'],bp)
    return dict(asset=asset,debt=debt,net=asset+debt,
                accrued_half=Q(p['interest'],2),half_asset=discount(p['principal']+p['interest'],bp,Q(1,2)))
def factors(a,b,prices):
    if a[1]!=0 or a[0]<=0 or b[1]<=0:raise ValueError('schedule')
    first=Q(prices[0],a[0])
    second=(prices[1]-first*b[0])/b[1]
    if first<=0 or second<=0:raise ValueError('non-positive price of unit')
    return first,second
def present(cash,d):
    a,b=cash
    u,v=d
    return a*u+b*v
def replicate(a,b,prices,cash):
    # Match terminal payout first. Fill the earlier gap with the short instrument.
    y=Q(cash[1],b[1])
    x=Q(cash[0]-b[0]*y,a[0])
    return dict(short=x,long=y,cost=x*prices[0]+y*prices[1])
def run():
    p=fixture()
    a,b,c=p['short'],p['long'],p['prices']
    d=factors(a,b,c)
    flat=Q(1,1)/Q(106,100)
    out=dict(base=one(p,p['base_bp']),higher=one(p,p['alternative_bp']),
             factors=d,forward=d[0]/d[1]-1,loan=present(p['loan'],d),
             holdings=replicate(a,b,c,p['loan']),recovery=[present(s,d) for s in (a,b)],
             wrong_long=present(b,[d[0],flat**2]),wrong_short=present(a,[flat,flat**2]),
             wrong_loan=present(p['loan'],[d[0],flat**2]))
    print(out)
    for k,v in out.items():
        if isinstance(v,Q):print(k,float(v))
    Path('evidence/price.json').write_text(json.dumps(out,indent=2,default=str))
if __name__=='__main__':run()
