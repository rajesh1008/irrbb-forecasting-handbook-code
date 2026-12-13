"""Chapter 15. Local comparisons, no connections or approvals."""
from pathlib import Path
from html import escape
from fractions import Fraction as F
import json
import bands15 as b

def fir(n,loan,deposit,rise=100):
    if any(type(v)!=int for v in (n,loan,deposit,rise)) or not (28<=n<=31 and 1<=loan<=n and 1<=deposit<=n and 0<=rise<=100):
        raise ValueError('date or increase')
    base=n*400
    out={}
    for method,start in [('dated',loan),('shortcut',1)]:
        income=600*n+(n-start+1)*rise
        costs=[200*n+(n-deposit+1)*bp for bp in [25,50,75]]
        net=[income-x for x in costs]
        changes=[v-base for v in net]
        out[method]=dict(income=income,costs=costs,net=net,changes=changes,refer=min(changes)<-500)
    return out

def change(d,need):
    if need not in [1,2]:raise ValueError('miss trigger')
    q=b.assess(d,b.D('2029-01-20'))['rows']
    if any(r['status']!='scored' for r in q):raise ValueError('incomplete assessment')
    wide=False
    paths=[]
    for i,r in enumerate(q):
        # Determine eligibility at issue independently of final settlement.
        available=b.assess(d,b.D(r['issued']))['rows'][:i]
        for j in range(need,len(available)+1):
            if all(x.get('inside')==0 for x in available[j-need:j]):wide=True
        radius=3000 if wide else 2000
        c=r['centre']
        paths.append((r['month'],radius,b.score(c-radius,c+radius,r['value'])['score']))
    return dict(path=paths,total=sum(x[2] for x in paths))

def windows(q):
    return [sum(x['inside'] for x in q[i:i+3]) for i in range(len(q)-2)]

def birch(mortgage,bp,start=1,early=0):
    if any(type(x)!=int for x in [mortgage,bp,start,early]) or not (1<=mortgage<=31 and 1<=start<=31 and 0<=early<=5475000 and bp in (40,60)):
        raise ValueError('terms')
    delta=(32-mortgage)*160-F(bp*(5475000*(32-start)+early*(start-1)),3650000)
    return delta,delta<-500

def branch(bp,events):
    if bp not in (30,40,50):raise ValueError('savings offer')
    remaining=292000000
    daily=[]
    if any(type(k)!=int or not 1<=k<=30 or type(v)!=int or v<0 for k,v in events.items()):raise ValueError('transfer')
    for day in range(1,31):
        remaining-=events.get(day,0)
        if remaining<0:raise ValueError('overdrawn')
        gross=365000000*(800+60*(day>=11))
        cost=73000000*600+remaining*(300+bp)+(292000000-remaining)*540
        daily.append(F(gross-cost,3650000))
    return sum(daily)

def joint(p,e,fx=80):
    ids=set('ABCD')
    if set(p)!=ids or set(e)!=ids or type(fx)!=int or fx<=0:raise ValueError('joint keys or price')
    return [40000+p[k]+F((50000+e[k])*fx,100) for k in sorted(ids)]

def make():
    d=b.load()
    assert sorted(d['prior_absolute_errors'])[15]==2500
    table=[];blocks={};rolling={}
    for policy in ('first','latest'):
        for cut in ('2028-12-31','2029-01-05','2029-01-12','2029-01-20'):
            for radius in [2000,2500,3000]:
                a=b.assess(d,b.D(cut),radius,policy)
                s=a['sums']
                table.append([cut,policy,radius,s['inside'],a['n'],a['pending'],s['width'],s['below'],s['above'],s['score']])
                if cut=='2029-01-20':
                    q=a['rows']
                    if radius==2000:rolling[policy]=windows(q)
                    if policy=='first':blocks[radius]=[sum(x['score'] for x in q[i:i+4]) for i in (0,4,8)]
    pairs=[(20,25),(20,50),(16,50),(16,75)]
    grid=[[n,r,b.savings(r,blocks=n),(n,r) in pairs] for n in (20,16) for r in (25,50,75)]
    counts=b.bootstrap()
    ordered=sorted(counts.elements())
    sides=[ordered[(k*len(ordered)+9)//10-1] for k in (1,9)]
    lo,hi=sorted(b.savings(r) for r in sides)
    pa=dict(zip('ABCD',[3000,-3000,1000,-1000]))
    eu=dict(zip('ABCD',[-3750,3750,1250,-1250]))
    group={fx:joint(pa,eu,fx) for fx in (77,78,80,84)}
    switched=joint(pa,dict(eu,A=eu['B'],B=eu['A']))
    india=[[bp,branch(bp,{}),branch(bp,{16:73000000}),branch(bp,{26:73000000})] for bp in (30,40,50)]
    local=[[m,r,*birch(m,r)] for m in (16,26) for r in (40,60)]
    edge=[[x,str(float(birch(26,40,11,x)[0])),birch(26,40,11,x)[1]] for x in (0,1825000,1825365,2737500)]
    trial=[change(d,i) for i in (1,2)]
    case=dict(rows=table,blocks=blocks,rolling=rolling,triggers=trial,grid=grid,percentiles=sides,
              histories=sum(sides[0]<=x<=sides[1] for x in ordered),group=group,switched=switched,india=india,birch=local,early=edge)
    html=['''<!doctype html><html lang="en-GB"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Uncertainty review · 15</title><style>body{font:17px/1.5 system-ui;margin:3% auto;max-width:65rem;padding:1em;color:#123354}h2,th{color:#00665e}section{overflow:auto}td,th{padding:.35em .6em;border-bottom:1px solid #cadce3;text-align:right;white-space:nowrap}tr:nth-child(even){background:#eff6f8}table{border-collapse:collapse}p{max-width:72ch}</style><h1>Uncertainty review</h1><p>Private synthetic study · 15.12 · offline · no approvals. GBP unless specified.</p>''']
    def show(title,cols,rows):
        html.append('<h2>'+escape(title)+'</h2><section tabindex="0"><table><thead><tr>'+''.join('<th scope="col">'+escape(v)+'</th>' for v in cols.split('|'))+'</tr></thead><tbody>')
        for row in rows:html.append('<tr>'+''.join('<td>'+escape(str(x))+'</td>' for x in row)+'</tr>')
        html.append('</tbody></table></section>')
    show('Fenwick · annual gain at +100 bp · January offers','Blocks|Offer bp|Gain|Permitted in 15.4',grid)
    html.append(f'<p>Management choices on 20 blocks before restrictions. Compare the three gains to 53000. Joint scenario envelope after restrictions uses only permitted rows across both plans. Each gain uses its own base.</p><p>Parameter experiment on 20 blocks · resampled mean endpoints {sides[0]} and {sides[1]} bp, gains {lo} to {hi}, {case["histories"]} of 256 histories inclusive. No probability assigned to management choices.</p>')
    show('Quay · next month accrued interest · 80% aim','Review UTC 17h|Policy|Radius|Inside|Scored|Pending|Width sum|Below £|Above £|Score sum',table)
    html.append('<p>Inclusive. Only compare totals over the same roster. A later statement may change the finance ranking. Keep the first release for operations. <a href="quay15.csv">Inspect first releases at radius 2000</a>.</p>')
    show('Quay · first releases by target block','Radius|Jan–Apr|May–Aug|Sep–Dec',[[k,*v] for k,v in blocks.items()])
    show('Birch Lane · May immediate offers','Mortgage day|Savings bp|Change|Refer',local)
    show('Birch Lane · 40 bp from day 11, late mortgage','Early GBP|Change GBP|Refer',edge)
    show('Group · translated joint levels in GBP','Pence per EUR|A|B|C|D',[[k,*v] for k,v in group.items()])
    show('Branch · 30 day interest in INR','Savings bp|No move|Day 16|Day 26',india)
    html.append('<p>Product, allocation and transfer scenarios have no realised coverage statistic. See decisions15.json for rolling counts and trigger paths.</p></html>')
    Path('evidence/uncertainty15.html').write_text(''.join(html))
    Path('evidence/decisions15.json').write_text(json.dumps(case,default=str,indent=2)+'\n')
    return case
if __name__=='__main__':print(make()['blocks'])
