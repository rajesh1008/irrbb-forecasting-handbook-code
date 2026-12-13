"""Movement reconstruction and closed cohort study. All projections synthetic."""
from fractions import Fraction as F
from itertools import product
import desk,week

def repair(wrong,restored):
    receipts=[5,9,8,-24,0]
    correction=F(3,4)
    printed=[5,9+wrong*correction,8,-24-restored*correction,0]
    actual=show=5
    rows=[]
    for fund,x,y in zip([105,105,105,101,101],receipts,printed):
        actual+=x
        show+=y
        rows.append([str(v) for v in (fund-show,show,y-x,show-actual)])
    error=sum(F(r[3]) for r in rows)*1000000
    return dict(wrong=wrong,restored=restored,loans_cash_flowerror_stockerror=rows,
                income_shortfall=[str(error*bp/3600000) for bp in (480,120,100)])

def runoff(q,cost=400):
    if not 0<=q<=1 or type(q) not in (int,F):raise ValueError('loss')
    initial=80_000_000
    deposits=F(initial)
    rows=[]
    for m in range(1,13):
        debt=initial-deposits
        loss=deposits*q
        keep=(initial*500-deposits*200-debt*cost)/120000
        match=deposits*300/120000
        assert keep-match==debt*(500-cost)/120000
        closing=deposits-loss
        assert closing==initial*(1-q)**m and closing+debt+loss==initial
        rows.append([str(x) for x in (deposits,loss,closing,debt,keep,match)])
        deposits=closing
    return rows

def branch(seen,authorised):
    # Synthetic dated mapping is supplied as an owner assertion
    if not authorised:return 'hold'
    if sorted(seen)!=[('industrial','serve','K',9),('market','credit','K',9)]:return 'hold'
    principal=sum(crore*10 for _,purpose,_,crore in seen if purpose=='serve')
    return [200-120,150+principal,30+120-principal,principal*10000*9//12]

def run():
    arms=[repair(a,b) for a,b in product((0,1),repeat=2)]
    tape=week.run()['days']
    assert [[int(row[0]),int(row[1])] for row in arms[0]['loans_cash_flowerror_stockerror']]==[[d['close'][2],d['close'][1]] for d in tape]
    records=[('market','credit','K',9),('industrial','serve','K',9)]
    out=dict(repair=arms,runoff=runoff(F(1,8)),branch=branch(records,True),missing=branch(records,False))
    desk.save('runoff6.json',out)
    return out
if __name__=='__main__':print(run()['branch'])
