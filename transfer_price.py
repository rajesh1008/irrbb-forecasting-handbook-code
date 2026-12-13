"""Synthetic bilateral loan sale. Equal contractual months. No fees."""
from fractions import Fraction as F
from pathlib import Path
import json

def settle(months,quote,kind,unit,rate_bp=600):
    if type(months)!=int or not 0<=months<12 or type(rate_bp)!=int or rate_bp<=-10000:
        raise ValueError('outside annual term')
    if kind not in ('excluding','including') or unit not in ('per100','GBP'):
        raise ValueError('missing price convention')
    if type(quote) not in (int,F) or quote<0:raise ValueError('exact positive quote or zero')
    amount=quote*F(80,100) if unit=='per100' else quote
    accrued=F(4*months,12)
    fair=84/(1+F(rate_bp*(12-months),120000))
    cash=amount+accrued if kind=='excluding' else amount
    return dict(months=months,accrued=accrued,cash=cash,fair=fair,minimum_per100=(fair-accrued)*F(5,4),
                excess=cash-fair,covers=cash>=fair)

if __name__=='__main__':
    res=[settle(m,F('99.50'),'excluding','per100') for m in range(12)]
    for q in res:print(q['months'],*[round(float(v),6) for v in list(q.values())[1:]])
    Path('evidence/transfer_price.json').write_text(json.dumps(res,default=str,indent=2))
