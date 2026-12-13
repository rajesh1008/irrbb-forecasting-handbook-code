"""Dated synthetic receipt ledger. All dates inclusive close, money in whole GBP."""
from datetime import date,timedelta
import json
from pathlib import Path
import repayment
D=date.fromisoformat
DAY=timedelta(days=1)
def load():
    cfg=json.loads(Path('fixtures/collection.json').read_text())
    ctx=repayment.inputs()
    period=next(x for x in ctx[0]['coupons'] if x['id']==cfg['coupon'])
    if (cfg['currency'],cfg['due'],cfg['coupon'])!=('GBP',period['pay'],'B'):
        raise ValueError('schedule mismatch')
    values=[x['coupon'] for x in repayment.price(ctx)['paths']]
    if any(v.denominator!=1 for v in values):raise ValueError('whole GBP required')
    return cfg,tuple(map(int,values))
def receipts(cfg,amount,case):
    due=cfg['due']
    def row(key,gbp,value,known):
        return dict(id=key,gbp=gbp,value=value,known=known,claim='B',kind='interest',currency='GBP')
    if case=='missing':return []
    if case=='full':return [row(cfg['first_id'],amount,due,due)]
    if case not in ('partial','late_record'):raise ValueError('unknown case')
    return [row(cfg['first_id'],cfg['instalment'],due,due if case=='partial' else cfg['late_confirmation']),
            row(cfg['second_id'],amount-cfg['instalment'],cfg['second'],cfg['second'])]
def ledger(amount,events,end,known):
    start=D('2026-10-01')
    due=D('2026-10-05')
    if type(amount)!=int or amount<=0 or not start<=D(end)<=D(known):raise ValueError('scope')
    seen=set()
    by_day={}
    for e in events:
        if D(e['known'])>D(known):continue
        day=D(e['value'])
        if not due<=day<=D(e['known']):raise ValueError('receipt chronology')
        if day>D(end):continue
        if (e['claim'],e['currency'],e['kind'])!=('B','GBP','interest'):raise ValueError('wrong claim')
        if type(e['id'])!=str or not e['id'].strip() or e['id'] in seen:raise ValueError('unresolved receipt ID')
        if type(e['gbp'])!=int or e['gbp']<=0:raise ValueError('amount')
        seen.add(e['id'])
        by_day.setdefault(day,[]).append(e)
    rows=[]
    balance=amount
    day=start
    while day<=D(end):
        matches=by_day.get(day,[])
        cash=sum(e['gbp'] for e in matches)
        if cash>balance:raise ValueError('unallocated surplus')
        closing=balance-cash
        status='pending due date' if day<due else 'cleared' if not closing else 'no match' if closing==amount else 'partial'
        rows.append(dict(day=str(day),known=known,opening=balance,earned=0,cash=cash,closing=closing,
                         due_today=amount if day==due else 0,ids=sorted(e['id'] for e in matches),status=status))
        day+=DAY
        balance=closing
    return rows
def run():
    cfg,amounts=load()
    result={}
    for case in ('full','missing','partial','late_record'):
        result[case]={}
        for name,amount in zip(('flat','raised'),amounts):
            events=receipts(cfg,amount,case)
            result[case][name]=dict(claim=amount,events=events,
                original=ledger(amount,events,cfg['due'],cfg['due'])[-1],
                revised=ledger(amount,events,cfg['due'],cfg['late_confirmation'])[-1],
                final=ledger(amount,events,cfg['second'],cfg['second']))
    events=receipts(cfg,amounts[1],'partial')
    try:ledger(amounts[1],events+[events[0]],cfg['due'],cfg['due'])
    except ValueError as err: result['replay_hold']=str(err)
    else:raise AssertionError('duplicate accepted')
    Path('evidence/collection.json').write_text(json.dumps(result,indent=2))
    for k in ('full','missing','partial','late_record'):
        print(k,[r['original']['closing'] for r in result[k].values()])
if __name__=='__main__':run()
