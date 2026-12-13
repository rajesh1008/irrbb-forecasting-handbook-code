"""One equal-year forward comparison. Additional lending fully funded, residual free."""
import json
from pathlib import Path
from fractions import Fraction as F
def inputs():
    return json.loads(Path('fixtures/growth.json').read_text())
def evaluate(p,offer):
    deposit,bp,fall=offer
    if not 0<=deposit<=p['advance'] or not 0<=fall<=bp or not 0<=p['cut']<=p['coupon']:
        raise ValueError('outside offer')
    values=[]
    for down in (0,1):
        gross=p['advance']*(p['coupon']-down*p['cut'])
        charge=deposit*(bp-down*fall)
        marginal=F(gross-charge,10000)
        if marginal.denominator!=1:raise ValueError('whole GBP expected')
        values.append(p['existing_base']-down*p['existing_loss']+int(marginal))
    base,stressed=values
    loss=base-stressed
    return dict(base=base,down=stressed,loss=loss,cap_margin=p['cap']-loss,
                floor_margin=stressed-p['minimum'],passes=loss<=p['cap'] and stressed>=p['minimum'])
def run():
    data={k:{name:evaluate(p,o) for name,o in p['offers'].items()} for k,p in inputs().items()}
    p=inputs()['group']
    data['quotes']={str(bp):evaluate(p,[p['advance'],bp,100]) for bp in range(200,251)}
    Path('evidence/growth.json').write_text(json.dumps(data,indent=2))
    print(data['group'],data['branch'])
if __name__=='__main__':run()
