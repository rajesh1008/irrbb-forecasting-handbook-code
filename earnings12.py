"""E12.1. Half-open dates, simple ACT/365 fixed, positive gross legs in GBP."""
from datetime import date,timedelta
from fractions import Fraction as F
from pathlib import Path
import json,csv

def april(day):return date(2027,4,day)
start=april(1)
end=date(2027,5,1)
principal=3650000

def accrue(segments,left=start,right=end):
    if right<=left:raise ValueError('interval')
    intervals=sorted(segments)
    cursor=left;total=0;days={}
    for a,b,p,r in intervals:
        if a!=cursor or b<=a or b>right or type(p)!=int or type(r)!=int or p<0:raise ValueError('coverage or unit')
        cursor=b
        total+=F((b-a).days*p*r,3650000)
        while a<b:
            days[a]=(p,r,F(p*r,3650000));a+=timedelta(days=1)
    if cursor!=right:raise ValueError('missing tail')
    assert total==sum(z[2] for z in days.values())
    exposure=sum(z[0] for z in days.values())
    return dict(gross=total,amount_days=exposure,mean_principal=F(exposure,len(days)),
                weighted_bp=total*3650000/exposure if exposure else None,
                simple_product=F(exposure*sum(z[1] for z in days.values()),len(days)*3650000)),days

def release(day,bp):
    return ([(start,april(day),0,bp)] if day!=1 else [])+[(april(day),end,principal,bp)]

def run():
    p=principal
    entries=dict(early=release(1,500),late=release(30,500),funding=release(1,300),
                 reset=[(start,april(11),p,400),(april(11),end,2*p,700)],
                 rival=[(start,april(11),p,700),(april(11),april(21),2*p,700),(april(21),end,2*p,400)],
                 deposit=release(1,200),line=release(11,500),early_line=release(10,500))
    accounts={};daily=[]
    for name,segments in entries.items():
        accounts[name],rows=accrue(segments)
        daily.extend([name,d,*v] for d,v in rows.items())
    def gross(k):return accounts[k]['gross']
    margins={k:gross(k)-gross('funding') for k in ('early','late')}
    for k in ('line','early_line'):margins[k]=gross('reset')-gross('deposit')-gross(k)
    return dict(version='E12.1',origin='2027-03-31',basis='simple ACT/365 fixed',accounts=accounts,net=margins),daily

if __name__=='__main__':
    summary,daily=run()
    with open('evidence/april12.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['leg','day','GBP','annual_bp','interest_GBP']);w.writerows(daily)
    Path('evidence/earnings12.json').write_text(json.dumps(summary,default=str,indent=2)+'\n')
    print(summary['net'])
