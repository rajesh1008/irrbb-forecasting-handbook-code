"""Single close, synthetic GBP millions. The independent cash file uses net settlements."""
from pathlib import Path
import json
from fractions import Fraction as F
import desk

def packet():
    return json.loads(Path('fixtures/close6.json').read_text())

def roll(p):
    original=p['opening']
    live=original.copy()
    if (p['id'],p['origin'],p['close'])!=('R6','2026-05-29T18:00Z','2026-06-01'):raise ValueError('scope')
    funds=sum(p['funding'])
    if sum(live.values())+p['cash']!=funds:raise ValueError('opening')
    payments={}
    for id,(reason,amount) in p['end'].items():
        if id not in live or type(amount)!=int or not 0<amount<=live[id]:raise ValueError('principal')
        if reason not in ('maturity','scheduled','early') or reason=='maturity' and live[id]!=amount:raise ValueError('event')
        live[id]-=amount
        payments[id]=amount
    promised={}
    parents=set()
    for parent,child,value in p['links']:
        if child in promised or parent in parents or p['end'].get(parent,[None])[0]!='maturity':raise ValueError('link')
        promised[child]=(parent,value)
        parents.add(parent)
    for id,kind,amount in p['starts']:
        if id in live or type(amount)!=int or amount<=0:raise ValueError('duplicate or invalid start')
        live[id]=amount
        if kind=='renewal' and id in promised:
            parent,value=promised.pop(id)
            if value!=amount:raise ValueError('successor amount')
            payments[parent]-=amount
        elif kind=='new' and id not in promised:payments[id]=-amount
        else:raise ValueError('unsupported start')
    if promised:raise ValueError('missing renewal')
    if payments!=p['payments']:raise ValueError('cash detail')
    cash=p['cash']+sum(p['payments'].values())
    if cash<0 or sum(live.values())+cash!=funds:raise ValueError('funding')
    return dict(live={k:v for k,v in live.items() if v},closed=[k for k,v in live.items() if not v],
                loans=sum(live.values()),cash=cash,settlement=payments,starts=sum(v for _,_,v in p['starts']))

def challenge(proposed):
    actual=roll(packet())['live']
    return dict(total=sum(v for _,v in proposed),exceptions={k:vs for k in sorted(set(actual)|{i for i,v in proposed})
            if (vs:=[v for i,v in proposed if i==k])!=([actual[k]] if k in actual else [])})

def domestic(tenths):
    if not 0<=tenths<=40:raise ValueError('split')
    return sum(F(10000,12)*(28+(F(tenths,10) if i==0 else 4))-25000 for i in range(12))

def group(lender,borrower,base_fx=80,alt_fx=80):
    levels=[d+e*fx//100+internal*(lender-borrower)//100 for d,e,fx,internal in
            [(4080000,2300000,base_fx,200000),(4800000,2230000,alt_fx,300000)]]
    return levels+[levels[1]-levels[0]]

def rupee(jan):
    if not 0<=jan<=400:raise ValueError('January principal')
    vals=[F(10000*(300+300*(m>=3)+jan*(m>=9)+(400-jan)*(m>=10))-5600000,12) for m in range(12)]
    return [sum(vals[i:i+3]) for i in range(0,12,3)]

def replace(millions,margin=0,fixed=False):
    return [sum(F((100*(500+move) if i<3 else millions*(500+margin+(0 if fixed else move)))-80*(200+move//2))*100/12 for i in range(12)) for move in [0,100]]

def run():
    out=dict(tape=roll(packet()),fault=challenge([('A1',16),('A1',16),('B0',23),('D0',40)]),
       ashford_gbp=[[i,str(domestic(i)),domestic(i)>=18000] for i in range(41)],
       group_gbp=[group(90,80),group(80,80),group(0,0,80,85)],
       india_inr=[[i,*map(str,rupee(i)),sum(rupee(i))>=500000] for i in range(401)],
       handover_gbp=[list(map(str,replace(*a))) for a in [(0,),(100,),(20,),(20,50),(20,50,True)]])
    desk.save('close6.json',out)
    return out
if __name__=='__main__':print(run()['tape'])
