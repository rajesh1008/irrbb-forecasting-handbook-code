"""R6 projected closes. Whole GBP millions on the tape, exact GBP on interest."""
from pathlib import Path
from fractions import Fraction as F
from itertools import permutations
import json, desk, birch, close6

def fixture():return json.loads(Path('fixtures/week.json').read_text())

def unique(rows):
    out={}
    for key,x in rows:
        if key in out or not key or type(x)!=int or x<=0:raise ValueError('identity or value')
        out[key]=x
    return out

def exchange(old,starts,links,returned,fresh):
    left,right=unique(old),unique(starts)
    if left.keys()&right.keys():raise ValueError('reused contract')
    used=set()
    for a,b,v in links:
        if (a,b) in used or a not in left or b not in right or type(v)!=int or v<=0:raise ValueError('link')
        used.add((a,b))
        left[a]-=v
        right[b]-=v
    for side,cash in [(left,returned),(right,fresh)]:
        if any(x<0 for x in side.values()) or {k:v for k,v in side.items() if v}!=cash:raise ValueError('allocation')
    return sum(returned.values())-sum(fresh.values())

def schedule(tickets,opening=27,floor=0):
    if len({h for h,k,x in tickets})!=len(tickets):raise ValueError('time tie')
    if sorted((k,x) for h,k,x in tickets)!=[('borrow',6),('draw',-20),('withdraw',-10)]:raise ValueError('tickets')
    trail=[opening]
    for h,k,x in sorted(tickets):trail.append(trail[-1]+x)
    return dict(trail=trail,required=opening-min(trail)+floor,passable=min(trail)>=floor)

def mix(x):
    if type(x)!=int or not 0<=x<=50:raise ValueError('switch')
    base=(50-x)*20000+20*30000+x*35000
    alt=(50-x)*25000+20*30000+x*35000
    return [base,alt,alt-base]

def roll(p):
    out=[]
    def record(day,dep=80,other=25):
        if sum(live.values())+cash!=dep+other or cash<0:raise ValueError('balance')
        row=[day,cash,sum(live.values()),dep,other]
        if row!=p['register'][len(out)]:raise ValueError('owner register')
        groups=[sum(v for k,v in live.items() if p['groups'][k]==name) for name in ('opening','renewal','entrant')]
        if sum(groups)!=row[2]:raise ValueError('cohort')
        out.append(dict(close=row,loans=dict(live),groups=groups))
    mon=close6.roll(close6.packet())
    live,cash=mon['live'],mon['cash']
    record('Mon')
    tue=birch.review(birch.fixture(),True,{})['stored']
    live={k:int(v) for k,v in tue['live'].items()}
    cash=int(tue['cash'])
    record('Tue')
    net=exchange(p['maturity'],p['starts'],p['links'],p['returned'],p['fresh'])
    for k,v in p['maturity']:
        if live.pop(k,None)!=v:raise ValueError('maturity')
    for k,v in p['starts']:
        if k in live:raise ValueError('duplicate')
        live[k]=v
    cash+=net
    record('Wed')
    path=schedule(p['repaired'],cash)
    if not path['passable']:raise ValueError('overdraft')
    cash=path['trail'][-1]
    events={k:x for h,k,x in p['repaired']}
    live['F1']=-events['draw']
    dep=80+events['withdraw']
    other=25+events['borrow']
    record('Thu',dep,other)
    f=p['friday']
    if [f['instant'],f['term']]!=[50,20] or sum([f['instant'],f['term']])!=dep:raise ValueError('mix')
    mix(f['moved'])
    record('Fri',dep,other)
    out[-1]['funding']=[50-f['moved'],20,f['moved'],other]
    if len(out)!=len(p['register']):raise ValueError('coverage')
    return out

def rates(live,respond,exit_id,quarter):
    if exit_id not in live or quarter not in range(1,5):raise ValueError('exit')
    actual=frozen=swapped=F()
    for t in range(1,5):
        money={k:(0 if k==exit_id and t>quarter else v) for k,v in live.items()}
        dale=money['D1']+money['D2']
        entrants=money['E1']+money['F1']
        actual+=sum(money[k] for k in respond)*2500-45000
        frozen+=(dale*F(5,16)+entrants+money['B0'])*2500-45000
        swapped+=(dale+entrants*F(5,16)+money['B0'])*2500-45000
    return [str(x) for x in (actual,frozen,swapped)]

def run():
    p=fixture()
    days=roll(p)
    grid=[]
    for i in range(33):
        links=[['D0',k,v] for k,v in [('D1',i),('D2',32-i)] if v]
        try:exchange(p['maturity'],p['starts'],links,{'D0':8},{})
        except ValueError as e:grid.append([i,str(e)])
        else:grid.append([i,'ok'])
    orders=[schedule([[j,k,v] for j,(_,k,v) in enumerate(order)]) for order in permutations(p['tickets'])]
    out=dict(days=days,allocations=grid,orders=orders,proposed=schedule(p['tickets']),approved=schedule(p['repaired']),
             migration=[mix(i) for i in range(51)],external=[3,-11,3],
             exposure={k:[rates(days[-1]['loans'],p['responsive'],k,q) for q in range(1,5)] for k in ['D2','E1']})
    desk.save('week.json',out)
    return out
if __name__=='__main__':print(run()['exposure'])
