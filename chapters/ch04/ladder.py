"""Annual effective spot yields. Two dated receipts and funding payments."""
from fractions import Fraction as F
from pathlib import Path
from datetime import date
import json

def load():
    return json.loads(Path('fixtures/ladder.json').read_text())

def value(p,rates):
    anchor=date.fromisoformat(p['as_of'])
    if p['unit']!='GBP' or p['dates']!=[anchor.replace(year=anchor.year+i).isoformat() for i in (1,2)]:
        raise ValueError('annual date grid')
    if len(rates)!=2 or any(type(i)!=int or i<=-10000 for i in rates):
        raise ValueError('two valid annual spots')
    if any(len(p[k])!=2 or any(type(x)!=int or x<0 for x in p[k]) for k in ('asset','funding')):
        raise ValueError('unsigned GBP')
    rows=[]
    for i,(day,a,b,bp) in enumerate(zip(p['dates'],p['asset'],p['funding'],rates),1):
        d=F(10000,10000+bp)**i
        rows.append(dict(day=day,net=a-b,factor=d,amount=(a-b)*d))
    return dict(rows=rows,total=p['cash']+sum(x['amount'] for x in rows))

def compare(p):
    vals={k:value(p,v) for k,v in p['rates_bp'].items()}
    for v in vals.values():
        v['change']=v['total']-vals['base']['total']
        v['pass']=v['change']>=F(p['floor_pence'],100)
    return vals

def run():
    p=load()
    results=compare(p)
    for k,v in results.items():print(k,*[float(x['amount']) for x in v['rows']],float(v['total']),float(v['change']),v['pass'])
    Path('evidence/ladder.json').write_text(json.dumps(results,default=str,indent=2))
if __name__=='__main__':run()
