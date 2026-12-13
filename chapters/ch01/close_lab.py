"""Private single-analyst desk. All judgements and approvals are simulations."""
import csv, hashlib, json, html
from pathlib import Path
from fractions import Fraction as F
from datetime import date
def fixture():
    return json.loads(Path('fixtures/local.json').read_text())
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def whole(x):
    if x.denominator!=1: raise ValueError("rounding rule required")
    return int(x)
def calculate(p):
    expected=fixture()
    if p.keys()!=expected.keys() or any(p[k]!=v for k,v in
           dict(basis='equal twelfths',currency='GBP',first_month='2026-04',entity='ASH',origin='2026-03-31T18:00:00Z').items()):
        raise ValueError('scope')
    if not isinstance(p['plan'],str) or not p['plan'].strip(): raise ValueError('plan')
    if any(type(p[k])!=int for k in p if k.endswith(('_m','_bp','months'))): raise ValueError('units')
    a,d,f=[p[k+'_m'] for k in ('loan','deposit','fixed')]
    if min(a,d,f)<=0 or a!=d+f: raise ValueError('balance')
    if not 0<=p['locked_months']<=12: raise ValueError('reset')
    rows=[]
    for m in range(12):
        base=whole(F(100*(a*p['loan_bp']-d*p['deposit_bp']-f*p['fixed_bp']),12))
        asset=whole(F(a*100*p['loan_move_bp'],12)) if m>=p['locked_months'] else 0
        expense=whole(F(d*100*p['deposit_move_bp'],12))
        period=date(2026+(m+3)//12,(m+3)%12+1,1).isoformat()[:7]
        rows.append(dict(month=period,base=base,extra_income=asset,extra_cost=expense,
                         shock=base+asset-expense,change=asset-expense))
    totals={k:sum(row[k] for row in rows) for k in rows[0] if k!='month'}
    t=totals
    note=f"{p['plan']} | {p['locked_months']} locked months | Apr 2026 to Mar 2027 | Base GBP {t['base']:,} | Scenario GBP {t['shock']:,} | Conditional change GBP {t['change']:+,}"
    return dict(inputs=p.copy(),rows=rows,totals=totals,note=note)
def oracle(p):
    # Full-year change via balance-years, independent of monthly arithmetic.
    return F(p['loan_m']*p['loan_move_bp']*100*(12-p['locked_months']),12)-p['deposit_m']*p['deposit_move_bp']*100
def review(target,copy):
    if target!=calculate(target['inputs']):raise ValueError('invalid target')
    return [k for k in ('inputs','rows','totals','note') if copy.get(k)!=target[k]]
def decide(old,target,observed,role,authorised_digest):
    bad=review(target,observed)
    trusted=role=='treasurer' and authorised_digest==digest(target)
    active=target if trusted and not bad else old
    return {'mismatches':bad,'matched_authority':trusted,'active':active['inputs']['plan'],
            'active_digest':digest(active),'status':'simulated switch' if active is target else 'hold'}
def render(bundle):
    rows=bundle['rows']
    head=''.join('<th>'+x.replace('_',' ')+'</th>' for x in rows[0])
    data=''.join('<tr>'+''.join('<td>'+str(v)+'</td>' for v in r.values())+'</tr>' for r in rows)
    return ('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>Ashford local review</title><style>body{font:1rem/1.6 system-ui;max-width:54rem;margin:4% auto;padding:1rem;color:#173552}section{overflow:auto}th{background:#10485a;color:white}td,th{text-align:right;padding:.35rem}tr:nth-child(even){background:#dff3ed}table{width:100%}small{overflow-wrap:anywhere}</style>'
        '<h1>Ashford · private simulation</h1><p>31 March 2026 close · GBP · equal months · review copy</p><h2>'+html.escape(bundle['note'])+'</h2>'
        '<section><table><tr>'+head+'</tr>'+data+'</table></section><small>Package SHA-256 '+digest(bundle)+'</small></html>')
def run():
    out=Path('evidence/local');out.mkdir(exist_ok=True)
    a=calculate(fixture());b=calculate(dict(fixture(),plan='A2',locked_months=3))
    for p in (a,b):
        assert oracle(p['inputs'])==p['totals']['change']
        root=out/p['inputs']['plan']
        root.with_suffix('.json').write_text(json.dumps(p,indent=2))
        root.with_suffix('.html').write_text(render(p),encoding='utf-8')
        with root.with_suffix('.csv').open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=p['rows'][0]); w.writeheader();w.writerows(p['rows'])
        print(p['note'])
    old=json.loads((out/'A1.json').read_text())
    new=json.loads((out/'A2.json').read_text())
    trace={label:decide(a,b,copy,role,token) for label,copy,role,token in [
        ('old_copy',old,'treasurer',digest(b)),('old_note',dict(new,note=old['note']),'treasurer',digest(b)),
        ('old_approval',new,'treasurer',digest(a)),('self_approval',new,'analyst',digest(b)),
        ('recovered',new,'treasurer',digest(b))]}
    (out/'trace.json').write_text(json.dumps(trace,indent=2))
if __name__=='__main__':run()
