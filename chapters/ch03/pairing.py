"""Compare exactly two authorised roles on one explicit annual basis."""
from pathlib import Path
import json
from fractions import Fraction as F
import windows
def load():
    return json.loads(Path('fixtures/pair.json').read_text())
def annual(leg,shock):
    amount,bp,move=leg
    return F(amount*(bp+move*shock),10000)
def levels(p,w):
    if p['loan'][0]!=p['deposits'][0]+p['free']:raise ValueError('funding')
    if p['currency']!='GBP' or p['unit']!='GBP':raise ValueError('unsupported basis')
    strip=windows.matrix(w)['projected_forward']
    base=strip['total']
    rest=base-annual(p['loan'],0)+annual(p['deposits'],0)
    key=dict(p,origin=w['origin'],close=w['projected'],months=[r[0] for r in strip['months']],measure='earned NII')
    out=[]
    for up,role in enumerate(['base','shock']):
        value=annual(p['loan'],up)-annual(p['deposits'],up)+rest
        if value.denominator!=1:raise ValueError('sub-pound output')
        out.append(dict(key=json.loads(json.dumps(key)),role=role,gbp=int(value)))
    return out
def compare(rows,expected):
    if len(rows)!=2 or {r['role'] for r in rows}!={'base','shock'}:raise ValueError('pair roles')
    if any(r['key']!=expected for r in rows):raise ValueError('basis mismatch')
    if any(type(r['gbp'])!=int for r in rows):raise ValueError('whole GBP required')
    amounts={r['role']:r['gbp'] for r in rows}
    return amounts['shock']-amounts['base']
def run():
    w=windows.load()
    p=load()
    a,b=levels(p,w)
    out={'pair':[a,b],'difference':compare([a,b],a['key']),'rejects':{}}
    for k in ['rolling','origin_forward']:
        r=windows.matrix(w)[k]
        wrong=dict(a,key=dict(a['key'],months=[x[0] for x in r['months']]),gbp=r['total'])
        try:compare([wrong,b],a['key'])
        except ValueError as e:out['rejects'][k]=dict(row=wrong,unsafe=b['gbp']-wrong['gbp'],reason=str(e))
        else:raise AssertionError(k)
    variant=levels(dict(p,deposits=[80000000,200,75],model='parallel-equal-2'),w)
    out.update(variant=variant,variant_difference=compare(variant,variant[0]['key']))
    Path('evidence/pair.json').write_text(json.dumps(out,indent=2))
    print(out['difference'],out['variant_difference'])
if __name__=='__main__':run()
