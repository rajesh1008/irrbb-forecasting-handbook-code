"""Field End F17.1. Exact GBP and invented discount factors, no data connection."""
from fractions import Fraction as F
from pathlib import Path
import csv,json
AMT=3650000
def terms(paid,day,offer,reset):
    if any(type(x)!=int for x in (paid,day,offer,reset)) or not (0<=paid<=AMT and 1<=day<=366 and 0<=offer<=100 and 1<=reset<=366):
        raise ValueError('outside exercise')
def cell(paid,day,offer,reset=1,channel='internal',tier=False):
    terms(paid,day,offer,reset)
    if channel not in ('internal','floating','fixed') or type(tier)!=bool:raise ValueError('terms')
    # External proceeds earn 3% initially. All assets and deposits mature at end of year two.
    lost=paid if channel=='internal' else 0
    cash=paid-lost
    quoted=offer+(20 if tier and AMT-lost<2600000 else 0)
    before=day-1
    active=366-max(day,reset)
    whole=max(0,day-reset)
    d=3650000
    base1=F(400*AMT*365-(600*paid-300*cash-200*lost)*(366-day),d)
    base2=F(400*AMT-600*paid+300*cash+200*lost,10000)
    responsive=AMT-paid+(cash if channel=='floating' else 0)
    a=F(100*(AMT*before+responsive*(366-day)),d)
    l=F(offer*AMT*whole+quoted*(AMT-lost)*active,d)
    ire=a-l
    second=F(100*responsive-quoted*(AMT-lost),10000)
    base=F(96*base1+92*base2,100)
    changed=F(95*(base1+ire)+90*(base2+second),100)
    return dict(asset=a,savings=l,base1=base1,ire=ire,base2=base2,second=second,base=base,changed=changed,evs=changed-base)
def grid(day=186,reset=1,channel='internal',tier=False):
    return [dict(paid=p,offer=b,**cell(p,day,b,reset,channel,tier)) for p in range(0,1460001,365000) for b in (25,40,50,60,75)]
def corners(day=186,reset=1,channel='internal',tier=False,metric='ire'):
    vals=[cell(p,day,b,reset,channel,tier)[metric] for p in (0,1460000) for b in (25,75)]
    return vals,vals[3]-vals[1]-vals[2]+vals[0]
def weights(q):
    if type(q) not in (int,F) or not 0<=q<=F(1,2):raise ValueError('infeasible')
    w=[q,F(1,2)-q,F(1,2)-q,q]
    return {'weights':w,'rho':4*q-1,**{k:sum(a*b for a,b in zip(w,corners(metric=k)[0])) for k in ('ire','evs')}}

def eligibility(rows):
    sums={};ids=set()
    for currency,key,amount,years in rows:
        if (currency,key) in ids or currency not in ('EUR','GBP') or type(amount)!=int or amount<=0 or type(years)!=int or years<0:raise ValueError('portfolio')
        ids.add((currency,key))
        pair=sums.setdefault(currency,[0,0])
        pair[0]+=amount*years;pair[1]+=amount
    if set(sums)!={'EUR','GBP'}:raise ValueError('missing currency')
    return {k:dict(numerator=a,amount=b,average=F(a,b),within=a<=5*b) for k,(a,b) in sums.items()}

def payment_cost(rows,pence):
    if sum(x for x,t in rows)!=40 or any(x<=0 or str(t+1) not in pence for x,t in rows):raise ValueError('schedule')
    return dict(years=F(sum(x*t for x,t in rows),40),cost=sum(x*100*pence[str(t+1)] for x,t in rows))

def branch(route,bp,day=16):
    if route not in ('none','loan','locked','open') or type(day)!=int or not 1<=day<=31 or bp not in (20,50):raise ValueError('branch')
    totals=[]
    for shock in (0,1):
        v=0
        for i in range(1,31):
            loan=100;save=80;new=0
            if i>=day and route!='none':
                save-=20
                if route=='loan':loan-=20
                else:new=20
            v+=loan*(800+shock*60*(i>=11))-save*(300+shock*bp)-20*600-new*(540+60*shock*(route=='open'))
        totals.append(v)
    return dict(base=totals[0],changed=totals[1],gain=totals[1]-totals[0])

def allowed(route,day=186,reset=1,annual=15000,value=20000,conditional=False):
    rows=[]
    for bp in range(101):
        v=cell(1460000,day,bp,reset,route,conditional and bp<50)
        if v['ire']>=annual and v['evs']>=value:rows.append(bp)
    return rows
def validate(rows):
    required={(k,r['paid'],r['offer']) for k in ('internal','fixed','floating','tier') for r in grid()}
    for row in rows:
        kind=row['kind'];p=row['paid'];b=row['offer']
        key=kind,p,b
        if key not in required:raise ValueError('duplicate or scope')
        required.remove(key)
        calc=cell(p,186,b,1,'internal' if kind=='tier' else kind,kind=='tier')
        if row!=dict(kind=kind,paid=p,offer=b,**calc):raise ValueError('cell')
    if required:raise ValueError('missing')
    return len(rows)
def show(rows,accepted):
    html=['''<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Field End · 17</title>
<style>body{font:17px/1.5 system-ui;margin:auto;padding:1em;max-width:55rem;color:#123354}section{overflow:auto}td,th{padding:.4em .65em;text-align:right;white-space:nowrap}table{width:100%;border-spacing:3px}td{background:#dff1eb}td.low{background:#ffecdb}h2,caption{text-align:left;color:#006451;font-weight:bold}</style><h1>Field End · Decision comparison</h1>
<p>Local synthetic F17.1 · GBP · Payment day 186 · Offer from day one · Two year valuation. Columns show savings increases in basis points. A down arrow marks an amount below the relevant minimum. <a href="surface17.csv">Download exact values</a>.</p>''']
    for kind,title in [('internal','Internal repayment'),('fixed','External · locked cash'),('floating','External · floating cash'),('tier','Internal · bonus below £2.6 million')]:
        html.append('<h2>'+title+'</h2>')
        if kind in accepted:
            html.append('<p>Largest whole offer meeting both conditions at £1.46 million payment: <strong>'+str(max(accepted[kind]))+' bp</strong></p>')
        for metric,limit,label in [('ire',15000,'Annual gain'),('evs',20000,'Value increase')]:
            html.append(f'<section tabindex="0"><table><caption>{label} · minimum £{limit:,}</caption><thead><tr><th>Paid GBP</th>'+''.join(f'<th scope="col">{v} bp</th>' for v in (25,40,50,60,75))+'</tr></thead><tbody>')
            for paid in range(0,1460001,365000):
                html.append(f'<tr><th scope="row">{paid:,}</th>')
                for r in sorted((x for x in rows if x['kind']==kind and x['paid']==paid),key=lambda x:x['offer']):
                    x=r[metric];flag=x<limit
                    html.append(('<td class="low">↓ ' if flag else '<td>')+f'{float(x):,.2f}</td>')
                html.append('</tr>')
            html.append('</tbody></table></section>')
    html.append('<p>No probabilities attached. Decisions require terms, source of funds and approval. See Chapter 17.</p></html>')
    Path('evidence/surface17.html').write_text(''.join(html))

def run():
    d=json.loads(Path('fixtures/field17.json').read_text())
    if [d[k] for k in ('id','unit','payment_day','reset','annual_min','value_min')]!=['F17.1','GBP',186,1,15000,20000]:raise ValueError('fixture version')
    routes=('internal','fixed','floating')
    rows=[dict(kind=k,**r) for k in (*routes,'tier') for r in grid(channel='internal' if k=='tier' else k,tier=k=='tier')]
    validate(rows)
    accepted={k:allowed(k) for k in routes}
    results=dict(accepted=accepted,shared=sorted(set.intersection(*(set(x) for x in accepted.values()))),
        conditional=allowed('internal',conditional=True),
        thresholds=[(p,cell(p,186,50,tier=True)['ire']) for p in (1050000,1050001)],
        weights=[weights(F(i,8)) for i in range(5)],currency=eligibility(d['portfolios']),
        schedules={k:payment_cost(v,d['pence']) for k,v in d['schedules'].items()},
        branch={f'{r}-{day}':[branch(r,b,day) for b in (20,50)] for r in ('none','loan','locked','open') for day in (16,17)},
        cases={f'{day}-{s}':{k:corners(day,s,metric=k) for k in ('ire','evs')} for day,s in [*d['assessments'],[1,1],[186,1],[186,91],[186,246],[365,1],[366,1]]})
    Path('evidence/surface17.json').write_text(json.dumps(results,default=str,indent=2)+'\n')
    with open('evidence/surface17.csv','w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    show(rows,accepted)
    return results
if __name__=='__main__':print({k:max(v) for k,v in run()['accepted'].items()})
