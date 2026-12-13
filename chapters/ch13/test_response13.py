import unittest,json
from fractions import Fraction as F
from copy import deepcopy
import response13 as r
import desks13 as desk
from handover14 import value

class Response(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.g=json.loads(r.canon(r.grid()))
    def test_four_corners(self):
        a=r.cell();b=r.cell(bp=0,quote=350)
        self.assertEqual((a['base_net'],a['changed_net'],a['level'],b['level']),(146970,201870,184390,138610))
        self.assertEqual(a['increment']-b['increment'],-60*182+20*90)
        self.assertEqual(r.cell(bp=0,quote=360)['level'],138610-728)
    def test_policy(self):
        for i in range(21):
            self.assertEqual(r.cell(n=i)['combined'],54900-4370*i)
            self.assertEqual(r.cell(n=i,liquid=min(i,2))['combined'],54900+1090*min(i,2)-4370*max(i-2,0))
        self.assertEqual(r.cell(n=13,liquid=2)['combined']-20*182,5370)
    def test_return(self):
        self.assertEqual(r.cell(back=r.D('2029-01-01'))['increment'],-9200)
        self.assertEqual(r.cell(leave=r.D('2029-04-01'))['increment'],0)
        self.assertEqual(r.cell(leave=r.D('2029-03-31'),back=r.D('2029-05-01'))['increment'],-92)
        self.assertEqual(r.cell(n=0)['level'],201870)
    def test_refuse(self):
        for kw in [dict(n=-1),dict(n=True),dict(n=21),dict(liquid=5),dict(a=r.starts[0],leave=r.starts[0],liquid=1),dict(a=r.D('2029-02-01')),dict(back=r.apr),dict(leave=r.starts[2]),dict(quote=501)]:
            with self.assertRaises(ValueError):r.cell(**kw)
    def test_march(self):
        z=r.cell(r.starts[2],protected=[('savings','2028-03-01')])
        self.assertEqual((z['delta'],z['increment'],z['combined']),(51800,-17628,34172))
        self.assertEqual(z['combined']-r.cell(r.starts[2])['combined'],184*100+122*80)
    def test_july_closed(self):
        self.assertEqual(r.cell(protected=[('mortgage','2028-07-01')])['combined'],15920)
    def test_daily_oracle(self):
        # Separate piecewise GBP/day differences from the printed schedule.
        for j,z in enumerate(self.g[2::3]):
            a=r.starts[j];end=r.c.add_months(a,12)
            def days(t):return max(0,(end-max(a,r.D(t))).days)
            mortgage=(2*(r.apr-r.D('2028-02-15')).days+days('2028-04-01') if j<=1 else days('2028-07-01') if j<=6 else days('2029-02-01'))
            sav=days('2028-03-01') if j<=2 else days('2029-01-01')
            self.assertEqual(z['delta'],100*(mortgage+days('2028-04-01')-sav))
            t=r.c.add_months(a,6);early=max(0,(r.starts[12]-t).days)
            self.assertEqual(z['increment'],-early*(80 if j<=2 else 100)-92*((end-t).days-early))
    def test_symmetry(self):
        for i in range(0,39,3):
            x,y,z=self.g[i:i+3]
            self.assertEqual((x['delta']+z['delta'],y['combined'],x['increment']),(0,0,0))
    def test_delivery(self):
        self.assertEqual(r.accept(self.g[::-1]),39)
        for bad in [self.g[:-1],self.g+[self.g[0]],self.g[:10]+[self.g[13]]+self.g[11:]]:
            with self.assertRaises(ValueError):r.accept(bad)
    def test_swapped(self):
        for i,j,fields in [(11,14,['increment','combined']),(20,23,['leave']),(11,14,['issue'])]:
            z=deepcopy(self.g)
            for f in fields:z[i][f],z[j][f]=z[j][f],z[i][f]
            if 'issue' in fields:z[i]['issue']='R2'
            if 'combined' in fields:
                for a in (i,j):z[a]['level']=z[a]['base_net']+z[a]['combined']
                self.assertEqual(z[i]['level']+z[j]['level'],370320)
            with self.assertRaises(ValueError):r.accept(z)
    def test_orchard(self):
        self.assertEqual([p[2] for p in desk.run()['orchard_GBP']],[7600,7520,7920,6720])
        self.assertEqual(desk.orchard(31,16)[:2],(8680,8720))
    def test_group(self):
        self.assertEqual([p[2] for p in desk.run()['group_GBP']],[-990,-225,600,F(-1215,2),1152])
    def test_branch(self):
        self.assertEqual([p[-1] for p in desk.run()['branch_INR']],[-24000,0,4000])
        self.assertEqual(desk.run()['october_INR'],[167400,130200])
    def test_alder(self):
        self.assertEqual([(z[3],z[4]) for z in desk.run()['alder_GBP']],[(8700,True),(10200,False),(9250,False),(8250,True)])
    def test_valuation(self):
        v=value()
        self.assertEqual(v['base'],[99375,95625,3750])
        self.assertEqual(v['delta'],[-3975,-3825,-150])
        self.assertEqual(v['rate_move_bp'],F(4000,9))
        self.assertEqual(value(first=1)['delta'],[0]*3)
        self.assertEqual(value(first=F(9,10))['base'][2],4000)
        with self.assertRaises(ValueError):value(first=0)
