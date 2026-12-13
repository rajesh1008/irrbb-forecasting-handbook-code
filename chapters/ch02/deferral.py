"""Two price paths from 1 July. Loan fixing unchanged, activation deferred, cash idle."""
from repayment import inputs,DAY
from fractions import Fraction as F
from pathlib import Path
import csv
def calculate(ctx,reset):
    l,e,a,z=ctx
    if not a<=reset<=z:raise ValueError('reset outside interval')
    levels=[]
    for up in (False,True):
        income=cost=0
        day=a
        while day<z:
            p=l['loan_gbp']-e['amount_gbp']*(str(day)>=e['received'])
            bp=l['base_loan_bp']+l['loan_move_bp']*(up and day>=reset)
            income+=p*bp
            cost+=l['deposit_gbp']*(l['base_deposit_bp']+up*l['deposit_move_bp'])
            day+=DAY
        levels.append((F(income,3600000),F(cost,3600000)))
    asset=levels[1][0]-levels[0][0]
    extra=levels[1][1]-levels[0][1]
    return dict(reset=str(reset),flat=levels[0][0],raised=levels[1][0],asset=asset,extra_cost=extra,net=asset-extra)
def sweep():
    ctx=inputs()
    return [calculate(ctx,ctx[2]+n*DAY) for n in range((ctx[3]-ctx[2]).days+1)]
if __name__=='__main__':
    rows=sweep()
    with open('evidence/deferral.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    print(len(rows),'dates',[(r['reset'],str(r['net'])) for r in rows if -1000<r['net']<1000])
