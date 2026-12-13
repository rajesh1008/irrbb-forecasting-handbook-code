"""Decision calculations use exact pounds, euros or rupees as labelled."""
from fractions import Fraction as F
from pathlib import Path
import json

def saver(loss=1095000,idle=0,months=(275,31)):
    if not 0<=idle<=min(loss,3650000) or not loss<=7300000:raise ValueError('amount')
    change=sum(F(n*((s-100)*idle-200*(loss-idle)),3650000) for n,s in zip(months,(230,200),strict=True))
    return 194400+change

def euro(monthly=(85,86,90),days=(31,29,31)):
    return sum(F(d*r*300,100) for r,d in zip(monthly,days,strict=True))

def branch(release=21,draw=21,reset=11):
    if not (1<=draw<=release<=31 and 1<=reset<=31):raise ValueError('dates')
    loan=cash=expense=0
    for d in range(1,32):
        lent=1+(d>=release);debt=1+(d>=draw)
        loan+=lent*(8000 if d<16 else 9000)
        expense+=debt*(5000 if d<reset else 6000)
        cash+=2000*(debt-lent)
    return [loan,cash,expense,loan+cash-expense]

def decision():
    return dict(deferred_GBP=dict(earned=[30500,34100],paid=[0,64600],capital_increment=F(30500*55*14,365000),
        waived=30500-5*1100,partial_due=30500-20000),
        domestic_GBP=[saver(),saver(730000),saver(idle=1095000),saver(idle=650000),saver(months=(92,31))],
        group_GBP=[euro(),euro((90,90,90))-euro(),euro()-euro(days=(31,28,31)),euro()+83400],
        india_INR=[branch(),branch(26),branch(26,26),branch(31),branch(24,21),branch(24,23)])
if __name__=='__main__':
    Path('evidence/transfers12.json').write_text(json.dumps(decision(),indent=2,default=str)+'\n')
    print(decision())
