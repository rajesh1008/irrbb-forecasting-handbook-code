"""V14.2. Synthetic residual claims after each annual settlement. Exact GBP."""
from fractions import Fraction as F
from pathlib import Path
import json,csv
def load():return json.loads(Path('fixtures/values14.json').read_text())
def canonical(z):return json.dumps(z,sort_keys=True,default=str,allow_nan=False)
def edge(phase,resource='reserve'):
    if phase not in ('before','after') or resource not in ('reserve','locked','new'):raise ValueError('declare settlement phase and financing')
    post=phase=='after'
    def legs(f):
        cash=102000 if not post and resource=='reserve' else 0
        old=0 if post else 102000
        new=(108800*f if resource=='locked' else F(102000)) if post and resource!='reserve' else F(0)
        return dict(receipt=106000*f,cash=cash,old=old,new=new,net=106000*f+cash-old-new)
    a,b=map(legs,[F(15,16),F(9,10)])
    return dict(phase=phase,resource=resource,base=a,changed=b,delta=b['net']-a['net'])
def schedule(d,term):
    for side,end,cp in [('loan',d['terms'][term],d['loan_coupon']),('funding',d['funding_end'],d['funding_coupon'])]:
        for j in range(1,end+1):
            yield side,j,cp+(d['principal'] if j==end else 0)
def price(d,term,i,scenario,phase):
    if phase not in ('before','after') or type(i)!=int or not 0<=i<len(d['dates']):raise ValueError('cut')
    if term not in d['terms'] or scenario not in d['scenarios']:raise ValueError('axis')
    p=d['prices_pence'];dates=d['dates']
    if len(p)!=len(dates) or any(type(x)!=int or x<=0 for x in p):raise ValueError('prices')
    rows=[];gross={'loan':[F(0),F(0)],'funding':[F(0),F(0)]}
    for side,j,amount in schedule(d,term):
        if j<i or (j==i and phase=='after'):continue
        base=F(p[j],p[i]);alt=base+F((j-i)*d['scenarios'][scenario],100)
        if alt<=0:raise ValueError('invalid changed price')
        rows.append([side,dates[j],amount,base,alt,amount*base,amount*alt])
        gross[side][0]+=amount*base;gross[side][1]+=amount*alt
    a,b=[v-w for v,w in zip(gross['loan'],gross['funding'])]
    key={k:d[k] for k in ('model','entity','currency','plan','curve','known_at','origin')}
    return dict(**key,term=term,projection=dates[i],phase=phase,horizon='remaining contracts',scenario=scenario,legs=rows,gross=gross,base=a,changed=b,delta=b-a)
def grid():
    d=load()
    return [price(d,t,i,s,'after') for t in d['terms'] for i in range(5) for s in d['scenarios']]
def check(rows):
    def key(z):return z['term'],z['projection'],z['scenario']
    want={key(z):canonical(z) for z in grid()}
    for row in rows:
        if want.pop(key(row),None)!=canonical(row):raise ValueError('duplicate or mismatch')
    if want:raise ValueError('missing')
def run():
    z=grid();check(z)
    Path('evidence/values14.json').write_text(json.dumps(dict(grid=z,boundary=[edge(p,r) for p in ('before','after') for r in ('reserve','locked','new')]),default=str,indent=2)+'\n')
    with open('evidence/values14.csv','w',newline='') as f:
        cols=[k for k in z[0] if k not in ('legs','gross')]
        w=csv.DictWriter(f,fieldnames=cols,extrasaction='ignore');w.writeheader();w.writerows(z)
    for row in z[::3]:print(*(row[k] for k in ('term','projection','base','changed','delta')),row['gross'])
if __name__=='__main__':run()
