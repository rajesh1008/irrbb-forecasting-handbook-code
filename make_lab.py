import json
from pathlib import Path
cells=[]
def add(kind,s):
    d=dict(cell_type=kind,id='c'+str(len(cells)),source=s.splitlines(True),metadata={})
    if kind=='code':d.update(outputs=[],execution_count=None)
    cells.append(d)
add('markdown','# A controlled close\nRun from the IRRBB folder. Predict the base and both changes on paper first. Amounts in this first cell are whole GBP.')
add('code',"""from desk import inputs, freeze_plan, accrual, seed, compare_challenger, stage_extract, simulate
from experiments import quarters, experiment
from pathlib import Path
import json
p,r=inputs()
b,sha=freeze_plan(p,r)
base=accrual(b,12,0,50)
fast=accrual(b,12,100,50)
late=accrual({**b,'loan':(100,500,12)},12,100,50)
assert (base,fast-base,late-base)==(3400000,600000,-400000)
print(base, fast-base,late-base)""")
add('markdown','## Change the balance policy\nPredict when the change crosses zero. The tuples below use millions of GBP. Which result survives a change in the replacement margin?')
add('code',"""for path in ([100,0,0,0],[100,100,0,0],[100]*4):
    print(path,quarters(path))
print(quarters([100]*4,0,450))""")
add('markdown','## Read the candidate\nUse the same query as the script. Predict what happens if you replace the model with M1 but keep the C2 identifier.')
add('code',"""db=seed()
params=json.loads(Path('evidence/query_input.json').read_text())
sql=Path('query.sql').read_text()
print(dict(db.execute(sql,params).fetchone()))
assert db.execute(sql,dict(params,model_id='M1')).fetchone() is None
print(compare_challenger(db))""")
add('markdown','## Inspect the four preview receipts\nThe model run is green. Which audience is using an old package? Explain what the clean replay can and cannot establish.')
add('code',"""old,new=[stage_extract(db,c) for c in ('C1','C2')]
for case in ('stale','failed','recovered'):
    print(simulate(db,old,new,case))
db.close()""")
add('markdown','## Investigate leakage\nKeep the eight test dates fixed and compare first with revised. Read one list of unavailable labels. Explain the defect before comparing average errors.')
add('code',"""experiment()
folds=json.loads(Path('evidence/folds.json').read_text())
print(folds['rows'][0])
print(folds['scores'])""")
Path('Lab.ipynb').write_text(json.dumps(dict(nbformat=4,nbformat_minor=5,cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}}),indent=2))
add('markdown','## Two records for one loan\nPredict which incomplete packet balances. Inspect both the register and the observed delivery. No official release occurs.')
add('code',"""import intake
p=intake.packet()
for delivery,register in [('repeat','single'),('unfunded','double'),('original','double'),('funded','double')]:
    record=intake.review(p,delivery,register)
    print(delivery,register,record['gap_m'],record['missing'],record['decision'],record['result'])
assert intake.sql_demo(p)==[100,200]""")
add('markdown','## Knowledge cutoff\nChange the cutoff by one second and record both levels. Which risk field is unchanged?')
add('code',"""for cutoff in ('2026-04-01T08:09:59Z','2026-04-01T08:10:00Z'):
    print(intake.replay(p,cutoff))""")
add('markdown','## Decide the pricing unit\nCompare two offices serving one depositor with two independently priced customers. Explain the £150,000 difference in pennies per pound.')
add('code',"""one=intake.branch(100,[80])
two=intake.branch(100,[40,40])
print(one,two)
assert two['delta']-one['delta']==150000""")
Path('Lab.ipynb').write_text(json.dumps(dict(nbformat=4,nbformat_minor=5,cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}}),indent=2))
add('markdown','## Local close · first differing row\nEstimate the monthly difference before comparing both schedules. Which rows distinguish the two versions?')
add('code',"""import close_lab as loc
a=loc.calculate(loc.fixture())
b=loc.calculate(dict(loc.fixture(),locked_months=3,plan='A2'))
print(a['note'],b['note'],sep=chr(10))
assert [x['month'] for x,y in zip(a['rows'],b['rows']) if x!=y]==['2026-07','2026-08','2026-09']
print(loc.decide(a,b,dict(b,note=a['note']),'treasurer',loc.digest(b)))""")
add('markdown','## Coupon observation and cash recovery\nPredict cash and accrual separately through September. Print closing balances at both ends of the collection delay.')
add('code',"""import calendar_lab as cal
q=cal.fixture()
for stop in ['2026-10-01','2026-10-06']:
    levels=[cal.totals(cal.daily(q,stress),stop) for stress in [False,True]]
    print(stop,{k:str(levels[1][k]-levels[0][k]) for k in levels[0]})""")
add('markdown','## Date boundary\nMove the shock by one day and calculate the worst error of straight-line interpolation between the two outer dates.')
add('code',"""ds=['2026-06-28','2026-06-29','2026-06-30','2026-07-01']
observed=[cal.oracle(dict(q,shock=t)) for t in ds]
errors=[observed[0]+(observed[3]-observed[0])*k/3-observed[k] for k in (1,2)]
assert sum(errors)==0 and max(map(abs,errors))==cal.F(92000,3)
print(observed,errors)""")
add('markdown','## Opening interest and fractional pennies\nPredict which day first reveals a restart from rounded pennies. Then check every split. Compare the positions of the errors with the two-day March close.')
add('code',"""import boundary_lab as bl
x=bl.load()
daily=bl.interest(x['principal'],x['loan_bp'],bl.D(x['draw']),bl.D(x['draw'])+bl.DAY,365)
entries=bl.postings(daily,93)
errors=[k for k in range(1,93) if bl.pennies(bl.F(sum(entries[:k]),100)+daily)!=sum(entries[:k+1])]
assert errors[0]==1 and sum(entries)==bl.split(x,365)['invoice_pence']
print(entries[:3],errors)""")
add('markdown','## One calendar change\nRemove the invented Monday closure. Compare the collection and combined bill when the adjustment affects payment alone or both payment and reset.')
add('code',"""opened=dict(x,roll=dict(x['roll'],closed=[]))
for pay_only in [False,True]:
    a,z=(bl.changeover(packet,'following',pay_only) for packet in (x,opened))
    assert z['total']-a['total']==(0 if pay_only else 1000)
    print(a,z)""")
add('markdown','## Replay a late price\nChange the future observation by 25 bp. Predict the change in both the provisional and accepted outputs.')
add('code',"""c=x['clock']
for cut in ['2026-06-29T09:05Z','2026-06-29T09:12Z']:
    prices=[bl.price_asof(cc,cut)['coupon_bp'] for cc in [c,dict(c,rate_bp=425)]]
    print(cut, prices)
    assert prices==([None,None] if cut.endswith('05Z') else [500,525])""")
add('markdown','## Part repayment\nMove the placement to Tuesday. Reconcile the changes to both levels, then to their difference.')
add('code',"""import repayment as rp
same,later=[rp.price(rp.inputs(),policy='placed',lag=n) for n in (0,1)]
changes=[z['net']-a['net'] for a,z in zip(same['paths'],later['paths'])]
assert changes==[-500,-650] and changes[1]-changes[0]==-150
print(changes,later['delta'])""")
add('markdown','## Monday as first reported and as revised\nKeep the business date fixed. Admit Tuesday evidence and locate the exact movement in the opening claim.')
add('code',"""import collection as rc
packet,claims=rc.load()
for claim in claims:
    entries=rc.receipts(packet,claim,'late_record')
    closes=[rc.ledger(claim,entries,packet['due'],v)[-1] for v in [packet['due'],packet['late_confirmation']]]
    assert closes[0]['closing']-closes[1]['closing']==300000
    print(closes)""")
add('markdown','## Last effective day\nIdentify the last strictly positive outcome. Compare the cost of delay just before and just after repayment.')
add('code',"""from deferral import sweep
table=sweep()
last=max(q['reset'] for q in table if q['net']>0)
steps=[x['net']-y['net'] for x,y in zip(table,table[1:])]
assert last=='2026-08-13' and steps==[1000]*47+[750]*45
print(last,steps[46:48])""")
add('markdown','## Branch copy\nPredict the change to cash when the mortgage date moves. Which close could reveal an unauthorised savings change?')
add('code',"""import timeline
pool=timeline.load()['A']
changed=dict(pool,reset='2026-10-16')
pages=[timeline.project(t)['delta'] for t in [pool,changed,dict(changed,deposit='2026-09-14')]]
assert [q[1][2] for q in pages]==[-7650,-7650,-7200]
print(pages)""")
add('markdown','## Which strip can reach the hurdle?\nCount the months that change before reading the revised totals.')
add('code',"""import windows
before,after=[windows.matrix(windows.load(),x) for x in (0,5000)]
moves=[after[k]['total']-before[k]['total'] for k in before]
assert moves==[0,15000,60000]
print(moves)""")
add('markdown','## One year, two levels\nCheck a complete pair. Try two base records and an incorrect requested date.')
add('code',"""import pairing
base,shock=pairing.levels(pairing.load(),windows.load())
assert pairing.compare([shock,base],base['key'])==600000
for rows,key in [([base,base],base['key']),([base,shock],dict(base['key'],close='2026-03-31'))]:
    try:pairing.compare(rows,key)
    except ValueError as e:print(e)
    else:raise AssertionError('incompatible request')""")
add('markdown','## Shared months\nChange a path identifier after the first successful calculation. Check that a matching January amount alone will not permit the join.')
add('code',"""import span
k,d=span.path()
a,b=[span.extract(k,d,t,12) for t in ('2026-11-30','2026-12-31')]
print(span.join(k,d,a,b))
try:span.join(k,d,a,dict(b,key=dict(k,start='2027-01')))
except ValueError as e:print(e)
else:raise AssertionError('incompatible dates')""")
add('markdown','## Replay the hearing\nKeep the June origin and change only the cutoff. Predict the mismatched comparison.')
add('code',"""j,r=[span.recover(span.records(),'2026-06-30',cut) for cut in ['2026-06-30T18:00Z','2026-07-02T09:00Z']]
assert j['shock']-r['base']==720000 and r['shock']-j['base']==480000
print([(v['version'],v['headroom']) for v in (j,r)])""")
add('markdown','## Investigation 1\nAttempt I on paper first. Compare the signed change, both levels and the labels. Rebuild from a reversed source.')
add('code',"""import audit_axes as ax
source=ax.load()
suspect=ax.transpose(source)
assert sorted(map(ax.values,source))==sorted(map(ax.values,suspect))
print(ax.audit(suspect))
assert ax.restore(source[::-1])==source""")
add('markdown','## Choose a funding offer\nAt a constant starting price, reduce the promised response. Which test fails first?')
add('code',"""import growth
offers=growth.inputs()['group']
for move in [100,99,90]:
    print(move,growth.evaluate(offers,[20000000,225,move]))""")
add('markdown','## The missing months of income\nCount the interest-bearing months on paper. Compare opening and closing quantities in March when the draw happens after accrual.')
add('code',"""from fractions import Fraction
import schedule as timing
p=timing.packet()
for boundary in (9,11,12):
    v=timing.schedule(p,[dict(p['event'],boundary=boundary)],50)
    print(boundary, v['rows'][-1]['earning'],v['rows'][-1]['close'],v['totals'])
    assert v['totals']['base']==3400000+Fraction((12-boundary)*680000,12)
from fractions import Fraction
assert timing.schedule(p,[dict(p['event'],boundary=11)],50)['totals']['base']==3400000+Fraction(680000,12)""")
add('markdown','## Who gets credit for the growth?\nChange the response before changing the balances. Reverse the order and identify the shared expense.')
add('code',"""for bp in [50,75,100]:
    t=timing.bridge(p,50,bp)
    print(bp,t['volume_first'],t['response_first'],t['interaction'])
    assert t['change']==sum(t['volume_first'])==sum(t['response_first'])""")
add('markdown','## Compare local submissions\nRead both timestamps and the currency first. Reject the old packet. Change the conversion on the higher level alone.')
add('code',"""import consolidate as group
g=group.load()
d,old,e=g['returns']
try: group.consolidate(g,[d,old])
except ValueError as err: print(err)
else: raise AssertionError('stale return')
pair=group.consolidate(g,[d,e])
assert not pair['meets']
print(pair['group'],group.translate(pair['entities'],Fraction(4,5),Fraction(3,4)))""")
add('markdown','## Certify the reset\nTry the rupee workpaper before running this cell. Find the last acceptable reset and trace a month of lost income.')
add('code',"""import rupee
for lock in (6,7,8,9):
    ru=rupee.load()|{'lock':lock}
    q=rupee.evaluate(ru)
    assert q['at'][12]['delta']==rupee.direct(ru,12)
    print(lock,q['at'][6]['room'],q['at'][12]['room'],q['refer'])""")
add('markdown','## A certain receipt\nCompare half the loan interest with the mid-year price above principal. Check both sides of the signed schedule.')
add('code',"""import price
trade=price.fixture()
for bp in (500,600):
    q=price.one(trade,bp)
    assert q['net']==price.discount(3,bp)
    print(q['accrued_half'],q['half_asset']-100,q['net'])""")
add('markdown','## Two traded schedules\nBefore using the factors, build the two trades for a forward exchange. Check both trade prices and decide on the settlement.')
add('code',"""a,b,c=[trade[k] for k in ('short','long','prices')]
df=price.factors(a,b,c)
hold=price.replicate(a,b,c,trade['loan'])
assert hold['cost']==price.present(trade['loan'],df)
assert [price.present(x,df) for x in (a,b)]==c
print(hold,df[0]/df[1]-1,hold['cost']<Fraction('98.18'))""")
add('markdown','## At the first anniversary\nDraw the coupon in one place only. Challenge an apparent loss by growing the original price to the first date.')
add('code',"""import roll
from fractions import Fraction as F
p,r=roll.inputs()
receipt=[('M5','2028-03-31',5)]
for state in ['before','paid','deferred']:
    cut=roll.event(p,r,state,receipt if state=='paid' else [])
    print(state,cut)
    assert (cut['wealth']==F(109250,1113)*F(105,100))==(state!='deferred')""")
add('markdown','## A principal reduction\nFind the first whole pound that covers a 50 pence fee at 6%. Explain the two coupon amounts.')
add('code',"""print(roll.stream(100,500,40))
threshold=min(i for i in range(1,101) if roll.amend(i,600)>=0)
print(threshold)
assert threshold==53""")
add('markdown','## A sign change\nCheck the placement confirmation and the cash account before comparing signed values.')
add('code',"""for funding,placement in [(0,0),(40,0),(0,40)]:
    lo,hi=[roll.pair(p,r,40,funding,q,placement) for q in [600,700]]
    print(funding,placement,lo['cash'],hi['wealth']-lo['wealth'])""")
add('markdown','## Two dates\nTry L and M before changing the schedule. Record the decrease under each required pair.')
add('code',"""import ladder
book=ladder.load()
for k,v in ladder.compare(book).items():
    print(k,v['change'],v['pass'])""")
add('markdown','## A changing coupon\nPrint the cash amount and factor separately. Find the first divergent projection that fails the twist.')
add('code',"""import reset_value as rv
for kind in ['fixed','reset']:
    print(kind,rv.case(book,'twist',kind))
first_fail=next(i for i in range(301) if not rv.case(book,'twist','reset',i)['passes'])
assert first_fail==218
print(first_fail)""")
add('markdown','## Settlement\nQuote in pounds per hundred and compare to the total cash amount. Which month is the last to pass?')
add('code',"""import transfer_price as tp
for n in (6,7):
    offer=tp.settle(n,F('99.50'),'excluding','per100')
    print(n,offer)
    assert offer['covers']==(n==6)""")
add('markdown','## Who keeps the last coupon?\nReconstruct the two September offers and check both parties. The sale price is in pennies at input.')
add('code',"""import rights
p=rights.packet()
for price_p in [7765,7770]:
    deal=rights.split(p|dict(offer_pence=price_p))
    assert deal['buyer']==-deal['margin']
    print(price_p,deal['margin'],deal['covers'])""")
add('markdown','## Delay the remittance\nFind the last admissible day. Inspect the unrounded result on both sides of the deadline.')
add('code',"""days=[n for n in range(366) if rights.split(p|dict(lag_days=n))['covers']]
print(max(days))
assert days==list(range(48))""")
add('markdown','## Two copies of the same total\nComplete N before opening the independent reassessment. Reconcile the observed first cash with the contractual schedule.')
add('code',"""import defence
for payments in [['27.20','106'],['28.20','104.95']]:
    paper=defence.examine(defence.load()|dict(recorded=payments))
    print(paper['reported'],paper['errors'],paper['review'])
    assert paper['reported']==paper['combined']""")
add('markdown','## Which clock failed?\nRun verify_cases.py first. Move only the curve observation. Recover the comparison time and name the owner.')
add('code',"""import mandate
h=mandate.packet()
print(mandate.audit(h)['curve'])
h['sources']['curve'][1]='2026-03-31T17:29Z'
assert mandate.audit(h)['curve']['failures']==['old']""")
add('markdown','## Reader receipts\nAttempt P on paper first. A complete job can still leave an unanswered content check.')
add('code',"""import json
from pathlib import Path
h=mandate.packet()
evidence=json.loads(Path('assessment/release_p.json').read_text())
result=mandate.decide(h,'P',evidence)
print(result['ask_controller'],result['reasons'])
assert mandate.decide(h,'recovered',mandate.bundle('recovered'))['ask_controller']""")
add('markdown','## The last six minutes\nDraw four observer slots before comparing assignments. An absent authorised role can be a stronger constraint than the deadline.')
add('code',"""import timing_review as tr
for name,staff in tr.cases().items():
    timing=tr.solve(staff)
    print(name,timing.get('finish'),timing['feasible'])
assert tr.solve(tr.cases()['two'])['minutes']==6""")
Path('Lab.ipynb').write_text(json.dumps(dict(nbformat=4,nbformat_minor=5,cells=cells,metadata={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}}),indent=2))
