"""Reconcile a two-year loan to realised first cash and remaining value."""
import json,price,roll
from pathlib import Path
from fractions import Fraction as Q

def load():
    return json.loads(Path('fixtures/defence.json').read_text())
def examine(p):
    if (p['unit'],p['opening'],p['first'],p['last'])!=('GBP','2027-03-31','2028-03-31','2029-03-31'):
        raise ValueError('scope')
    d1,d2=price.factors(p['short'],p['long'],[Q(a,100) for a in p['prices_pence']])
    rows=roll.stream(p['principal'],p['rate_bp'],p['repay'])
    x,y=[a['total'] for a in rows]
    opening=price.present([x,y],(d1,d2))
    rolled=opening/d1
    old=rolled-x
    current=price.discount(y,p['new_bp'])
    gain=current-old
    receipt,final=map(Q,p['recorded'])
    reported=receipt+price.discount(final,p['new_bp'])
    errors=[]
    if receipt!=x:errors.append('first payment')
    if final!=y:errors.append('remaining right')
    return dict(schedule=rows,factors=[d1,d2],forward=d1/d2-1,opening=opening,
        rolled=rolled,implied_remaining=old,current=current,combined=x+current,
        carry=rolled-opening,gain=gain,total_change=x+current-opening,
        reported=reported,errors=errors,review=gain>=Q(p['minimum_gain_pence'],100),
        usable=not errors)
def run():
    p=load()
    cases={'agreed':p,'offset':p|dict(recorded=['28.20','104.95']),
        'N':p|dict(principal=150,rate_bp=400,repay=50,new_bp=800,recorded=['56','104']),
        'O':p|dict(principal=150,rate_bp=400,repay=30,new_bp=400,recorded=['36','124.8'])}
    out={k:examine(q) for k,q in cases.items()}
    for k,v in out.items():print(k,{a:round(float(b),5) for a,b in v.items() if isinstance(b,Q)},v['errors'])
    Path('evidence/defence.json').write_text(json.dumps(out,default=str,indent=2))
if __name__=='__main__':run()
