"""V14.1 One receipt, one obligation, common remaining date. Exact GBP."""
from fractions import Fraction as F
from pathlib import Path
import json
def value(first=F(96,100),last=F(90,100),stress=F(90,100)):
    if any(type(x) not in (int,F) or x<=0 for x in (first,last,stress)):raise ValueError('positive exact prices')
    f=F(last,first)
    def legs(k):return [106000*k,102000*k,4000*k]
    origin,base,changed=map(legs,(last,f,stress))
    if [v*first for v in base]!=origin:raise ArithmeticError('replication')
    return dict(dates=['2027-12-31','2028-12-31','2029-12-31'],currency='GBP',order=['receipt','obligation','net'],handover_price=first,final_price=last,forward=f,shock=stress,origin=origin,base=base,changed=changed,delta=[a-b for a,b in zip(changed,base)],rate_move_bp=10000*(F(1,stress)-F(1,f)))
if __name__=='__main__':
    Path('evidence/handover14.json').write_text(json.dumps(value(),default=str,indent=2)+'\n')
