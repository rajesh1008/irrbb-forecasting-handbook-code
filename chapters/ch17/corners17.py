"""Field End. Whole-year matched rate changes, pounds."""
from pathlib import Path
import json
def grid(route):
    if route not in ('internal','floating','fixed'):raise ValueError('unknown proceeds')
    a=[]
    for paid in (0,1460000):
        loans=3650000-paid
        deposits=loans if route=='internal' else 3650000
        cash=deposits-loans
        a.append([(loans*100+cash*(100 if route=='floating' else 0)-deposits*offer)//10000 for offer in (25,75)])
    return dict(amounts=a,interaction=a[1][1]-a[1][0]-a[0][1]+a[0][0])
if __name__=='__main__':
    Path('evidence/corners17.json').write_text(json.dumps({r:grid(r) for r in ('internal','floating','fixed')},indent=2)+'\n')
