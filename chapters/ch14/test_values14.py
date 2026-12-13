import unittest,json
from fractions import Fraction as F
from copy import deepcopy
import values14 as v
import cases14 as c
import edges15 as e

class Valuation(unittest.TestCase):
    def setUp(self):self.d=v.load()
    def test_immediate(self):
        self.assertEqual(v.edge('before','locked')['base']['net'],-2625)
        for p in ['before','after']:
            self.assertEqual(v.edge(p)['delta'],-3975)
            self.assertEqual(v.edge(p)['base']['net'],99375)
            self.assertEqual(v.edge(p,'new')['changed']['net'],-6600)
    def test_locked(self):
        z=v.edge('after','locked')
        self.assertEqual((z['changed']['new'],z['changed']['net'],z['delta']),(97920,-2520,105))
        self.assertEqual(z['delta']-v.edge('after','new')['delta'],4080)
    def test_bad_cut(self):
        for p in ('',None,'partial','date'):
            with self.assertRaises(ValueError):v.edge(p)
            with self.assertRaises(ValueError):v.price(self.d,'extended',1,'lower_price',p)
    def test_oracle(self):
        # Independently transcribed net cheques. Convert once at the end.
        p=[100,96,90,84,78]
        for t,net in [('standard',[0,2000,2000,2000,0]),('extended',[0,2000,2000,-98000,106000])]:
            for i in range(5):
                origin=sum(p[j]*net[j] for j in range(i+1,5))
                weighted=sum((j-i)*net[j] for j in range(i+1,5))
                for sc,direction in [('lower_price',-1),('unchanged',0),('higher_price',1)]:
                    z=v.price(self.d,t,i,sc,'after')
                    self.assertEqual(z['base'],F(origin,p[i]))
                    self.assertEqual(z['delta'],F(weighted*direction,100))
                    self.assertEqual(z['changed'],z['base']+z['delta'])
    def test_roll(self):
        for t,net in [('standard',[2000,2000,2000,0]),('extended',[2000,2000,-98000,106000])]:
            p=self.d['prices_pence']
            for i,q in enumerate(net):
                a,b=[v.price(self.d,t,j,'unchanged','after')['base'] for j in (i,i+1)]
                self.assertEqual(a,(b+q)*F(p[i+1],p[i]))
    def test_gross(self):
        z=v.price(self.d,'extended',1,'lower_price','after')
        self.assertEqual(z['gross'],dict(loan=[97000,93640],funding=[94750,92630]))
        self.assertEqual(len(z['legs']),5)
        self.assertEqual(v.price(self.d,'standard',3,'unchanged','after')['legs'],[])
    def test_ambiguous_delivery(self):
        rows=v.grid();self.assertEqual(len(rows),30)
        v.check(json.loads(v.canonical(rows[::-1])))
        for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[rows[1]]):
            with self.assertRaises(ValueError):v.check(bad)
        z=v.price(self.d,'extended',2,'lower_price','before')
        self.assertEqual([z['base'],z['changed'],z['delta']],[2400,1260,-1140])
        i=rows.index(v.price(self.d,'extended',2,'lower_price','after'))
        rows[i]=z
        with self.assertRaises(ValueError):v.check(rows)
        z['phase']='after'
        with self.assertRaises(ValueError):v.check(rows)
    def test_prices(self):
        for k in [0,-1,True,0.96]:
            d=deepcopy(self.d);d['prices_pence'][1]=k
            with self.assertRaises(ValueError):v.price(d,'extended',1,'lower_price','after')
    def test_extension(self):
        for i,a,b in [(0,-1320,-1240),(1,-1375,-1180)]:
            x,y=[v.price(self.d,t,i,'lower_price','after') for t in ('standard','extended')]
            self.assertEqual(y['base']-x['base'],a)
            self.assertEqual(y['delta']-x['delta'],b)
    def test_rate(self):
        out=c.run()['annual_GBP']
        self.assertEqual([round(out[k]['delta']*100) for k in (200,400,600,800)],[437199,132422,-120497,-329376])
        self.assertTrue(out[600]['linear'] < -1230 < out[600]['delta'])
        self.assertGreater(c.pv(1,1,-10),1)
        with self.assertRaises(ValueError):c.pv(1,1,-10000)
    def test_retail(self):
        z=c.run()['mortgage_GBP']
        self.assertEqual(z[0],[4700,3920,5480]);self.assertEqual(z[60000],[6260,4190,8330])
        self.assertEqual(z[30000][1]-4700,-645)
        with self.assertRaises(ValueError):c.retail(160001,95,88)
    def test_group(self):
        a,b,g=c.run()['group_GBP']
        self.assertEqual([x[2] for x in a],[20370,13385])
        self.assertEqual([x[2]-x[3] for x in b],[850,1700])
        self.assertEqual(g[1][2],18090)
        self.assertTrue(all(x[2]==x[3] for x in a+g))
    def test_rupee(self):
        r=c.run()['office_INR']
        self.assertEqual([round(-v['delta']) for v in r],[1777526,3476335,6652519,1753827,5168084])
        self.assertEqual([z['refer'] for z in r],[False,True,True,False,True])
        self.assertTrue(all(z['ratio'] is None for z in r))
        self.assertEqual(r[1]['delta']-r[4]['delta'],F(2662000)*F(100,112)**4)
    def test_willow(self):
        self.assertEqual(c.willow(),[[15000,13200,-1800],[11400,6600,-4800]])
        self.assertEqual(c.willow(True),[[6000,2400,-3600],[2400,-4200,-6600]])
        self.assertEqual(c.willow(far=4)[1][2],-3480)
    def test_edges(self):
        self.assertEqual([e.describe(i)['weighted_loss'] for i in (10,30,50,70,90)],[178,414,650,886,1122])
        z=e.describe(50)
        self.assertEqual([z['whole_contract_breach'],z['proportional_breach'],z['extra_coupon_loss']],[F(1,2),0,1300])
        with self.assertRaises(ValueError):e.describe(101)
