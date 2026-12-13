"""Standalone teaching workpapers. Amounts in the currencies shown."""
from fractions import Fraction as F
from pathlib import Path
import json
def net(principal,bp,days):
    return F(principal*bp*days,3650000)
def orchard(days,fix,eligible=0):
    plan=net(3650000,500,days)-net(2920000,200,days)-net(730000,300,days)
    high=plan+net(3650000,80,days-fix+1)-net(2920000,50,days)
    return plan,high,high-(net(eligible,100,20) if eligible else net(730000,200,20))
def group(scale=F(1),fx=F(85,100),deposit=60):
    home=[net(7300000,r,30) for r in (300,360)]
    office=[net(10950000,200-r,30)+net(3650000*scale,k,15) for r,k in ((0,200),(deposit,260))]
    b=home[0]+office[0]*F(85,100);s=home[1]+office[1]*fx
    return b,s,s-b
def branch(day):
    base=net(365000000,800,30)-net(292000000,300,30)-net(73000000,600,30)
    high=base+net(365000000,90,20)-net(292000000,60,30)
    final=high-net(73000000,200,31-day)
    return base,high,final,final-base
def alder(fix,internal):
    b=net(3650000,600,30)-net(2190000,200,30)-net(1460000,400,30)
    m=net(3650000,100,31-fix)-net(2190000,50,30)
    inc=-net(730000,150 if internal else 250,15 if internal else 20)
    return b,m,m+inc,b+m+inc,m+inc < -500
def run():
    return dict(orchard_GBP=[orchard(30,i,e) for i,e in [(16,0),(17,0),(17,730000),(17,2920000)]],
      group_GBP=[group(0),group(),group(fx=F(9,10)),group(F(1,2)),group(0,deposit=32)],
      branch_INR=[branch(i) for i in (16,22,23)],
      october_INR=[net(365000000,90,31)-net(p,60,31) for p in [219000000,292000000]],
      alder_GBP=[alder(i,u) for i,u in ((21,False),(6,False),(21,True),(31,True))])
if __name__=='__main__':
    Path('evidence/desks13.json').write_text(json.dumps(run(),default=str,indent=2)+'\n')
