"""Two calendar closes and a later loan receipt. Synthetic scenarios in whole GBP."""
from pathlib import Path
from datetime import date,timedelta
from fractions import Fraction as F
import json
D=date.fromisoformat
DAY=timedelta(days=1)
def load():
    return json.loads(Path('fixtures/timelines.json').read_text())
def project(p):
    a,z,shock,fix,reset,dep,pay=[D(p[k]) for k in ('start','stop','shock','fix','reset','deposit','pay')]
    if not (D(p['origin'])+DAY==a<=fix<=reset<=z<=pay and a<=shock<=dep<=z and a.day==z.day==1):
        raise ValueError('date order')
    if p['loan'][0]!=p['savings'][0]+p['other'][0] or p['other'][2]!=0:raise ValueError('funding')
    def daily(k,up):
        bal,bp,inc=p[k]
        return F(bal*(bp+up*inc),3600000)
    def whole(q):
        if q.denominator!=1:raise ValueError('fractional amount requires a settlement rule')
        return int(q)
    paths={}
    for raised in (False,True):
        claim=expense=cash=earned=0
        t=a
        rows=[]
        while t<z:
            claim+=daily('loan',raised and shock<=fix and t>=reset)
            expense+=daily('savings',raised and t>=dep)+daily('other',False)
            if (t+DAY).day==1:
                cash-=expense
                earned=claim+cash
                rows.append([str(t),whole(earned),whole(cash),whole(claim)])
                expense=0
            t+=DAY
        rows.append([str(pay),whole(earned),whole(cash+claim),0])
        paths['raised' if raised else 'flat']=rows
    paths['delta']=[[r[0]]+[b-a for a,b in zip(l[1:],r[1:])] for l,r in zip(paths['flat'],paths['raised'])]
    return paths
if __name__=='__main__':
    base=load()
    cases={**base,'A2':dict(base['A'],reset='2026-10-16'),'A3':dict(base['A'],reset='2026-10-16',deposit='2026-09-14'),
           'G2':dict(base['G'],reset='2026-12-06'),'H2':dict(base['H'],fix='2027-02-11')}
    out={k:project(v) for k,v in cases.items()}
    for k,r in out.items():print(k,r['delta'])
    Path('evidence/timelines.json').write_text(json.dumps(dict(columns=['close','cumulative_net_earned','cumulative_net_cash','unpaid_interest'],terms=cases,results=out),indent=2))
