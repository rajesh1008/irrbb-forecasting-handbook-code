import unittest
from copy import deepcopy
from pipeline11 import *

class OfferTest(unittest.TestCase):
    def setUp(self):
        self.d=load();self.r=forecast(self.d);self.p=self.r['plans']
    def test_register(self):
        self.assertEqual(self.r['opening'],[2,6,10])
        self.assertEqual(self.r['late'][0][0],'D')
        self.assertEqual(register(self.d['register'][::-1],'2027-03-31T18:07Z')[0][-1],F('9.8'))
        self.d['register'].append(self.d['register'][2])
        with self.assertRaises(ValueError):forecast(self.d)
    def test_bad_training(self):
        for i,x in [(0,'2027-04-30'),(2,None),(4,11),(6,6)]:
            h=deepcopy(self.d['history']);h[2][i]=x
            with self.assertRaises(ValueError):rates(h,'amount',self.d['cut'])
    def test_incomplete(self):
        a,b=self.d['young']
        self.assertTrue(a[0]<=self.d['cut']<b[0])
        self.assertIsNone(b[2])
        self.assertEqual((70+a[2],70+a[2]+a[1]-a[2]-a[3]),(100,150))
    def test_forward(self):
        a=self.p['central']
        self.assertEqual((a['pay'],a['lost'],a['remaining']),([7,7,7],9,8))
        self.assertEqual([x['loan'] for x in a['book']['rows']],[101,97,101])
        self.assertEqual(self.p['neither']['pay'],[7,4,1])
    def test_grid(self):
        c=rates(self.d['history'],'amount',self.d['cut'])
        for a in range(31):
            for b in range(31):
                x=roll([2,6,10],[a,b],c)
                self.assertEqual(x['pay'],[7,4+F(3*a,10),1+F(3*(a+b),10)])
                self.assertEqual(x['remaining'],F(a+3*b,5))
                for j,n in enumerate([2,6,10,a,b]):
                    t=[r for r in x['ledger'] if r[0]==j]
                    self.assertEqual(sum(r[4]+r[5] for r in t)+t[-1][-1],n)
    def test_application(self):
        s=self.p['sales']
        self.assertEqual((s['pay'],s['remaining']),([7,F('6.88'),7],F('8.16')))
        self.assertEqual(s['pay'][2]-self.p['documents']['pay'][2],F('.72'))
        self.d['applications']['overlap']=0
        with self.assertRaises(ValueError):forecast(self.d)
    def test_dependence(self):
        for keys,mean in [(('busy','quiet'),3),(('early','late'),F('1.5')),(('both','neither'),F('4.5'))]:
            rows=[self.p[k]['book']['rows'][-1] for k in keys]
            self.assertEqual(sum(r['loan'] for r in rows),202)
            self.assertEqual(sum(r['short'] for r in rows),mean*2)
    def test_queue(self):
        q=self.r['queue']
        self.assertEqual([r['queue'] for r in q],[0,2,6])
        self.assertEqual(q[-1]['old_paid'],2)
        self.assertEqual(queue([7,10,10],withdraw=[0,0,1])[-1]['queue'],5)
        with self.assertRaises(ValueError):queue([7,10,10],promises=[0,10,0])
        with self.assertRaises(ValueError):queue([7,10,10],ceilings=[90,98,101])
    def test_trial(self):
        copy=deepcopy(self.r)
        s=evaluate(self.r,[100,99,100],[7,6,4])
        self.assertEqual(s['trial'],dict(amount=2,pool=F(4594,729),count=7))
        self.assertEqual(s['march']['count']['weighted'],F('6.2'))
        self.assertEqual(s['march']['pool']['error'],F(2468,729))
        self.assertNotEqual(evaluate(self.r,[0]*3,[0]*3),s)
        self.assertEqual(copy,self.r)
    def test_group(self):
        g=group()
        self.assertEqual(g['total'],F('158.6'))
        self.assertEqual(g['local']+g['fx'],g['total']-151)
        self.assertEqual(g['assets'],g['claims'])
        self.assertEqual(group(2)['local_gap'],2)
    def test_partial(self):
        self.assertEqual(staged(300,[60,140],[0,100]),[(60,240),(200,0)])
        with self.assertRaises(ValueError):staged(300,[120,100,110],[0]*3)
    def test_india(self):
        for k,n in [('branch',30),('delay',0),('letter',140),('retention',0)]:
            self.assertEqual(max(r['short'] for r in self.r['transfers'][k]['rows']),n)
    def test_stone(self):
        for pay,short,loan,cash in [([120,100,80],50,1060,70),([120,70,110],20,1060,70),([120,50,130],0,1060,70),([120,50,90],0,1020,80),([120,50,85],0,1015,85)]:
            r=india(pay,[80,40,120])['rows']
            self.assertEqual((r[1]['short'],r[2]['loan'],r[2]['cash']),(short,loan,cash))
