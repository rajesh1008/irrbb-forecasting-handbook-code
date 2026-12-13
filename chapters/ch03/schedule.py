"""Monthly income on a single planned advance. GBP fractions, no compounding."""
from fractions import Fraction as F
from pathlib import Path
import json,desk
from windows import label,month
def packet():
    return json.loads(Path('fixtures/draw.json').read_text())
def schedule(p,events,response):
    plan,tape=desk.inputs()
    pos,_=desk.freeze_plan(plan,tape)
    if (p['origin'],p['entity'],p['currency'])!=(plan['origin_at'],plan['entity_id'],plan['currency']):
        raise ValueError('scope')
    if type(response)!=int or not 0<=response<=100:raise ValueError('response')
    if any(lag!=0 for _,_,lag in pos.values()):raise ValueError('requires instant reset')
    if len(events)>1:raise ValueError('single draw only')
    if events:
        e=events[0]
        if not e['id'] or type(e['boundary'])!=int or not 0<=e['boundary']<=12:raise ValueError('draw')
        if any(type(e[k])!=int or e[k]<0 for k in pos) or not e['loan'] or e['loan']!=e['deposit']+e['other']:
            raise ValueError('funding')
    book={k:v[0]*1000000 for k,v in pos.items()}
    move=dict(loan=plan['shocks_bp']['up'],deposit=response,other=0)
    if move['loan']!=100:raise ValueError('shock size')
    rows=[]
    first=month(p['origin'][:10])+1
    for i in range(12):
        before=book.copy()
        event=next((e for e in events if e['boundary']==i or i==11 and e['boundary']==12),None)
        if event:
            book={k:book[k]+event[k] for k in book}
        earning=before if event and event['boundary']==12 else book
        if book['loan']!=book['deposit']+book['other']:raise AssertionError('unbalanced month')
        def income(up):
            return sum(F((1 if k=='loan' else -1)*earning[k]*(pos[k][1]+up*move[k]),120000) for k in pos)
        a,b=income(0),income(1)
        rows.append(dict(month=label(first+i),prior=before,event=event,earning=earning,close=book,base=a,up=b,delta=b-a))
    return dict(rows=rows,totals={k:sum(r[k] for r in rows) for k in ('base','up','delta')})
def bridge(p,old=50,new=75):
    q=[schedule(p,ev,r)['totals'] for ev in ([],[p['event']]) for r in (old,new)]
    a,b,c,d=[v['delta'] for v in q]
    return dict(levels=q,change=d-a,volume=c-a,response=b-a,interaction=d-b-c+a,
                volume_first=[c-a,d-c],response_first=[b-a,d-b],
                average_volume=(c-a+d-b)/2,average_response=(b-a+d-c)/2)
def run():
    p=packet()
    out={str(i):schedule(p,[dict(p['event'],boundary=i)],50) for i in (9,11,12)}
    out['bridge']=bridge(p,desk.inputs()[0]['betas']['M2'],p['new_response_bp'])
    for k,e in [('duplicate',[p['event']]*2),('gap',[dict(p['event'],other=0)])]:
        try:schedule(p,e,50)
        except ValueError as err:out[k]=str(err)
        else:raise AssertionError(k)
    Path('evidence/draw.json').write_text(json.dumps(out,default=str,indent=2))
    print([out[str(i)]['totals'] for i in (9,11,12)],out['bridge'])
if __name__=='__main__':run()
