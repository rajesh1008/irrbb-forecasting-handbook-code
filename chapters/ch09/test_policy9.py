from unittest import TestCase
from fractions import Fraction as F
from policy9 import run,close,transfers,pair,select,cube,P,KEY,cfg
from experiments import quarters

class TestPolicy(TestCase):
    @classmethod
    def setUpClass(cls):cls.r=run()
    def test_original(self):
        for k,v,rate in [('F',[100]*4,500),('P',[100,60,60,60],450),('R',[100,0,0,0],500)]:
            self.assertEqual(self.r['grid'][k],[int(x*10**6) for x in quarters(v,0,rate)])
        self.assertEqual([v for a,v in self.r['oracle_checks']],[-150000,600000,100000,300000])
    def test_boundary(self):
        for amount in (19,20,21):
            self.assertEqual(pair([1,[0,amount,0,0],[0]*4,0])[2],(amount-20)*7500)
    def test_fixed(self):
        x,y=self.r['pv'][0]
        self.assertEqual(round(y-x,2),F('682878.18'))
        self.assertLess(self.r['pv'][1][1]-self.r['pv'][1][0],1000)
    def test_repair(self):
        self.assertEqual(self.r['misread'][0],2137500)
        self.assertEqual(self.r['repair'],[0,20,30,40])
        self.assertEqual(transfers(cfg['transfers'][::-1],'flow','ABC'),P['D'][2])
        with self.assertRaises(ValueError):transfers(cfg['transfers'][:-1],'flow','ABC')
    def test_dependency(self):
        self.assertEqual([a-b-c+d for (a,b),(c,d) in self.r['cross']],[0,25000])
    def test_bridge(self):
        self.assertEqual(self.r['quarter_bridge'],[[450000,50000],[225000,75000],[112500,100000]])
        self.assertEqual(self.r['grid']['D'],[2012500,2325000,312500])
        self.assertEqual(self.r['stagger'][1]-self.r['stagger'][0],-25000)
    def test_prices(self):
        def net(p,rate):
            a=cfg['rates']['base'].copy();a[4]=rate
            return sum(v['net'] for v in close(P[p],a))
        self.assertEqual(net('D',450)-net('S',450),-225000)
        self.assertEqual(net('D',200),2362500)
        self.assertEqual(net('G',200)-net('D',200),206250)
    def test_market(self):
        for k,loss in [('S',75000),('D',57500)]:
            b,h,x=pair(P[k]);self.assertEqual(pair(P[k][:3]+[-10]),[b-loss,h-loss,x])
    def test_capacity(self):
        self.assertEqual(self.r['growth'],[[2362500,2737500,375000],[2368750,2737500,368750]])
        with self.assertRaisesRegex(ValueError,'Q4'):pair(P['G'],limit=15)
    def test_cube(self):
        self.assertEqual(self.r['lost_policy'][1],450000)
        self.assertEqual(self.r['good']['R'],-150000)
        self.assertEqual(len(self.r['holds']),7)
        db=cube()
        with self.assertRaises(ValueError):select(db,['S'],KEY[:-1]+('old',))
        db.execute("INSERT INTO cube SELECT * FROM cube WHERE policy='D'")
        with self.assertRaises(ValueError):select(db,['D'])
        db.execute("DELETE FROM cube WHERE policy='S' AND state='base'")
        with self.assertRaises(ValueError):select(db,['S'])
        db.close()
    def test_input(self):
        for a in [[1,[0]*3,[0]*4,0],[0,[0]*4,[0]*4,0],[1,[0,0.5,0,0],[0]*4,0]]:
            with self.assertRaises(ValueError):pair(a)
    def test_transfers(self):
        self.assertEqual(self.r['transfers'],dict(domestic=[1450000,250000],group=[397500,652500],branch=[-120000,1520000]))
    def test_packets(self):
        self.assertEqual(self.r['grid']['Z'],[2240000,2590000,350000])
        self.assertEqual(self.r['grid']['ZA'],[2650000,3075000,425000])
        self.assertEqual(self.r['cases'],29403)
