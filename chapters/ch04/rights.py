"""Retained coupon, pounds, equal first half then a separate simple ACT/365 deposit."""
import json
from pathlib import Path
from datetime import date,timedelta
from fractions import Fraction as F

def packet():
    return json.loads(Path('fixtures/rights.json').read_text())
def split(p):
    ref=dict(case='R9',unit='GBP',sale='2029-09-30',due='2030-03-31',principal=80,coupon=4,
             collector='buyer',coupon_owner='seller',principal_owner='buyer',basis='total cash',
             accrued_extra=0,rate_bp=600)
    if set(p)!=set(ref)|{'lag_bp','lag_days','offer_pence'}:raise ValueError('fields')
    for k in ref:
        if p.get(k)!=ref[k]:raise ValueError('mandate '+k)
    for k in ('lag_days','offer_pence','lag_bp'):
        if type(p.get(k))!=int:raise ValueError(k)
    n=p['lag_days']
    if not 0<=n<=365 or p['offer_pence']<0 or p['lag_bp']<=-10000:raise ValueError('range')
    sale=p['sale']; due=p['due']
    when=(date.fromisoformat(due)+timedelta(days=n)).isoformat()
    q=F(p['offer_pence'],100)
    a=p['principal']; c=p['coupon']
    step=1+F(p['rate_bp'],20000)
    later=1+F(n*p['lag_bp'],3650000)
    flows=[]
    def post(day,kind,amount,factor):
        flows.append(dict(day=day,kind=kind,amount=amount,value=amount/factor))
    post(sale,'seller receives',q,F(1))
    post(sale,'buyer pays',-q,F(1))
    post(due,'buyer collects',a+c,step)
    post(when,'buyer remits',-c,step*later)
    post(when,'seller receives',c,step*later)
    original=(a+c)/step
    seller=sum(x['value'] for x in flows if x['kind'].startswith('seller'))
    buyer=sum(x['value'] for x in flows if x['kind'].startswith('buyer'))
    if seller+buyer!=original:raise AssertionError('missing or duplicate leg')
    return dict(ledger=flows,before=original,after=seller,buyer=buyer,
                margin=seller-original,required=original-flows[-1]['value'],
                covers=seller>=original,loss=c/step-flows[-1]['value'])
def run():
    p=packet()
    out={f'{q}-{n}':split(p|dict(offer_pence=q,lag_days=n)) for q in [7765,7768,7770] for n in [0,30,90,180]}
    out['latest']={}
    for q in [7765,7768,7770]:
        days=[i for i in range(366) if split(p|dict(offer_pence=q,lag_days=i))['covers']]
        out['latest'][q]=max(days,default=None)
    for k,v in out.items():
        if k!='latest':print(k,v['ledger'][-1]['day'],*[round(float(v[x]),7) for x in ('after','required','loss','margin')])
    print(out['latest'])
    Path('evidence/rights.json').write_text(json.dumps(out,default=str,indent=2))
if __name__=='__main__':run()
