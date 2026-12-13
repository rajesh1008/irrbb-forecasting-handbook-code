"""Conditional losses, hypothetical weights. No inferred distribution."""
from fractions import Fraction as F
from pathlib import Path
import json
from values14 import price,load
def describe(percent):
    if type(percent)!=int or not 0<=percent<=100:raise ValueError('whole percentage outside range')
    d=load()
    a,b=[-price(d,k,1,'lower_price','after')['delta'] for k in ('standard','extended')]
    w=F(percent,100);avg=a+(b-a)*w
    return dict(share_percent=percent,edges=[a,b],weighted_loss=avg,
        whole_contract_breach=(1-w)*int(a>1000)+w*int(b>1000),
        proportional_breach=int(avg>1000),extra_coupon_loss=b+2000*F(3,100))
if __name__=='__main__':
    Path('evidence/edges15.json').write_text(json.dumps([describe(i) for i in (0,10,30,50,70,90,100)],default=str,indent=2)+'\n')
