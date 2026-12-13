"""Fenwick month-end volume card. All amounts GBP millions. No network."""
import json
from itertools import accumulate
from pathlib import Path

def load():return json.loads(Path('fixtures/volume11.json').read_text())

def fit(history,origin):
    available=[(day,v) for day,v in history if day<=origin]
    if not available or len(dict(available))!=len(available):raise ValueError('signed history')
    return max(available)[1]

def card(d,target,commit=(0,0,0)):
    prior=fit(d['eligible_history'],d['origin'])
    savings,cash,owed=d['savings'],d['cash'],0
    if prior+cash!=savings+d['equity']:raise ValueError('opening')
    rows=[]
    for date,loan,due,flow,minimum in zip(d['closes'],target,d['collections'],d['saving_flows'],commit,strict=True):
        fresh=loan-prior+due
        savings+=flow
        unfinanced=savings+d['equity']-loan
        need=max(0,d['reserve']-unfinanced)
        drawn=min(d['limit'],need)
        step=drawn-owed
        cash+=due-fresh+flow+step
        if cash+loan!=savings+drawn+d['equity']:raise ArithmeticError(date)
        short=max(0,d['reserve']-cash)
        rows.append(dict(close=date,loan=loan,cash=cash,savings=savings,equity=d['equity'],
                         fresh=fresh,need=need,drawn=drawn,facility_flow=step,short=short,
                         permitted=not short and fresh>=minimum and min(loan,savings,due,minimum)>=0))
        prior,owed=loan,drawn
    return dict(rows=rows,admissible=all(x['permitted'] for x in rows),gap=sum(x['short'] for x in rows))

def forecast(d):
    level=fit(d['eligible_history'],d['origin'])
    cap=[d['savings']+x+d['equity']+d['limit']-d['reserve'] for x in accumulate(d['saving_flows'])]
    paths={'persistence':[level]*3,'runoff':[level-x for x in accumulate(d['collections'])],
           'repair':[min(level,c) for c in cap],'earlier':[99,98,100]}
    return {key:card(d,path) for key,path in paths.items()}

def score(c,actual,penalty):
    err=sum(abs(x['loan']-y) for x,y in zip(c['rows'],actual,strict=True))
    return dict(error=err,weighted=err+penalty*c['gap'])

if __name__=='__main__':
    d=load()
    plans=forecast(d)
    # Only the ex-post comparison consumes observations.
    truth=json.loads(Path('fixtures/outcome11.json').read_text())
    out=dict(request=d,plans=plans,outcome=truth,scores={k:score(v,truth['loans'],d['penalty']) for k,v in plans.items()})
    Path('evidence/volume11.json').write_text(json.dumps(out,indent=2)+'\n')
    print(out['scores'])
