"""Deterministic interest-date counterexamples. Currency GBP. No external inputs."""
import json
from pathlib import Path
from datetime import date,datetime,timedelta,timezone
from fractions import Fraction as F

D=date.fromisoformat
DAY=timedelta(days=1)
def load():
    return json.loads(Path("fixtures/boundaries.json").read_text())
def interest(principal,bp,start,stop,basis=360):
    if start>stop or basis not in (360,365) or type(principal)!=int or principal<0 or type(bp)!=int:
        raise ValueError("invalid interval or units")
    return F(principal*bp*(stop-start).days,10000*basis)
def pennies(q):
    """Round nonnegative GBP to integer pennies with ties upwards."""
    if q<0: raise ValueError('expected unsigned amount')
    return (q*100+F(1,2))//1
def postings(daily,days):
    # Differences of rounded cumulative entitlements, in pence.
    return [pennies(daily*i)-pennies(daily*(i-1)) for i in range(1,days+1)]
def lookback(reset,n,closed):
    if type(n)!=int or n<1: raise ValueError('positive business day lag required')
    while n:
        reset-=DAY
        if reset.weekday()<5 and reset not in closed:n-=1
    return reset
def owners(p,old_stop,new_start):
    r=p['roll']
    a,z=D(r['start']),D(r['stop'])
    if not (a<=old_stop<=z and a<=new_start<=z):raise ValueError('outside coverage')
    total=0
    faults={}
    while a<z:
        old=a<old_stop
        new=a>=new_start
        if old+new!=1:faults[str(a)]=old+new
        total+=interest(p['principal'],old*r['before_bp']+new*r['after_bp'],a,a+DAY)
        a+=DAY
    return dict(total=total,invalid_dates=faults)
def split(p,basis=360):
    fix,draw,opening,stop,pay=[D(p[k]) for k in ('fix','draw','opening','stop','payment')]
    if not fix<=draw<=opening<=stop<=pay or p['currency']!='GBP': raise ValueError('scope or chronology')
    def segment(s,t):return interest(p['principal'],p['loan_bp'],s,t,basis)
    carried=segment(draw,opening)
    earned=segment(opening,stop)
    invoice=segment(draw,stop)
    if carried+earned!=invoice:raise AssertionError('missing income')
    return dict(days=(stop-draw).days,opening=carried,earned=earned,invoice=invoice,
                daily_pence=(stop-draw).days*pennies(segment(draw,draw+DAY)),invoice_pence=pennies(invoice))
def funded(p):
    a=split(p)
    if len({f['id'] for f in p['funding']})!=len(p['funding']):raise ValueError('duplicate source')
    if any(f['start']!=p['draw'] for f in p['funding']) or sum(f['principal'] for f in p['funding'])!=p['principal']:
        raise ValueError('unreconciled funding')
    def costs(s,e):
        return sum(interest(f['principal'],f['bp'],D(p[s]),D(p[e])) for f in p['funding'])
    return dict(prior_expense=costs('draw','opening'),quarter_expense=costs('opening','stop'),
                prior_net=a['opening']-costs('draw','opening'),quarter_net=a['earned']-costs('opening','stop'))
def roll(day,rule,closed):
    if rule not in ('following','modified','none'):raise ValueError('unknown adjustment')
    def open_day(t):return t.weekday()<5 and t not in closed
    if rule=='none' or open_day(day):return day
    t=day
    while not open_day(t):t+=DAY
    if rule=='modified' and (t.year,t.month)!=(day.year,day.month):
        t=day
        while not open_day(t):t-=DAY
    return t
def changeover(p,rule,payment_only=False):
    r=p['roll']
    a,b,z=[D(r[k]) for k in ('start','boundary','stop')]
    due=roll(b,rule,{D(s) for s in r['closed']})
    if payment_only and due<b:raise ValueError('advance payment requires separate terms')
    reset=b if payment_only else due
    if not a<reset<z:raise ValueError('collapsed period')
    first=interest(p['principal'],r['before_bp'],a,reset)
    second=interest(p['principal'],r['after_bp'],reset,z)
    return dict(due=str(due),reset=str(reset),first=first,second=second,total=first+second)
def instant(s):
    t=datetime.fromisoformat(s)
    if t.tzinfo is None:raise ValueError('offset missing')
    return t.astimezone(timezone.utc)
def price_asof(clock,cutoff):
    obs,pub,recv,ok=[instant(clock[k]) for k in ('observed','released','received','accepted')]
    if not obs<=pub<=recv<=ok:raise ValueError('event order')
    t=instant(cutoff)
    if t<obs:state='unfixed'
    elif t<pub:state='await publication'
    elif t<recv:state='await feed'
    elif t<ok:state='await validation'
    else:return {'state':'confirmed','coupon_bp':clock['rate_bp']+clock['spread_bp']}
    return {'state':state,'coupon_bp':None}
def scenario_delta(clock,shock):
    # Loan leg only. Strict precedence, unknown order on exact ties.
    a,b=instant(shock),instant(clock['observed'])
    if a==b:raise ValueError('sequence required')
    loan=json.loads(Path('fixtures/dates.json').read_text())
    period=next(r for r in loan['coupons'] if r['id']=='B')
    if clock['observed'][:10]!=period['fix'] or loan['basis']!='Actual/360':raise ValueError('scope mismatch')
    return interest(loan['loan_gbp'],loan['loan_move_bp'] if a<b else 0,D(period['start']),D(period['stop']))
def run():
    p=load();c=p['clock']
    out={'360':split(p),'365':split(p,365),'funded':funded(p),
         'following':changeover(p,'following'),'modified':changeover(p,'modified'),
         'payment_only':changeover(p,'following',True)}
    d=interest(p['principal'],p['loan_bp'],D(p['draw']),D(p['draw'])+DAY,365)
    n=out['365']['days']
    posts=postings(d,n)
    out['pence']={'first_three':posts[:3],'posted':sum(posts),'daily_excess':out['365']['daily_pence']-sum(posts),
                  'restart_errors_after_days':[k for k in range(1,n) if pennies(F(pennies(d*k),100)+d)!=pennies(d*(k+1))]}
    t=D(out['following']['reset'])
    u=D(out['payment_only']['reset'])
    out['observation']={'own_calendar':str(lookback(t,2,set())),'payment_calendar':str(lookback(t,2,set(map(D,p['roll']['closed']))))}
    out['overlap']=owners(p,t,u)
    out['gap']=owners(p,u,t)
    out['states']={t:price_asof(c,'2026-06-29T'+t+'+01:00') for t in ('09:59','10:01','10:05','10:10','10:12')}
    out['shock_loan_only']={t:scenario_delta(c,'2026-06-29T'+t+'Z') for t in ('08:59','09:01')}
    for key,fn in [('late_funds',lambda:funded(dict(p,funding=[dict(f,start=p['opening']) for f in p['funding']]))),
                   ('tie',lambda:scenario_delta(c,c['observed'])),('advance',lambda:changeover(p,'modified',True))]:
        try:fn()
        except ValueError as err:out[key]={'hold':str(err)}
        else:raise AssertionError(key)
    Path('evidence/boundaries.json').write_text(json.dumps(out,default=str,indent=2))
    print('Invoice, carried, earned',*(out['360'][k] for k in ('invoice','opening','earned')))
if __name__=='__main__':run()
