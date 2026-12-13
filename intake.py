"""Annual synthetic review. Rate units are bp, input money GBP m, output GBP."""
from pathlib import Path
import json,sqlite3
from datetime import date, datetime
from collections import Counter
from hashlib import sha256

def packet():
    return json.loads(Path('fixtures/intake.json').read_text())

def unpack(p,key):
    return [[n,k,*p['tickets'][k]] for n,k in enumerate(p['deliveries'][key],1)]

def statement(rows):
    base=change=0
    for seq,k,side,m,bp,ticket in rows:
        sign=1 if side=='loan' else -1
        move={'loan':100,'deposit':50,'fixed':0,'other':0}[side]
        base+=sign*m*bp*100
        change+=sign*m*move*100
    return dict(base=base,shock=base+change,delta=change)

def review(p,key,register):
    raw=unpack(p,key)
    evidence={'rows':raw,'register':p['owner_register'][register],'case':key,
              'scope':[p[x] for x in ('origin','entity','currency','close')]}
    errors=[]
    if evidence['scope']!=['2026-03-31T18:00:00Z','D1','GBP','2026-03-31']:
        errors.append('scope')
    if not raw: errors.append('empty')
    for col,name in [(1,'position'),(5,'ticket')]:
        for v,n in Counter(row[col] for row in raw).items():
            if not v or n>1: errors.append(name+' '+str(v))
    for _,k,side,m,bp,t in raw:
        if side not in ('loan','deposit','other','fixed') or type(m)!=int or m<=0 or type(bp)!=int:
            errors.append('terms '+k)
    present={r[5] for r in raw}
    expected=set(evidence['register'])
    if len(expected)!=len(evidence['register']): errors.append('register conflict')
    if present!=expected: errors.append('coverage')
    gap=None
    if not any(x.startswith('terms') for x in errors):
        gap=sum(r[3]*(1 if r[2]=='loan' else -1) for r in raw)
        if gap: errors.append('funding')
    return dict(packet=evidence,digest=sha256(json.dumps(evidence,sort_keys=True).encode()).hexdigest(),
                missing=sorted(expected-present),unexpected=sorted(present-expected),
                gap_m=gap,errors=errors,decision='hold' if errors else 'ready for review',
                result=None if errors else statement(raw))

def instant(s):
    x=datetime.fromisoformat(s)
    if x.tzinfo is None: raise ValueError('timezone required')
    return x

def select_rate(history,close,cutoff):
    # One field of one snapshot. No interval carry-forward in this example.
    day,asof=date.fromisoformat(close),instant(cutoff)
    eligible=[r for r in history if r['position']=='L1' and
              date.fromisoformat(r['effective'])==day and instant(r['known'])<=asof]
    if not eligible: raise ValueError('no admissible rate')
    latest=max(instant(r['known']) for r in eligible)
    winners=[r for r in eligible if instant(r['known'])==latest]
    if len(winners)!=1: raise ValueError('ambiguous rate')
    return winners[0]

def replay(p,cutoff):
    choice=select_rate(p['history'],p['close'],cutoff)
    rows=unpack(p,'original')
    for r in rows:
        if r[1]=='L1':r[4]=choice['bp']
    return dict(asof=cutoff,version=choice['id'],result=statement(rows))

def tier(balance,cap=50):
    # One deposit relationship. Inputs in whole GBP m, output in whole GBP.
    if type(balance)!=int or type(cap)!=int or min(cap,balance)<0:raise ValueError('non-negative integer only')
    return 100*(min(balance,cap)*25+max(0,balance-cap)*75)

def branch(assets,accounts):
    if type(assets)!=int or assets<0 or sum(accounts)>assets:raise ValueError('funding')
    cost=sum(tier(x) for x in accounts)
    base=100*(assets*500-sum(accounts)*200)
    return dict(base=base,extra_cost=cost,delta=assets*10000-cost,shock=base+assets*10000-cost)

def sql_demo(p):
    con=sqlite3.connect(':memory:')
    con.execute('CREATE TABLE tape(seq,k,side,m,bp,ticket)')
    con.executemany('INSERT INTO tape VALUES(?,?,?,?,?,?)',unpack(p,'funded'))
    result=[con.execute(q).fetchone()[0] for q in Path('distinct.sql').read_text().strip().rstrip(';').split(';')]
    con.close()
    return result

def run():
    p=packet()
    cases={k:review(p,k,reg) for k,reg in [('original','single'),('repeat','single'),('unfunded','double'),('funded','double')]}
    cases['omitted_pair']=review(p,'original','double')
    cases['diagnostic_only_unsafe_repeat']=statement(unpack(p,'repeat'))
    cases['sql_loan_totals_m']=sql_demo(p)
    cases['history']=[replay(p,t) for t in [p['origin'],'2026-04-01T08:09:59Z','2026-04-01T08:10:00Z']]
    cases['tier']=[branch(a,dep) for a,dep in [(100,[80]),(50,[40]),(100,[40,40]),(200,[160]),(200,[80,80])]]
    Path('evidence/intake.json').write_text(json.dumps(cases,indent=2)+'\n')
    for k in ('original','repeat','unfunded','funded','omitted_pair'):
        print(k,cases[k]['decision'],cases[k]['errors'],cases[k]['result'])
if __name__=='__main__':run()
