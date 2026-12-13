"""A second implementation in daily gross cash flows, local synthetic data only."""
import json,unittest
from pathlib import Path
from fractions import Fraction as F
import surface17 as s
import corners17

def daily(p,day,b,reset,route,tier):
    results=[]
    for stress in (0,1):
        interest=[]
        value=0
        for year in range(2):
            receipts=expense=0
            for d in range(365*year+1,366+365*year):
                settled=p if d>=day else 0
                balance=3650000-settled
                savings=balance if route=='internal' else 3650000
                proceeds=0 if route=='internal' else settled
                price=200
                if stress and d>=reset:
                    price+=b
                    if tier and savings<2600000:price+=20
                receipts+=balance*(600+stress*100)+proceeds*(300+100*stress*(route=='floating'))
                expense+=savings*price
            received=F(receipts,3650000)
            spent=F(expense,3650000)
            interest.append((received,spent))
            discount=F(((96,92),(95,90))[stress][year],100)
            value+=(received+year*(balance+proceeds))*discount
            value-=(spent+year*savings)*discount
        results.append((interest,value))
    (base,v0),(change,v1)=results
    delta=[[u-v for u,v in zip(x,y)] for x,y in zip(change,base)]
    return dict(asset=delta[0][0],savings=delta[0][1],base1=base[0][0]-base[0][1],
                ire=delta[0][0]-delta[0][1],base2=base[1][0]-base[1][1],
                second=delta[1][0]-delta[1][1],base=v0,changed=v1,evs=v1-v0)

class Field(unittest.TestCase):
    data=json.loads(Path('fixtures/field17.json').read_text())
    def test_grid(self):
        for route in ('internal','fixed','floating'):
            for bonus in ([False,True] if route=='internal' else [False]):
                for r in s.grid(channel=route,tier=bonus):
                    args=r['paid'],186,r['offer'],1,route,bonus
                    self.assertEqual(s.cell(*args),daily(*args))
    def test_boundaries(self):
        for day in (1,185,186,365,366):
            for reset in (1,91,186,246,366):
                for route in ('internal','fixed','floating'):
                    for p in (0,1050000,1050001,3650000):
                        args=p,day,75,reset,route,True
                        self.assertEqual(s.cell(*args),daily(*args))
    def test_opening(self):
        for k in ('internal','fixed','floating'):
            ref=corners17.grid(k)
            self.assertEqual(s.corners(day=1,channel=k),(sum(ref['amounts'],[]),ref['interaction']))
    def test_overlap(self):
        self.assertEqual([s.corners(day=t)[1] for t in (1,365,366)],[7300,20,0])
        self.assertEqual(s.corners(),([27375,9125,21975,7325],3600))
        self.assertEqual(s.corners(reset=91),([29625,15875,24225,14075],3600))
        self.assertEqual(s.corners(reset=246),([33500,27500,27500,23900],2400))
    def test_prices(self):
        self.assertEqual(s.corners(metric='evs'),([46263.75,12501.25,32734.75,8962.25],9990))
        self.assertEqual(s.corners(366,metric='evs')[1],6570)
        for k,a,v in [('fixed',1925,-6386.75),('floating',9125,13593.25)]:
            r=s.cell(1460000,186,75,1,k)
            self.assertEqual((r['ire'],r['evs']),(a,v))
        self.assertEqual([s.cell(1460000,t,75,1,'fixed')['ire'] for t in (137,138)],[-35,5])
    def test_step(self):
        def x(p,t=True):return s.cell(p,186,50,tier=t)['ire']
        self.assertEqual(x(1050000),x(1050000,False))
        self.assertEqual(x(1050001,False)-x(1050001),F(2599999*20*180,3650000))
        self.assertEqual(x(912500),16000)
        self.assertEqual((x(730000)+x(1095000))/2,14740)
        self.assertEqual([s.cell(1460000,186,b,tier=b<50)['ire'] for b in (49,50)],[12783,14650])
    def test_joint(self):
        for n,x,y in [(0,15550,22618),(1,16450,25115.5),(2,17350,27613)]:
            a=s.weights(F(n,4))
            self.assertEqual(sum(a['weights']),1)
            self.assertEqual((a['ire'],a['evs']),(x,y))
        for q in (-1,F(5,8),.25):self.assertRaises(ValueError,s.weights,q)
    def test_currency(self):
        rows=self.data['portfolios']
        d=s.eligibility(rows)
        self.assertEqual([(r['average'],r['within']) for r in d.values()],[(F(46,10),True),(F(55,10),False)])
        fx=F(5,4)
        pooled=F(d['EUR']['numerator']+fx*d['GBP']['numerator'],d['EUR']['amount']+fx*d['GBP']['amount'])
        self.assertEqual(pooled,F(49,10))
        self.assertFalse(all(r['within'] for r in d.values()))
        for bad in (rows+rows,rows[:2],rows+[('USD','other',1,1)]):self.assertRaises(ValueError,s.eligibility,bad)
    def test_cost(self):
        a,b=self.data['schedules'].values()
        for prices,expected in [(self.data['pence'],[317000,314000]),(dict(self.data['pence'],**{'6':79}),[314000,314000])]:
            for row,target in zip((a,b),expected):
                self.assertEqual(s.payment_cost(row,prices),dict(years=5,cost=target))
        self.assertEqual(395000*F(4,5),316000)
    def test_branch(self):
        for route,base,lo,hi in [('none',1320000,72000,0),('loan',1170000,60000,-3000),('locked',1248000,78000,15000),('open',1248000,60000,-3000)]:
            for b,x in ((20,lo),(50,hi)):
                self.assertEqual(s.branch(route,b),dict(base=base,changed=base+x,gain=x))
        self.assertEqual([s.branch(k,50,17)['gain'] for k in ('loan','locked')],[-2800,14000])
    def test_limit(self):
        for route,n in [('internal',48),('fixed',35),('floating',58)]:
            self.assertEqual(s.allowed(route),list(range(n+1)))
        self.assertNotIn(49,s.allowed('internal',conditional=True))
    def test_integrity(self):
        rows=[dict(kind=k,**r) for k in ('internal','fixed','floating','tier') for r in s.grid(channel='internal' if k=='tier' else k,tier=k=='tier')]
        self.assertEqual(s.validate(rows[::-1]),100)
        for bad in (rows[:-1],rows+[rows[0]],[dict(rows[0],ire=rows[1]['ire'])]+rows[1:]):
            self.assertRaises(ValueError,s.validate,bad)
    def test_domain(self):
        for args in [(-1,1,25),(3650001,1,25),(1,0,25),(1,367,25),(1,1,101),(1,1,25,0),(1,1,25,1,'other'),(1,True,25)]:
            self.assertRaises(ValueError,s.cell,*args)
    def test_practice(self):
        for (d,r),annual,value,ai,vi in zip(self.data['assessments'],
                [[30375,18125,25425,16475],[30375,18125,27675,17225],[34875,31625,28925,26975]],
                [[49113.75,21051.25,35988.25,17630.75],[49113.75,21051.25,38005.75,18223.25],[53388.75,33876.25,39313.25,27605.75]],
                [3300,1800,1300],[9705,8280,7805]):
            self.assertEqual(s.corners(d,r),(annual,ai))
            self.assertEqual(s.corners(d,r,metric='evs'),(value,vi))
            for j,(p,b) in enumerate([(0,25),(0,75),(1460000,25),(1460000,75)]):
                truth=daily(p,d,b,r,'internal',False)
                self.assertEqual((annual[j],value[j]),(truth['ire'],truth['evs']))
