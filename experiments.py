"""Controlled counterexamples. All monetary outputs in millions unless specified."""
import random
from decimal import Decimal as D
from fractions import Fraction as F
from statistics import mean
from desk import save, seed
def quarters(volumes,deposit_shift=0,replacement_bp=500):
    if len(volumes)!=4 or any(x<0 or x>100 for x in volumes) or not 0<=deposit_shift<=80: raise ValueError("invalid schedule")
    totals=[]
    for shock in (0,100):
        total=D(0)
        for i,x in enumerate(volumes):
            migrated=deposit_shift if i else 0
            # Migrated deposits cost 3% base and reprice fully. Idle cash earns zero.
            income=x*((500 if i==0 else replacement_bp)+shock)
            cost=(80-migrated)*(200+shock//2)+migrated*(300+shock)
            total+=D(income-cost)/40000
        totals.append(total)
    return tuple(totals+[totals[1]-totals[0]])
def experiment():
    db=seed()
    cells=[list(x) for x in db.execute("SELECT projection_date,risk_horizon,scenario_id,delta_gbp FROM result WHERE cube_id='C2' ORDER BY 1,2,3")]
    wrong=[[['2026-12-31','2027-03-31'][[6,12].index(h)],[6,12][['2026-12-31','2027-03-31'].index(d)],s,v] for d,h,s,v in cells]
    save("axes.json",dict(columns=['close','months','scenario','GBP'],correct=cells,transposed=sorted(wrong)))
    variants={'runoff':([100,0,0,0],0,500),'maintain':([100]*4,0,500),'reprice_margin':([100]*4,0,450),'migration':([100]*4,20,500),'partial':([100,60,60,60],0,500),'partial_migration':([100,60,60,60],20,500),'second':([100,100,0,0],0,500)}
    save("policies.json",{k:[str(x) for x in quarters(*args)] for k,args in variants.items()})
    # Twenty monthly origins. Label at i+2. Training may use j if j+2 <= i.
    # Predict y via a constant or a curve signal plus the historical mean residual.
    y=[40,44,47,45,41,38,35,38,40,44,46,50,49,43,38,36,33,36,38,42]
    raw=[x+(11 if i%2 else -11) for i,x in enumerate(y)]
    final=[x+(1 if i%2 else -1) for i,x in enumerate(y)]
    tests=sorted(random.Random(41).sample(range(6,len(y)),8))
    results=[]
    for i in tests:
        for fold,train in [('random',[j for j in range(len(y)) if j not in tests]),('rolling',list(range(i-1)))]:
            for vintage,z in [('first',raw),('revised',final)]:
                ref=mean(y[j] for j in train)
                candidate=z[i]+mean(y[j]-z[j] for j in train)
                results.append(dict(origin=i,fold=fold,vintage=vintage,train=train,unavailable_labels=[j for j in train if j+2>i],signal_known=i+(2 if vintage=='revised' else 0),actual=y[i],mean_model=ref,curve_model=candidate,persistence=y[i-2]))
    scores={}
    for fold in ['random','rolling']:
        for vintage in ['first','revised']:
            scores[fold+'_'+vintage]={k:round(mean(abs(r[k]-r['actual']) for r in results if r['fold']==fold and r['vintage']==vintage),4) for k in ('mean_model','curve_model','persistence')}
    save("folds.json",dict(y=y,first=raw,revised=final,tests=tests,loss='mean absolute error in bp',scores=scores,rows=results))
    # Eight calm cases, two turning cases. Loss in bp. Illustrative gate <= 5 bp per turn.
    errors={'A':[1]*8+[9,9],'B':[3]*8+[4,4]}
    save('turn.json',{k:dict(errors=v,mae=mean(v),turn_mae=mean(v[-2:]),gate=max(v[-2:])<=5) for k,v in errors.items()})
if __name__=='__main__': experiment()
