"""Private two-entity management exercise. Translation is GBP per local unit."""
import json
from pathlib import Path
from fractions import Fraction as F
from span import instant
def load():
    return json.loads(Path('fixtures/consolidation.json').read_text())
def check(p,rows):
    if len(rows)!=2 or {x['entity'] for x in rows}!=set(p['mandate']) or p['months']!=12:
        raise ValueError('coverage or horizon')
    for x in rows:
        spec=p['mandate'][x['entity']]
        if any(x[k]!=spec[k] for k in ('id','origin','currency','curve')):raise ValueError('wrong local packet')
        if not instant(x['origin'])<=instant(x['known'])<=instant(p['group_cutoff']):raise ValueError('availability')
        if any(x[k]!=p[k] for k in ('projected','months','scenario')):raise ValueError('scope')
        if x['tickets']!=[spec['ticket']] or x['loans']!=spec['opening']+spec['growth']:raise ValueError('growth reconciliation')
        if p['curves'][x['curve']]['currency']!=x['currency']:raise ValueError('curve')
def local(r,c):
    if not 0<=c['locked_months']<=12 or len(c['market'])!=2:raise ValueError('curve shape')
    loans=r['loans']
    deposits=F(4*loans,5)
    out=[]
    for i in range(12):
        ref=c['market'][i//6]
        a=ref+c['loan_spread'];d=ref+c['deposit_offset']
        if i<c['locked_months']:a=c['market'][0]+c['loan_spread']
        b=F(loans*a-deposits*d,120000)
        up=F(loans*(a+c['move']*(i>=c['locked_months']))-deposits*(d+F(c['move']*c['beta_pct'],100)),120000)
        out.append([i+1,b,up,up-b])
    return dict(months=out,base=sum(x[1] for x in out),up=sum(x[2] for x in out),delta=sum(x[3] for x in out))
def translate(locals_,fx,up_fx=None):
    if up_fx is None:up_fx=fx
    if fx<=0 or up_fx<=0:raise ValueError('exchange quote')
    base=locals_['D1']['base']+fx*locals_['E1']['base']
    up=locals_['D1']['up']+up_fx*locals_['E1']['up']
    constant=locals_['D1']['delta']+fx*locals_['E1']['delta']
    currency=(up_fx-fx)*locals_['E1']['up']
    if up-base!=constant+currency:raise AssertionError('translation')
    return dict(base=base,up=up,delta=up-base,constant=constant,currency=currency)
def consolidate(p,rows):
    check(p,rows)
    loc={r['entity']:local(r,p['curves'][r['curve']]) for r in rows}
    fx=F(p['gbp_per_eur'])
    group=translate(loc,fx)
    return dict(entities=loc,group=group,meets=group['delta']>=p['threshold'])
def run():
    p=load()
    d,old,e=p['returns']
    result=consolidate(p,[d,e])
    result['fx_case']=translate(result['entities'],F('0.8'),F('0.75'))
    result['unsafe_old']=translate(dict(result['entities'],E1=local(old,p['curves'][old['curve']])),F('0.8'))
    result['holds']={}
    for tag,r in [('stale',old),('late',dict(e,known='2026-03-31T18:01Z')),('duplicate',dict(e,loans=120000000,tickets=['E20']*2))]:
        try:consolidate(p,[d,r])
        except ValueError as err:result['holds'][tag]=str(err)
        else:raise AssertionError(tag)
    print(result['group'],result['fx_case'],result['unsafe_old'])
    Path('evidence/consolidation.json').write_text(json.dumps(result,default=str,indent=2))
if __name__=='__main__':run()
