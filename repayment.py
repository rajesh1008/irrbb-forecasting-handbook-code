"""One confirmed part repayment within coupon B. GBP, annual bp, Actual/360."""
from boundary_lab import D,DAY,interest
from pathlib import Path
import json
def inputs():
    loan,event=[json.loads(Path(f'fixtures/{k}.json').read_text()) for k in ('dates','repayment')]
    if loan['basis']!='Actual/360' or loan['currency']!='GBP' or event['coupon']!='B':
        raise ValueError('outside lab scope')
    period=next(x for x in loan['coupons'] if x['id']==event['coupon'])
    return loan,event,D(period['start']),D(period['stop'])
def price(ctx,clause='opening',policy='idle',lag=0):
    loan,event,a,z=ctx
    p,r=loan['loan_gbp'],event['amount_gbp']
    day=D(event['received'])
    if type(r)!=int or not 0<r<p or not a<=day<z:raise ValueError('part payment required inside period')
    if clause not in ('opening','close') or policy not in ('idle','placed','flat') or lag not in (0,1):
        raise ValueError('unsupported terms')
    reset=day+(clause=='close')*DAY
    place=day+lag*DAY
    if policy!='idle' and place<reset:raise ValueError('check simultaneous interest entitlements')
    paths=[]
    for j in (0,1):
        bp=loan['base_loan_bp']+j*loan['loan_move_bp']
        dep=loan['base_deposit_bp']+j*loan['deposit_move_bp']
        coupon=expense=income=0
        t=a
        while t<z:
            outstanding=p-r*(t>=reset)
            cash=r*(t>=day)
            if p-r*(t>=day)+cash!=loan['deposit_gbp']+loan['fixed_free_gbp']:
                raise ValueError('unfunded statement')
            coupon+=interest(outstanding,bp,t,t+DAY)
            income+=interest(cash if t>=place else 0,event[policy][j],t,t+DAY)
            expense+=interest(loan['deposit_gbp'],dep,t,t+DAY)
            t+=DAY
        paths.append(dict(principal_close=p-r,returned=r,coupon=coupon,placement=income,
                          expense=expense,net=coupon+income-expense))
    return dict(effective=str(reset),paths=paths,delta={k:paths[1][k]-paths[0][k] for k in paths[0]})
if __name__=='__main__':
    ctx=inputs()
    result={f'{c}-{p}-{l}':price(ctx,c,p,l) for c,p,l in [('opening','idle',0),('close','idle',0),
             ('opening','placed',0),('opening','placed',1),('opening','flat',0)]}
    Path('evidence/repayment.json').write_text(json.dumps(result,default=str,indent=2))
    for k,v in result.items():print(k,v['delta']['net'])
