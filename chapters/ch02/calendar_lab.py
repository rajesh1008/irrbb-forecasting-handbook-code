"""Synthetic schedule. Daily accrual, month-end deposit payments, cash receipts at end of day."""
from datetime import date,timedelta
from fractions import Fraction as F
import csv,json
from pathlib import Path
D=date.fromisoformat
day=timedelta(days=1)
def fixture():
    return json.loads(Path('fixtures/dates.json').read_text())
def validate(p):
    if p['basis']!='Actual/360' or p['currency']!='GBP':raise ValueError('scope')
    if p['loan_gbp']!=p['deposit_gbp']+p['fixed_free_gbp']:raise ValueError('funding')
    if not D(p['signed'])<=D(p['origin'])<D(p['draw'])<=D(p['shock'])<=D(p['end']):raise ValueError('dates')
    cursor=D(p['draw']); ids=set()
    for c in p['coupons']:
        f,s,e,t=[D(c[k]) for k in ('fix','start','stop','pay')]
        if c['id'] in ids or not D(p['signed'])<=f<=s<e<=t or s!=cursor:raise ValueError('schedule')
        ids.add(c['id']);cursor=e
    if cursor!=D(p['end']):raise ValueError('coverage')
def daily(p,stressed):
    validate(p)
    shock=D(p['shock'])
    t=D(p['draw']);end=D(p['end']);last=max(D(c['pay']) for c in p['coupons'])
    due={c['id']:F() for c in p['coupons']}
    payable=F();rows=[]
    while t<=last:
        income=expense=received=paid=F()
        for c in p['coupons']:
            k=c['id']
            if D(c['start'])<=t<D(c['stop']):
                bp=p['base_loan_bp']+p['loan_move_bp']*(stressed and shock<=D(c['fix']))
                income=F(p['loan_gbp']*bp,3600000)
                due[k]+=income
            if D(c['pay'])==t:
                received+=due[k];due[k]=F()
        if t<end:
            bp=p['base_deposit_bp']+p['deposit_move_bp']*(stressed and t>=shock)
            expense=F(p['deposit_gbp']*bp,3600000)
            payable+=expense
        if (t+day).month!=t.month or t+day==end:
            paid=payable;payable=F()
        rows.append(dict(date=t.isoformat(),income=income,expense=expense,received=received,paid=paid,
                         accrual=income-expense,cash=received-paid,receivable=sum(due.values()),payable=payable))
        t+=day
    return rows
def totals(rows,stop):
    # As of the end of the day immediately before stop.
    part=[r for r in rows if D(r['date'])<D(stop)]
    if not part:raise ValueError('empty')
    out={k:sum(r[k] for r in part) for k in ('income','expense','received','paid','accrual','cash')}
    out.update({k:part[-1][k] for k in ('receivable','payable')})
    assert out['accrual']==out['cash']+out['receivable']-out['payable']
    return out
def oracle(p):
    # Separate date-interval integration of the full-window change only.
    days=sum((D(c['stop'])-D(c['start'])).days for c in p['coupons'] if c['fix']>=p['shock'])
    funding_days=(D(p['end'])-D(p['shock'])).days
    return F(days*p['loan_move_bp']*p['loan_gbp']-funding_days*p['deposit_move_bp']*p['deposit_gbp'],3600000)
def run():
    out=Path('evidence/calendar');out.mkdir(exist_ok=True)
    p=fixture()
    result={}
    for name,stress in [('base',False),('rise',True)]:
        rows=daily(p,stress)
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
        result[name]={stop:totals(rows,stop) for stop in ['2026-07-01','2026-07-04','2026-10-01','2026-10-06']}
    result['changes']={stop:{k:result['rise'][stop][k]-v for k,v in base.items()} for stop,base in result['base'].items()}
    assert oracle(p)==result['changes'][p['end']]['accrual']
    result['start_of_day_shock_sweep']={t:oracle(dict(p,shock=t)) for t in ['2026-05-16','2026-06-28','2026-06-29','2026-06-30','2026-07-01','2026-10-01']}
    (out/'summary.json').write_text(json.dumps(result,default=str,indent=2))
    print(result['changes'][p['end']])
if __name__=='__main__':run()
