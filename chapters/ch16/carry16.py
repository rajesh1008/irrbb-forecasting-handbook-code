"""First-authorised statements only. Quay 2028, fixed 17:00 UTC origins."""
from pathlib import Path
import json
import bands15 as b

def source(d,day):
    rows=b.assess(d,day)['rows']
    pool=[r for r in rows if r['status']=='scored']
    if not pool:return None
    row=max(pool,key=lambda r:r['month'])
    return {k:row[k] for k in ('month','release','version','value')}

def issue(d):
    return [dict(origin=r['issued'],target=r['month'],source=source(d,b.D(r['issued'])),plan=r['centre'])
            for r in sorted(d['cards'],key=lambda r:r['month'])]

def evaluate(d):
    cards=issue(d)
    realised=b.assess(d,b.D('2029-01-20'))['rows']
    if any(x['status']!='scored' for x in realised):raise ValueError('incomplete outcomes')
    errors=[]
    for i,row in enumerate(cards):
        if row['source'] is None:continue
        assert row['target']==realised[i]['month'] and row['source']['release']<=row['origin']
        y=realised[i]['value']
        # The preceding target is deliberately used only as a negative control.
        wrong=realised[i-1]
        errors.append(dict(target=row['target'],actual=y,carry=y-row['source']['value'],plan=y-row['plan'],
                           invalid_shift=y-wrong['value'],unavailable=wrong['release']>row['origin']))
    totals={key:dict(signed=sum(r[key] for r in errors),absolute=sum(abs(r[key]) for r in errors))
            for key in ('carry','plan','invalid_shift')}
    return dict(issues=cards,paired=errors,totals=totals)
if __name__=='__main__':
    report=evaluate(b.load())
    Path('evidence/carry16.json').write_text(json.dumps(report,indent=2)+'\n')
    print(report['totals'])
