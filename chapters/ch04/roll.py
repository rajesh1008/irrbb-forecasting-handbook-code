"""Fictional roll and two payment schedules. Exact pounds, ACT/365 simple delay only."""
from fractions import Fraction as F
from datetime import date
from pathlib import Path
import json,price

def inputs():
    p=price.fixture()
    r=json.loads(Path('fixtures/roll.json').read_text())
    return p,r

def check(p,r):
    dates=[date.fromisoformat(r[x]) for x in ('origin','as_of','end')]
    if not (dates[0]<dates[1]<dates[2]) or r['due']!=r['as_of']:
        raise ValueError('boundary')
    if [p[x] for x in ('anchor','first','second')]!=[d.isoformat() for d in dates]:
        raise ValueError('different curve dates')
    if p['unit']!=r['unit'] or r['unit']!='GBP' or not r['receipt_id']:
        raise ValueError('scope')
    if any((x.month,x.day,x.year)!=(3,31,2027+i) for i,x in enumerate(dates)):
        raise ValueError('exercise dates only')

def event(p,r,state,receipts,quote=None):
    check(p,r)
    if state not in ('before','paid','deferred'):raise ValueError('evidence missing')
    expected=[(r['receipt_id'],r['as_of'],p['loan'][0])] if state=='paid' else []
    if receipts!=expected:raise ValueError('receipt mismatch')
    d1,d2=price.factors(p['short'],p['long'],p['prices'])
    factor=d2/d1 if quote is None else price.discount(1,quote)
    later=p['loan'][1]*factor
    cash=sum(v for _,_,v in receipts)
    due=p['loan'][0] if state=='before' else 0
    claim=0
    if state=='deferred':
        when=date.fromisoformat(r['deferred'])
        days=(when-date.fromisoformat(r['as_of'])).days
        if not 0<days<=365 or when>=date.fromisoformat(r['end']):raise ValueError('delay')
        claim=price.discount(p['loan'][0],r['delay_bp'],F(days,365))
    return dict(factor=factor,loan=later+due,cash=cash,claim=claim,wealth=later+due+cash+claim)

def stream(principal,bp,first):
    if any(type(x)!=int for x in (principal,bp,first)) or not 0<=first<=principal or principal<=0:
        raise ValueError('principal split')
    balances=[principal,principal-first,0]
    rows=[]
    for opening,closing in zip(balances,balances[1:]):
        interest=F(opening*bp,10000)
        rows.append(dict(open=opening,repay=opening-closing,interest=interest,
                         total=opening-closing+interest,close=closing))
    return rows

def pair(p,r,a,b,rate,invest=0):
    check(p,r)
    asset=stream(p['principal'],p['base_bp'],a)
    debt=stream(p['principal'],r['funding_bp'],b)
    cash=asset[0]['total']-debt[0]['total']
    if type(invest)!=int or invest<0 or invest>cash:raise ValueError('unfunded placement')
    payment=F(invest*106,100) # contract fixed at 6% under either quote
    x=price.discount(asset[1]['total'],rate)
    y=-price.discount(debt[1]['total'],rate)
    z=price.discount(payment,rate)
    return dict(cash=cash-invest,asset=x,debt=y,placement=z,net=x+y+z,wealth=x+y+z+cash-invest)

def run():
    p,r=inputs()
    d=price.factors(p['short'],p['long'],p['prices'])
    paid=[(r['receipt_id'],r['as_of'],p['loan'][0])]
    out={s:event(p,r,s,paid if s=='paid' else []) for s in ['before','paid','deferred']}
    out['new']=event(p,r,'paid',paid,r['quote_bp'])
    out['stale']=p['loan'][1]*d[1]
    out['opening']=price.present(p['loan'],d)
    out['split']=stream(100,500,r['asset_return'])
    out['split_price']=price.present([x['total'] for x in out['split']],d)
    out['rejected']={}
    for k,rows in [('duplicate',paid*2),('missing',[])]:
        try:event(p,r,'paid',rows)
        except ValueError as e:out['rejected'][k]=str(e)
        else:raise AssertionError(k)
    out['pairs']={}
    for b,i in [(b,0) for b in r['funding_return']]+[(0,40)]:
        u=r['quote_bp']
        v,w=[pair(p,r,r['asset_return'],b,t,i) for t in (u,u+r['rise_bp'])]
        out['pairs'][f'{b}/{i}']=dict(base=v,higher=w,delta=w['wealth']-v['wealth'])
    Path('evidence/roll.json').write_text(json.dumps(out,indent=2,default=str))
    for k,v in out.items():
        if k=='pairs':
            for tag,t in v.items():print(tag,*[float(t[n]['wealth']) for n in ('base','higher')],float(t['delta']))
        elif isinstance(v,dict) and 'wealth' in v:print(k,{x:round(float(y),7) for x,y in v.items()})
        elif isinstance(v,F):print(k,float(v))

def amend(amount,quote,fee=F(1,2)):
    if type(amount)!=int or not 0<amount<=100 or fee<0:raise ValueError('terms')
    return amount-fee-price.discount(amount*F(105,100),quote)

if __name__=='__main__':
    run()
    grid=[dict(early=a,bp=q,net=amend(a,q)) for a in range(1,101) for q in [400,500,600,632,633]]
    Path('evidence/amend.json').write_text(json.dumps(grid,default=str,indent=1))
