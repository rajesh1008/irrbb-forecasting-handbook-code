"""P9.1. Whole GBP millions of principal and bp. Interest in GBP. Offline only."""
import json,csv,sqlite3
from fractions import Fraction as F
from pathlib import Path
from itertools import accumulate
from quarter_oracle import shock_effect
cfg=json.loads(Path('fixtures/policy9.json').read_text())
P=cfg['policies']
OUT=Path('evidence')
def transfers(data,kind,register):
    if kind!='flow': raise ValueError('movement declaration needed')
    refs=[r[0] for r in data]
    if len(refs)!=len(set(refs)) or set(refs)!=set(register):raise ValueError('instruction coverage')
    result=[0]*4
    for ref,q,v in data:
        if type(q)!=int or not 1<=q<=4 or type(v)!=int or v<=0:raise ValueError('transfer terms')
        result[q-1]+=v
    return result

def close(policy,rates,limit=20,bonus=0):
    m,draws,moves,price=policy
    if type(m)!=int or not 1<=m<=4 or len(draws)!=4 or len(moves)!=4:raise ValueError('window')
    if any(type(v)!=int for v in [*draws,*moves,price,*rates,limit,bonus]):raise ValueError('unit')
    if any(draws[:m]) or min(draws)<0:raise ValueError('draw timing')
    old,new,saver,term,idle,facility=rates
    loan,cash,debt,premium=100,0,0,0
    rows=[]
    for q,(draw,move) in enumerate(zip(draws,moves),1):
        repayment=100 if q==m+1 else 0
        loan+=draw-repayment
        cash+=repayment-draw
        borrowing=max(0,-cash)
        cash+=borrowing
        debt+=borrowing
        premium+=move
        if debt>limit:raise ValueError('capacity Q'+str(q))
        if not 0<=premium<=80:raise ValueError('population Q'+str(q))
        assert loan+cash==100+debt
        earn=25*(loan*(old if q<=m else new+price)+cash*idle)
        cost=25*((80-premium)*saver+premium*(term+(bonus if loan>=90 else 0))+debt*facility)
        rows.append(dict(q=q,receipt=repayment,draw=draw,loan=loan,cash=cash,borrow=borrowing,
                         debt=debt,ordinary=80-premium,premium=premium,income=earn,cost=cost,net=earn-cost))
    return rows

def oracle(policy,rates):
    # Count quarters from each instruction, independently of the ledger.
    m,draw,moves,spread=policy
    a,b,c,d,e,f=rates
    successors=sum(x*(4-i) for i,x in enumerate(draw))
    premium=sum(x*(4-i) for i,x in enumerate(moves))
    short=sum(max(0,sum(draw[:i])-100) for i in range(m+1,5))
    cash=100*(4-m)-successors+short
    return 25*(100*m*a+successors*(b+spread)+cash*e-320*c-premium*(d-c)-short*f)

def pair(policy,**options):
    levels=[]
    for rates in cfg['rates'].values():
        net=sum(x['net'] for x in close(policy,rates,**options))
        if not options.get('bonus'):assert net==oracle(policy,rates)
        levels.append(net)
    return levels+[levels[1]-levels[0]]

def connection():
    con=sqlite3.connect(':memory:')
    con.execute('CREATE TABLE cube(book,ccy,origin,months,pair,edition,policy,state,gbp)')
    return con
KEY=tuple(cfg[x] for x in ('book','ccy','close','months','pair','version'))
def select(con,policies,key=KEY):
    if len(policies)!=1:raise ValueError('select one policy')
    rows=con.execute('SELECT state,gbp FROM cube WHERE (book,ccy,origin,months,pair,edition,policy)=(?,?,?,?,?,?,?)',(*key,policies[0])).fetchall()
    if sorted(s for s,v in rows)!=['base','rise'] or any(type(v)!=int for s,v in rows):raise ValueError('incomplete or duplicate')
    return dict(rows)['rise']-dict(rows)['base']

def cube():
    con=connection()
    for k in P:
        for state,v in zip(('base','rise'),pair(P[k])):
            con.execute('INSERT INTO cube VALUES (?,?,?,?,?,?,?,?,?)',(*KEY,k,state,v))
    return con
BAD="""SELECT state,sum(gbp) FROM cube WHERE policy IN ('R','F') GROUP BY state"""
def value9(rate,same=False):
    return F(101250000,1+rate/4)-F(101600000,1+rate/(4 if same else 1))
def run():
    r={}
    base=cfg['rates']['base']
    D=P['D']
    assert transfers(cfg['transfers'],'flow','ABC')==D[2]
    r['grid']={k:pair(p) for k,p in P.items()}
    r['pv']=[[value9(F(i,100),same) for i in (4,5)] for same in (False,True)]
    r['misread']=pair([1,D[1],[0,20,-10,0],0])
    r['repair']=list(accumulate(transfers(cfg['transfers'],'flow','ABC')))
    r['cross']=[]
    for fee in (0,20):
        r['cross'].append([[pair([1,P[k][1],P[j][2],0],bonus=fee)[0] for j in ('S','D')] for k in ('S','D')])
    r['quarter_bridge']=[[25*(100-v['loan'])*450,25*v['premium']*100] for v in close(D,base)[1:]]
    r['growth']=[pair(P['G25'],limit=15),pair(P['G'])]
    r['stagger']=[sum(x*y*25 for x,y in zip(schedule,[400,500,450])) for schedule in ([60,80,90],[70,70,90])]
    r['transfers']={'domestic':[(100*3*500+480*450-80*12*200)*F(25,3),(100*3*100+480*100-80*12*50)*F(25,3)],
                    'group':[312500+(60*n*100-50*4*40)*25*F(85,100) for n in (2,4)],
                    'branch':[(1000*n*80+180*(4-n)*80-800*4*40)*25 for n in (1,2)]}
    con=cube()
    wrong=dict(con.execute(BAD))
    r['lost_policy']=[wrong,wrong['rise']-wrong['base']]
    r['good']={k:select(con,[k]) for k in P}
    with open(OUT/'cube9.csv','w',newline='') as fp:
        w=csv.writer(fp);w.writerow(['book','ccy','origin','months','pair','edition','policy','state','gbp'])
        w.writerows(con.execute('SELECT * FROM cube ORDER BY policy,state'))
    r['holds']=[]
    for key,fn in [('absent',lambda:select(con,['absent'])),('combined',lambda:select(con,['R','F'])),
                   ('lost unit',lambda:transfers(cfg['transfers'],None,'ABC')),
                   ('duplicate',lambda:transfers(cfg['transfers']*2,'flow','ABC')),
                   ('bad balances',lambda:pair([1,D[1],[0,20,30,40],0])),
                   ('loan before maturity',lambda:pair([2,D[1],D[2],0])),
                   ('capacity',lambda:pair(P['G'],limit=15))]:
        try:fn()
        except ValueError as err:r['holds'].append([key,str(err)])
        else:raise AssertionError(key)
    con.close()
    r['oracle_checks']=[]
    for v in ([100,0,0,0],[100]*4,[100,100,0,0],[100,60,60,60]):
        m=2 if v==[100,100,0,0] else 1
        val=pair([m,[0]*m+([v[m]]+[0]*(3-m) if m<4 else []),[0]*4,50])[2]
        assert val==shock_effect(v)*1000000
        r['oracle_checks'].append([v,val])
    with open(OUT/'ledger9.csv','w',newline='') as fp:
        w=csv.writer(fp)
        w.writerow(['policy','state',*close(D,base)[0]])
        for k,p in P.items():
            for name,rates in cfg['rates'].items():
                for q in close(p,rates):w.writerow([k,name,*q.values()])
    count=0
    for m in (1,2,3):
        for amount in range(121):
            for shift in range(81):
                draws=[0]*4;moves=[0]*4
                draws[m]=amount;moves[m]=shift
                b,h,g=pair([m,draws,moves,0])
                assert g==25*(10000*m+(100*amount-50*shift-125*max(0,amount-100))*(4-m)-16000)
                count+=1
    r['cases']=count
    return r

if __name__=='__main__':
    result=run()
    (OUT/'policy9.json').write_text(json.dumps(result,default=str,indent=2))
    print(result['grid'],result['cross'],result['transfers'],result['cases'])
