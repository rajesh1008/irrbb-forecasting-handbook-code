import unittest
from scenario10 import *
class Scenario(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.r=run()
    def test_rejections(self):
        self.assertEqual(set(self.r['holds']),{'foreign','wrong_edition','late','overlap','unit'})
        self.assertEqual(self.r['correction'],100)
    def test_boundaries(self):
        rows=read()['catalogue'][::-1]
        for day,id_,size in [('2027-03-31','M100',100),('2027-04-01','M80',80)]:
            self.assertEqual(select(rows,day,'2027-04-01T19:00Z',id_),size)
        with self.assertRaises(ValueError):select(rows,'2027-04-01','2027-03-28T10:59Z','M80')
        self.assertEqual(select(rows,'2027-04-01','2027-03-28T11:00Z','M80'),80)
    def test_missing(self):
        for key in ('L','P'):
            d=read(); del d['index'][key]
            with self.assertRaises(ValueError):quotes(d)
            d=read();d['index'][key][2][0]=3
            with self.assertRaises(ValueError):quotes(d)
    def test_rates(self):
        self.assertEqual(self.r['march']['quarter'],[150000,25000,62500,75000])
        self.assertEqual(self.r['locked_april']['change'],62500)
        self.assertEqual(self.r['locked_july']['quarter'][1],-125000)
        for a,b,v in [(4,0,5500),(0,4,-3000)]:
            self.assertEqual(earn(quotes(read()),[0,0,a,0],[0,0,b,0])['change'],v)
    def test_parallel(self):
        r=self.r
        self.assertEqual([r['uneven'][k] for k in ('base','shocked')],[2017500,2330000])
        self.assertEqual(r['uneven']['shocked']-r['copied']['shocked'],65625)
        self.assertEqual(r['collision']['change'],r['uneven']['change'])
        self.assertNotEqual(r['collision']['quarter'],r['uneven']['quarter'])
    def test_sweep(self):
        for i in range(-150,151):
            for key in ['index','uneven']:
                self.assertEqual(earn(quotes(read(),key),[i]*4,[i]*4)['change'],3125*i)
    def test_shape(self):
        self.assertEqual([self.r[k]['change'] for k in ['twist','reverse','swapped','delay','basis','later']],[-37500,37500,-52500,-12500,-27500,2500])
        self.assertEqual(self.r['twist']['quarter'],[-90000,-5000,12500,45000])
    def test_floor(self):
        self.assertEqual(floor(F(1,2)),[0,30,0,110,100])
        self.assertEqual(floor(F(1,2),minimum=120)[3:],[120,120])
        for shift in range(-200,1,5):
            for i in range(25):
                a,n,f,x,y=floor(F(i,24),shift)
                self.assertTrue(n>=f and x>=y)
                if shift<=-160 or shift>=-40 or i in (0,24):self.assertEqual(n,f)
        self.assertEqual(max((x-y,w) for w in map(lambda i:F(i,120),range(121)) for *_,x,y in [floor(w)]),(20,F(2,3)))
    def test_bridge(self):
        a,b,c=[self.r['illustrations'][k] for k in ['smaller','early','early_small']]
        self.assertEqual([a['change'],b['change'],c['change'],c['base']],[250000,362500,290000,2237500])
        self.assertEqual(c['shocked']-self.r['march']['shocked'],202500)
    def test_transfer(self):
        d=transfers()
        self.assertEqual(sum(d['group']),397500)
        self.assertEqual(d['local_revision']-d['joint_revision'],17000)
        self.assertEqual(d['branch'],[-120000,-150000,0])
    def test_assessor(self):
        for opening,repl,sav,p,q,move,expected in [
            (12,6,10,F(99,100),F(33,34),-100,(235000,220000)),
            (16,8,12,F(98,100),F(196,205),-80,(380000,366000))]:
            fwd=(p/q-1)*20000
            def level(shock):
                return 50*(opening*500+repl*(fwd+50+shock)-sav*(200+max(170,200+F(shock,2))))
            self.assertEqual((level(0),level(move)),expected)
            self.assertEqual(level(move)-level(0),50*(move*repl+30*sav))
