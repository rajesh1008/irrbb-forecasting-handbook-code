"""Local review simulation. The decision is readiness to ask a human, never publication."""
from copy import deepcopy
from datetime import datetime,timedelta
from pathlib import Path
import json,csv,desk

def packet():
    return json.loads(Path('fixtures/mandate.json').read_text())
def instant(s):
    d=datetime.fromisoformat(s)
    if d.utcoffset() is None:raise ValueError('timezone')
    return d
def inspect(row,cut,rule):
    label,obs,known,_=row
    a,b=map(instant,(obs,known))
    elapsed=cut-a
    errors=[]
    if (label,row[-1])!=rule:errors.append('version or rule')
    if b<a:errors.append('impossible order')
    if b>cut:errors.append('late')
    if elapsed<timedelta(0):errors.append('future')
    if elapsed>timedelta(minutes=rule[1]):errors.append('old')
    return dict(age_seconds=int(elapsed.total_seconds()),failures=errors)
def audit(p):
    plan,tape=desk.inputs()
    rules={'plan':(plan['plan'],10080),'positions':(plan['entity_id'],240),
           'curve':(plan['curve_set'],30),'scenarios':(plan['scenario_set'],43200),'response':('M2',10080)}
    if p['mandate']!='H1' or p['origin']!=plan['origin_at'] or set(p['sources'])!=set(rules):
        raise ValueError('frozen scope')
    if p['candidate']!=['C2','X2','W2'] or p['prior']!=['C1','X1','W1'] or p['owner']!='reporting controller':
        raise ValueError('authority or target')
    origin,check,meeting=map(instant,(p['origin'],p['check'],p['meeting']))
    if not origin<check<=meeting or p['meeting']!='2026-04-01T09:00Z':raise ValueError('calendar')
    result={k:inspect(row,origin,rules[k]) for k,row in p['sources'].items()}
    if max(instant(row['known_at']) for row in tape)>instant(p['sources']['positions'][2]):
        result['positions']['failures'].append('tape incomplete')
    result['permission']=inspect(p['permission'],check,('H1',30))
    return result
def expected():
    with open('evidence/C2.csv',newline='') as f:rows=list(csv.DictReader(f))
    for r in rows:
        for k in ('risk_horizon','base_gbp','shock_gbp','delta_gbp'):r[k]=int(r[k])
    if len(rows)!=8 or any(r['model_id']!='M2' or r['cube_id']!='C2' for r in rows):
        raise ValueError('target')
    return dict(cube='C2',extract='X2',workbook='W2',rows=rows,commentary=list(map(desk.sentence,rows)))
def bundle(case):
    rec=json.loads(Path('evidence/receipts.json').read_text())
    return [v for v in rec if v['served_id'].startswith(case+'-')]
def decide(p,case,receipts,job='complete',withdrawn=False):
    checks=audit(p)
    problems=[k for k,v in checks.items() if v['failures']]
    if job!='complete':problems.append('job')
    if withdrawn is not False:problems.append('withdrawn')
    target=expected()
    for role in ('treasury','executive'):
        for view in ('chart','commentary'):
            found=[r for r in receipts if (r['audience'],r['view_name'])==(role,view)]
            if len(found)!=1:problems.append(role+'/'+view+' coverage');continue
            x=found[0]
            if x['served_id']!='-'.join([case,role,view]):problems.append(role+'/'+view+' attempt')
            if [x['cube_id'],x['extract_id'],x['workbook']]!=p['candidate']:problems.append(role+'/'+view+' version')
            if x['content_hash']!=desk.digest(desk.deliver(target,view)):problems.append(role+'/'+view+' content')
    if len(receipts)!=4:problems.append('receipt count')
    return dict(ask_controller=not problems,reasons=problems,clocks=checks)
def run():
    p=packet()
    out={}
    for case in ('stale','failed','wrong_cell','correction','blind','recovered'):
        out[case]=decide(p,case,bundle(case),'failed' if case=='failed' else 'complete',case=='correction')
    for k,t in [('curve','2026-03-31T17:29Z'),('response','2026-03-31T18:01Z'),('permission','2026-04-01T08:56Z')]:
        r=deepcopy(p)
        if k=='permission':r['check']=t
        else:r['sources'][k][2 if k=='response' else 1]=t
        out[k]=decide(r,'recovered',bundle('recovered'))
    for k,v in out.items():print(k,v['ask_controller'],v['reasons'])
    Path('evidence/mandate.json').write_text(json.dumps(out,indent=2))

def learner(case,attempt):
    return [dict(r,served_id='-'.join((attempt,r['audience'],r['view_name']))) for r in bundle(case)]

if __name__=='__main__':
    run()
    for case,tag in [('stale','P'),('blind','Q')]:
        data=learner(case,tag)
        Path('assessment/release_'+tag.lower()+'.json').write_text(json.dumps(data,indent=2))
