"""Harbour H16.1. All clocks are consecutive month closes, all NII in GBP."""
from pathlib import Path
from statistics import median,mean
from hashlib import sha256
import json,csv
import bands15 as b
import carry16
H=(1,3)
MODELS=('carry','long','short')
def fixture():
    rows=[]
    for t in range(1,73):
        base=40000+200*t+[0,1200,-800,400][(t-1)%4]
        shift=0 if t<=30 else 1800 if t<=49 else -1200 if t<=60 else 600
        noise=[-600,0,600,0,1200,-300,-900,300,0][(t-1)%9]
        rows.append(dict(t=t,y=base+shift+noise,release=t+(3 if t in (29,43,49,56,67) else 1),
                         plans=[dict(h=h,issued=t-h,amount=base+(0 if h==1 else (600 if t%2 else -600))) for h in H]))
    return rows

def freeze(rows):
    if len(rows)!=72 or {r['t'] for r in rows}!=set(range(1,73)):raise ValueError('roster')
    book={}
    for r in rows:
        t=r['t']
        if any(type(x)!=int for x in (t,r['y'],r['release'])) or r['release']<=t:raise ValueError('outcome')
        if len(r['plans'])!=2 or {p['h'] for p in r['plans']}!=set(H):raise ValueError('horizons')
        for p in r['plans']:
            h=p['h']
            if any(type(x)!=int for x in (h,p['issued'],p['amount'])) or p['issued']!=t-h:raise ValueError('issue')
            book[t,h]=p['amount']
    folds=[]
    for h in H:
        for t in range(25,73):
            cut=t-h
            ids=sorted(r['t'] for r in rows if r['release']<=cut)
            if len(ids)<3:raise ValueError('short history')
            folds.append(dict(h=h,t=t,cut=cut,train=ids))
    return book,folds

def predict(rows):
    plans,folds=freeze(rows)
    y={r['t']:r['y'] for r in rows}
    for f in folds:
        ids,h,t=f['train'],f['h'],f['t']
        errors=[y[i]-plans[i,h] for i in ids]
        p=plans[t,h]
        f.update(plan=p,carry=y[ids[-1]],long=p+int(median(errors)),short=p+int(median(errors[-3:])))
    return folds

def metrics(e):
    up=sum(max(0,x) for x in e)
    down=sum(max(0,-x) for x in e)
    return dict(n=len(e),positive=up,negative=down,mae=mean(map(abs,e)),bias=mean(e),
                worst=min(e),below=sum(x< -2000 for x in e),cost=up+4*down,
                square=sum(x*x for x in e))
def card(rows):
    y={r['t']:r['y'] for r in rows}
    preds=predict(rows)
    return {str(h):{k:metrics([y[f['t']]-f[k] for f in preds if f['h']==h]) for k in MODELS} for h in H}

def quay():
    d=b.load()
    out={}
    for day in [c['issued'] for c in d['cards']]+['2028-12-31','2029-01-05','2029-01-12','2029-01-20']:
        q=b.assess(d,b.D(day))
        out[day]=[dict(target=r['month'],issued=r['issued'],plan=r['centre'],release=r['release'],error=r['value']-r['centre']) for r in q['rows'] if r['status']=='scored']
    return out

def investigation():
    d=json.loads(Path('evidence/folds.json').read_text())
    y=d['y'];tests=d['tests']
    out={}
    for mode in ('random','purged','rolling'):
        rows=[]
        for i in tests:
            ids=[j for j in range(len(y)) if (mode=='rolling' or j not in tests) and (mode=='random' or j+2<=i)]
            near=min(ids,key=lambda j:(abs(i-j),j))
            row=dict(i=i,train=ids,late=[j for j in ids if j+2>i],near=near,distance_error=y[i]-y[near])
            for key in ('first','revised'):
                z=d[key]
                row[key]=y[i]-z[i]-mean(y[j]-z[j] for j in ids)
            rows.append(row)
        out[mode]=dict(rows=rows,scores={k:mean(abs(r[k]) for r in rows) for k in ('distance_error','first','revised')})
    return out
def run():
    rows=json.loads(Path('fixtures/harbour16.json').read_text())
    pred=predict(rows)
    result=dict(quay=quay(),card=card(rows),investigation=investigation(),predictions=pred,
                roster_sha256=sha256(json.dumps(freeze(rows)[1],sort_keys=True).encode()).hexdigest())
    Path('evidence/trial16.json').write_text(json.dumps(result,indent=2)+'\n')
    with open('evidence/scorecard16.csv','w',newline='') as file:
        w=csv.writer(file);w.writerow(['h','t','origin','model','forecast','actual','error','loss'])
        for f in pred:
            for k in MODELS:
                y=next(r['y'] for r in rows if r['t']==f['t'])
                e=y-f[k]
                w.writerow([f['h'],f['t'],f['cut'],k,f[k],y,e,max(e,-4*e)])
    return result
def group(cap):
    if type(cap)!=int or cap<0:raise ValueError('capacity')
    def cost(x):return max(x,-4*x)
    result=[]
    for parent,eur in ((-4000,5000),(-1000,-1250)):
        translated=eur*80//100
        used=min(max(0,-parent),max(0,translated),cap)
        result.append(dict(combined=parent+translated,used=used,points=cost(parent+used)+cost(translated-used)))
    return result

def branch(exercise):
    if type(exercise)!=bool:raise ValueError('scenario')
    premium=sum((36500000 if exercise and day>=16 else 73000000)*2//36500 for day in range(1,32))
    errors=[p-premium for p in (60000,124000,110000)]
    return dict(premium=premium,earnings_errors=errors,points=[max(x,-4*x) for x in errors])

def queue(events,merge):
    pending=0;out=[]
    for close in range(52,58):
        targets=[t for day,t in events if day==close]
        n=len(set(targets)) if merge else len(targets)
        pending=max(0,pending+n-1)
        out.append(pending)
    return out

def exercise(errors,release,actual,w):
    ids=[i for i,x in enumerate(release) if x<=7]
    if len(ids)<3 or len(errors)!=len(release):raise ValueError('history')
    forecasts=[21000+median(errors[i] for i in j) for j in [ids,ids[-3:]]]
    return [[p,max(actual-p,w*(p-actual))] for p in forecasts]

def analyse(rows):
    y={r['t']:r['y'] for r in rows}
    released={r['t']:r['release'] for r in rows}
    predictions=predict(rows)
    diagnostics={}
    events=[]
    for h in H:
        for k in MODELS:
            ff=[r for r in predictions if r['h']==h]
            e=[y[f['t']]-f[k] for f in ff]
            adj=[f[k]-f['plan'] for f in ff]
            bad=[(released[f['t']],f['t']) for f,x in zip(ff,e) if x< -2000]
            if k=='short':events+=bad
            diagnostics[str(h)+k]=dict(blocks=[metrics(e[i:i+12]) for i in range(0,48,12)],
                movement=sum(abs(a-b) for a,b in zip(adj,adj[1:])),
                excess=sum(max(-x-2000,0) for x in e),exceptions=bad)
    return dict(diagnostics=diagnostics,separate=queue(events,False),merged=queue(events,True),
                transfers={k:group(k) for k in (0,2000,2400,3000,6000)},branch=[branch(False),branch(True)])

if __name__=='__main__':
    print(run()['card'])
    Path('evidence/decision16.json').write_text(json.dumps(analyse(json.loads(Path('fixtures/harbour16.json').read_text())),indent=2)+'\n')
