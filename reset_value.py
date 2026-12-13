"""Two hypothetical final coupons on an otherwise identical contract."""
import json
from fractions import Fraction as F
from pathlib import Path
import ladder

def case(p,key,mode,gap_bp=0):
    if mode not in ('fixed','reset') or type(gap_bp)!=int or (mode=='fixed' and gap_bp):
        raise ValueError('coupon terms')
    if p['asset']!=[0,80] or p['rates_bp']['base']!=[500,500]:
        raise ValueError('exercise scope')
    q=ladder.value(p,p['rates_bp'][key])
    d,e=(x['factor'] for x in q['rows'])
    e0=F(400,441)
    rate=F(1,20) if mode=='fixed' else d/e-1-F(gap_bp,10000)
    if rate<=-1:raise ValueError('non-positive redemption')
    coupon=80*rate
    total=q['total']+coupon*e
    origin=ladder.value(p,[500,500])['total']+4*e0
    price=q['total']+4*e-origin
    payment=(coupon-4)*e0
    cross=(coupon-4)*(e-e0)
    if price+payment+cross!=total-origin:raise AssertionError('bridge')
    return dict(rate=rate,coupon=coupon,total=total,change=total-origin,price=price,payment=payment,
                interaction=cross,passes=total-origin>=F(p['floor_pence'],100))
if __name__=='__main__':
    p=ladder.load()
    output={m:{k:case(p,k,m) for k in p['rates_bp']} for m in ('fixed','reset')}
    output['gap']={k:case(p,'twist','reset',k) for k in (100,200,217,218,220)}
    Path('evidence/reset_value.json').write_text(json.dumps(output,indent=2,default=str))
    for k,v in output['gap'].items():print(k,float(v['change']),v['passes'])
    print({k:float(v) for k,v in output['reset']['twist'].items()})
