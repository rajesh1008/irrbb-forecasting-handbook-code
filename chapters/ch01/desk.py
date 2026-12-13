"""One synthetic plan. Run from the project root. All outputs stay local."""
import csv, json, sqlite3, hashlib, html
from datetime import date,datetime
from decimal import Decimal as D
from fractions import Fraction as F
from pathlib import Path
from copy import deepcopy
OUT=Path("evidence")
OUT.mkdir(exist_ok=True)
def save(name,obj):
    (OUT/name).write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n',encoding='utf-8')
def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True).encode()).hexdigest()
def inputs():
    with open("fixtures/tape.csv",newline="") as f:
        return json.loads(Path("fixtures/plan.json").read_text()),list(csv.DictReader(f))
def freeze_plan(plan,rows):
    when=datetime.fromisoformat(plan['origin_at'])
    if when.tzinfo is None: raise ValueError("cutoff timezone missing")
    if len(set(r['position_id'] for r in rows))!=len(rows): raise ValueError("duplicate ID")
    if len(rows)!=3 or {r['side'] for r in rows}!={'loan','deposit','other'}: raise ValueError("incomplete funding packet")
    positions={}
    for r in rows:
        if any(r[k]!=plan[k] for k in ['entity_id','currency','plan']): raise ValueError("scope mismatch")
        if not r['position_id'] or not all(r.values()): raise ValueError("blank field")
        if datetime.fromisoformat(r['known_at'])>when: raise ValueError("future information")
        if not date.fromisoformat(r['origination'])<=date.fromisoformat(r['effective'])==when.date(): raise ValueError("wrong effective date")
        p,rate,lag=map(int,(r['principal_m'],r['rate_bp'],r['reset_month']))
        if p<=0 or lag<0 or (r['side']=='other' and rate!=0): raise ValueError("invalid fixture")
        positions[r['side']]=(p,rate,lag)
    if positions['loan'][0]!=positions['deposit'][0]+positions['other'][0]: raise ValueError("funding gap")
    if plan['balance_policy']!='maintain' or plan['currency']!='GBP': raise ValueError("unsupported policy or unit")
    return positions,digest([plan,rows])
def project_book(plan,pos):
    # Growth financed 80/20 in this case. Existing balances replaced on identical terms.
    for day,amount in sorted(plan['snapshots'].items()):
        if date.fromisoformat(day)<=datetime.fromisoformat(plan['origin_at']).date() or amount<=0: raise ValueError("projection")
        scale=F(amount,pos['loan'][0])
        yield day,{k:(p*scale,r,l) for k,(p,r,l) in pos.items()}
def accrual(book,months,move,beta):
    if months<=0: raise ValueError("empty interval")
    total=F()
    for month in range(months):
        for side,(principal,rate,lag) in book.items():
            change={'loan':move,'deposit':F(move*beta,100),'other':0}[side] if month>=lag else 0
            sign=1 if side=='loan' else -1
            total+=sign*F(principal)*(rate+change)*100/12
    if total.denominator!=1: raise ValueError("requires explicit rounding policy")
    return int(total)
def value_base_and_shocks(plan,books,model):
    for day,book in books:
        for months in plan['risk_months']:
            for sc,move in plan['shocks_bp'].items():
                yield (day,months,sc,'NII',accrual(book,months,0,0),accrual(book,months,move,plan['betas'][model]))
def compare_challenger(db):
    # Materiality is an investigation trigger only.
    pairs=db.execute("""SELECT a.projection_date,a.risk_horizon,a.scenario_id,
       a.delta_gbp,b.delta_gbp FROM result a JOIN result b
       USING(plan,projection_date,risk_horizon,scenario_id,metric_id,baseline_id,curve_set,scenario_set)
       WHERE a.model_id='M1' AND b.model_id='M2'""").fetchall()
    if len(pairs)!=8: raise ValueError("comparison incomplete")
    return [list(r)+[r[4]-r[3],abs(r[4]-r[3])>=75000] for r in pairs]
def seed():
    plan,rows=inputs()
    pos,sha=freeze_plan(plan,rows)
    db=sqlite3.connect(':memory:')
    db.row_factory=sqlite3.Row
    db.executescript(Path("schema.sql").read_text())
    db.execute("INSERT INTO plan VALUES(:plan,:origin_at,:entity_id,:currency,:balance_policy)",plan)
    db.executemany("INSERT INTO position VALUES(:plan,:position_id,:side,:principal_m,:rate_bp,:reset_month,:origination,:effective,:known_at)",rows)
    db.executemany("INSERT INTO snapshot VALUES(?,?,?)",[(plan['plan'],d,p) for d,p in plan['snapshots'].items()])
    db.executemany("INSERT INTO shock VALUES(?,?,?)",[(plan['scenario_set'],s,b) for s,b in plan['shocks_bp'].items()])
    books=list(project_book(plan,pos))
    for model,beta in plan['betas'].items():
        cube='C'+model[1:]
        db.execute("INSERT INTO cube VALUES(?,?,?,?,?,?,?,?)",(cube,plan['plan'],model,plan['curve_set'],plan['scenario_set'],plan['baseline_id'],beta,sha))
        for values in value_base_and_shocks(plan,books,model):
            db.execute("INSERT INTO cell VALUES(?,?,?,?,?,?,?,?,?)",(cube,plan['plan'],plan['scenario_set'],*values))
    return db
def stage_extract(db,cube):
    rows=[dict(r) for r in db.execute('SELECT * FROM result WHERE cube_id=? ORDER BY projection_date,risk_horizon,scenario_id',(cube,))]
    if len(rows)!=8: raise ValueError("wrong extract size")
    file=OUT/(cube+'.csv')
    with file.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]); w.writeheader(); w.writerows(rows)
    with file.open(newline='') as f:
        parsed=list(csv.DictReader(f))
    for r in parsed:
        for key in ['risk_horizon','base_gbp','shock_gbp','delta_gbp']: r[key]=int(r[key])
    if parsed!=rows: raise ValueError("round trip")
    return {'cube':cube,'extract':'X'+cube[1:],'workbook':'W'+cube[1:],'rows':parsed,
            'commentary':[sentence(x) for x in parsed]}
def sentence(x):
    return ("{cube_id} · {model_id} · {projection_date} close, next {risk_horizon} months. "
            "{scenario_id} versus {baseline_id}. Base £{base_gbp:,}, scenario £{shock_gbp:,}, "
            "conditional change £{delta_gbp:+,}.").format(**x)
ROLES=('treasury','executive')
def verify_served_cells(target,views):
    bad=[]
    for role in ROLES:
        for view in ('chart','commentary'):
            actual=views.get((role,view))
            if actual!=deliver(target,view): bad.append(role+'/'+view)
    return bad
def deliver(pack,view):
    return {k:deepcopy(v) for k,v in pack.items() if k in ('cube','extract','workbook',{'chart':'rows','commentary':'commentary'}[view])}
def simulate(db,old,new,case='stale',approver='controller'):
    # Parallel candidate preview paths. The public pointer always addresses a single bundle.
    log=['P1 frozen','books balanced','pairs valued','comparison reviewed','staged','HTTP 202','queued']
    failed=case=='failed'
    log.append('failed' if failed else 'complete')
    views={}
    for role in ROLES:
        for view in ('chart','commentary'):
            stale=failed or (case=='stale' and role=='executive') or (case=='blind' and role=='treasury' and view=='commentary')
            v=deliver(old if stale else new,view)
            if case=='wrong_cell' and role=='executive' and view=='chart': v['rows'][0]['delta_gbp']+=1
            views[role,view]=v
            db.execute("INSERT INTO receipt VALUES(?,?,?,?,?,?,?)",(case+'-'+role+'-'+view,v['cube'],role,v['workbook'],v['extract'],view,digest(v)))
    bad=verify_served_cells(new,views)
    if case=='correction': log.append('curve revision arrived, invalidate candidate')
    ok=not failed and not bad and case!='correction' and approver=='controller'
    active=new if ok else old
    log.append('released' if ok else 'pending')
    return dict(case=case,events=log,failed_views=bad,review_role=approver,active=active['cube'],active_hash=digest(active),observations={r+'/'+v:x['cube'] for (r,v),x in views.items()})
def dashboard(pack):
    def table(head,rows):
        return '<table><tr>'+''.join('<th>'+h+'</th>' for h in head)+'</tr>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</table>'
    rows=pack['rows']
    h="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Close review</title>
<style>body{font:1rem/1.55 system-ui;color:#132e47;margin:4% auto;padding:0 4%;max-width:54rem}th{background:#123553;color:white}td,th{padding:.42rem;text-align:right}tr:nth-child(odd){background:#e1f2ed}section{overflow:auto}h2{color:#076555}table{width:100%;border-collapse:collapse}</style>
<h1>Domestic treasury · Synthetic review</h1><p>P1 · 31 March 2026, 18:00 UTC · D1 · maintain · GBP · flat baseline · ±100 bp · candidate preview, no publication authority</p>"""
    h+='<h2>'+pack['cube']+' / '+rows[0]['model_id']+' · Earnings levels (£)</h2><section>'+table(['Close','Months','Shock','Base','Scenario'],[(r['projection_date'],r['risk_horizon'],r['scenario_id'],f"{r['base_gbp']:,}",f"{r['shock_gbp']:,}") for r in rows])+'</section>'
    h+='<h2>Conditional changes (£)</h2><section>'+table(['Close','Months','Down','Up'],[(r['projection_date'],r['risk_horizon'],f"{r['delta_gbp']:+,}",f"{s['delta_gbp']:+,}") for r,s in zip(rows[::2],rows[1::2])])+'</section><h2>Commentary</h2>'
    (OUT/(pack['cube']+'.html')).write_text(h+''.join('<p>'+html.escape(line)+'</p>' for line in pack['commentary'])+'</html>',encoding='utf-8')
def run():
    db=seed()
    save("comparison.json",compare_challenger(db))
    old,new=[stage_extract(db,c) for c in ['C1','C2']]
    for pack in (old,new): dashboard(pack)
    save("release.json",[simulate(db,old,new,case) for case in ('stale','failed','blind','wrong_cell','correction','recovered')])
    save("receipts.json",[dict(x) for x in db.execute("SELECT * FROM receipt")])
    save("query_input.json",{k:v for k,v in new['rows'][3].items() if ':'+k in Path('query.sql').read_text()})
    data=db.execute(Path('query.sql').read_text(),new['rows'][3]).fetchall()
    assert len(data)==1 and data[0]['delta_gbp']==600000
    save('query_output.json',dict(data[0]))
    db.commit()
    with sqlite3.connect(OUT/'review.sqlite') as target: db.backup(target)
    db.close()
if __name__=='__main__': run()
