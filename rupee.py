"""Equal months, two loan classes. Only for the teaching management test."""
from fractions import Fraction as F
from pathlib import Path
import json
from windows import month,label
def load():
    return json.loads(Path('fixtures/rupee.json').read_text())
def evaluate(p):
    if p['use']!='management' or p['unit']!='INR':raise ValueError('outside mandate')
    if (p['origin'],p['projection'])!=('2026-03-31T17:00:00+05:30','2027-03-31'):raise ValueError('date scope')
    for k in ('loans','initial','deposit','free','lock','loan_bp','deposit_bp','rise','pass_bp'):
        if type(p[k])!=int or p[k]<0:raise ValueError(k)
    a,d,f=p['loans'],p['deposit'],p['initial']
    if a!=d+p['free'] or not 0<=f<=a or p['lock']>12:raise ValueError('book')
    gates=dict(p['checks'])
    if not gates or len(gates)!=len(p['checks']) or any(type(t)!=int or not 1<=t<=12 or type(x)!=int for t,x in p['checks']):raise ValueError('limits')
    rows=[];at={}
    for i in range(1,13):
        paying=f if i<=p['lock'] else a
        b=F(a*p['loan_bp']-d*p['deposit_bp'],120000)
        extra=F(paying*p['rise'],120000)
        cost=F(d*p['pass_bp'],120000)
        rows.append(dict(month=label(month(p['projection'])+i),repriced=paying,base=b,credit=extra,expense=cost,up=b+extra-cost))
        if i in gates:
            base=sum(v['base'] for v in rows)
            up=sum(v['up'] for v in rows)
            at[i]=dict(base=base,up=up,delta=up-base,minimum=gates[i],room=up-base-gates[i])
    return dict(rows=rows,at=at,refer=all(x['room']>=0 for x in at.values()))
def direct(p,h):
    # Compute the total change from two independent lengths of exposure.
    early=p['initial']*h
    late=(p['loans']-p['initial'])*max(0,h-p['lock'])
    return F((early+late)*p['rise']-p['deposit']*p['pass_bp']*h,120000)
def variants():
    p=load()
    j=dict(p,case='J',initial=300000000,lock=4,pass_bp=80,checks=[[6,-1000000],[12,1000000]])
    k=dict(j,case='K',initial=500000000,lock=8,pass_bp=70,checks=[[3,-100000],[12,1000000]])
    return dict(R=p,delay=dict(p,lock=9),J=j,K=k)
def run():
    out={k:evaluate(v) for k,v in variants().items()}
    out['alternatives']=[dict(lock=i,annual=direct(load()|{'lock':i},12)) for i in range(13)]
    for k in variants():print(k,out[k]['at'],out[k]['refer'])
    Path('evidence/rupee.json').write_text(json.dumps(out,default=str,indent=2))
if __name__=='__main__':run()
