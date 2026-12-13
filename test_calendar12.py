import unittest
from fractions import Fraction as F
import calendar12 as c
import transfers12 as u
import exposure13 as h
from datetime import date as dt

class Calendar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d=c.load()
        cls.rows=c.make(cls.d,'original','R1')
        cls.idx=c.check(cls.d,cls.rows,'original','R1')
        cls.m=c.monthly(cls.idx)
        cls.j=dt(2028,1,1);cls.a=dt(2028,4,1)
    def test_dates(self):
        self.assertEqual(len(self.rows),3655)
        self.assertEqual(c.check(self.d,reversed(self.rows),'original','R1'),self.idx)
        t=dt(2028,2,29)
        for bad in ([r for r in self.rows if r[3]!=t],[(a,b,k,d-c.DAY if d==t else d,p,r,g) for a,b,k,d,p,r,g in self.rows]):
            with self.assertRaises(ValueError):c.check(self.d,bad,'original','R1')
    def test_wrong_leg(self):
        for bad in (self.rows[731:],self.rows[:-1]+[(*self.rows[-1][:-1],0)]):
            with self.assertRaises(ValueError):c.check(self.d,bad,'original','R1')
    def test_deferred(self):
        self.assertEqual(self.m[dt(2028,2,1)],[30500,17400,0,11600,8700])
        self.assertEqual(c.total(self.m[dt(2028,2,1)])-30500,-2900)
        r=u.decision()['deferred_GBP']
        self.assertEqual(sum(r['earned']),sum(r['paid']))
        self.assertEqual(round(float(r['capital_increment']),2),64.34)
    def test_products(self):
        self.assertEqual(c.window(self.m,self.j),[228450,219600,27500,177000,109800])
        self.assertEqual(c.window(self.m,self.a),[178070,219000,36500,177100,109500])
        self.assertEqual(c.total(c.direct(self.idx,dt(2028,4,16),dt(2029,4,16))),147570)
    def test_versions(self):
        with self.assertRaisesRegex(ValueError,'late'):c.make(self.d,'original','R2')
        with self.assertRaisesRegex(ValueError,'ticket'):c.make(self.d,'discussion','R1')
        alt=c.make(self.d,'discussion','R2')
        mixed=[r for r in self.rows if r[3]<dt(2028,10,1)]+[r for r in alt if r[3]>=dt(2028,10,1)]
        self.assertEqual(sum(g*c.sign[c.names.index(k)] for _,_,k,t,p,r,g in mixed if t.year==2028),192430)
        with self.assertRaisesRegex(ValueError,'mixed'):c.check(self.d,mixed,'original','R1')
        self.assertEqual(c.make(self.d,'original','R1'),self.rows)
    def test_boundary(self):
        self.assertEqual(c.total(c.direct(self.idx,dt(2028,2,29),dt(2029,3,1)))-c.total(c.direct(self.idx,dt(2028,2,29),dt(2029,2,28))),490)
        with self.assertRaises(ValueError):c.window(self.m,dt(2029,2,1))
        with self.assertRaises(ValueError):c.window(self.m,dt(2028,3,2))
    def test_roll(self):
        m=self.m
        xs=[c.total(c.window(m,t)) for t in list(m)[:13]]
        self.assertEqual((sum(xs),min(xs),xs.index(min(xs))),(2111110,146970,3))
        for i in range(12):
            a=c.add_months(self.j,i)
            self.assertEqual(xs[i+1]-xs[i],c.total(m[c.add_months(a,12)])-c.total(m[a]))
    def test_collision(self):
        for changes,expected in [([(8,1000),(9,-1000)],{9:-1000}),([(0,100),(1,-100),(12,100),(13,-100)],{})]:
            z={k:list(v) for k,v in self.m.items()}
            for i,x in changes:z[c.add_months(self.j,i)][0]+=x
            diff=[c.total(c.window(z,t))-c.total(c.window(self.m,t)) for t in list(z)[:13]]
            self.assertEqual({i:v for i,v in enumerate(diff) if v},expected)
    def test_revision(self):
        fresh=c.monthly(c.check(self.d,c.make(self.d,'refresh','R3'),'refresh','R3'))
        first=dt(2028,2,1)
        new=c.total(c.window(fresh,first))
        self.assertEqual(new,194400)
        self.assertEqual(new-c.total(c.window(self.m,first)),20840)
        self.assertEqual(new-c.total(fresh[dt(2029,1,1)])+26900,206110)
    def test_saver(self):
        a,b,d,e,f=u.decision()['domestic_GBP']
        self.assertEqual((a,b,d,f),(176040,182160,206055,187020))
        self.assertEqual(round(float(e),2),193857.12)
    def test_group(self):
        self.assertEqual(u.decision()['group_GBP'],[23757,813,258,107157])
    def test_branch(self):
        self.assertEqual([z[-1] for z in u.decision()['india_INR'][:4]],[121000,86000,106000,51000])
        self.assertEqual(u.branch(reset=22)[-1],133000)
        for i in range(21,32):
            self.assertEqual(u.branch(i,i)[-1]-u.branch(i)[-1],4000*(i-21))
    def test_pairs(self):
        jan=h.compare(self.d,self.idx,self.j)
        apr=h.compare(self.d,self.idx,self.a)
        self.assertEqual(jan['gross_change'],[46*200+275*100,0,275*100,306*100,0])
        self.assertEqual(apr['gross_change'],[27400,0,36500,9000,0])
        self.assertEqual((jan['changed_net'],apr['changed_net']),(222350,201870))
        self.assertEqual((jan['delta'],apr['delta']),(33600,54900))
    def test_fixing(self):
        a=h.run()
        self.assertEqual(a['carried']['delta'],36500)
        self.assertEqual(a['protected']['delta'],33400)
        self.assertEqual(a['zero']['gross_change'],[0]*5)
    def test_linearity(self):
        for i in range(13):
            a=c.add_months(self.j,i)
            for bp in (-100,0,50,200):
                self.assertEqual(h.compare(self.d,self.idx,a,bp=bp)['delta']*100,bp*h.compare(self.d,self.idx,a)['delta'])
    def test_cedar(self):
        self.assertEqual(u.branch(24,21),[336000,6000,242000,100000])
        self.assertEqual(u.branch(24,23),[336000,2000,230000,108000])
        self.assertEqual(u.branch(24,24)[-1],112000)
        self.assertEqual(u.branch(25,23)[-1],101000)
    def test_base_replay(self):
        altered=c.check(self.d,c.make(self.d,'discussion','R2'),'discussion','R2')
        with self.assertRaisesRegex(ValueError,'base'):h.compare(self.d,altered,self.a)
        with self.assertRaisesRegex(ValueError,'fixing'):h.compare(self.d,self.idx,self.a,protected=[('mortgage','2028-04-01')])
    def test_calendar_identity(self):
        # Exhaustively test the effect of one misplaced amount on the thirteen totals.
        keys=list(self.m)
        for j,t in enumerate(keys):
            z={k:list(v) for k,v in self.m.items()};z[t][0]+=1
            deltas=[c.total(c.window(z,a))-c.total(c.window(self.m,a)) for a in keys[:13]]
            self.assertEqual(deltas,[int(i<=j<i+12) for i in range(13)])
            self.assertEqual(sum(deltas),min(j+1,24-j))
    def test_protected_replay(self):
        fixing=('mortgage','2028-07-01')
        z=h.compare(self.d,self.idx,self.a,protected=iter([fixing]))
        self.assertEqual(z['delta'],33400)
        self.assertEqual(z['protected'],[fixing])
        for items in ([fixing,fixing],[list(fixing)]):
            with self.assertRaisesRegex(ValueError,'fixing'):
                h.compare(self.d,self.idx,self.a,protected=items)
    def test_dates_are_explicit(self):
        for invalid in (False,0,'2028-01-01',self.a+c.DAY):
            with self.assertRaises(ValueError):
                h.compare(self.d,self.idx,self.a,shock_start=invalid)
        start=dt(2028,7,1)
        same=h.compare(self.d,self.idx,start)
        after=h.compare(self.d,self.idx,dt(2028,8,1))
        self.assertEqual((same['gross_change'][0],after['gross_change'][0]),(36500,18100))
