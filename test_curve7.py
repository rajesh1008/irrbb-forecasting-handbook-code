from unittest import TestCase
from curve7 import (strip,holdings,forwards,rebuild,check,dot,loan,hedge,convert,
                   report,interpolate,F,D,Q,M)

class CurveTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.grid=report()
        cls.ds=strip(Q['base'])

    def test_quarantine(self):
        self.assertEqual([e["reason"] for e in self.grid["exceptions"]],
                         ["residual","repricing failure","missing year","incompatible reference","unknown basis","domain"])
        self.assertEqual(round(self.grid["failed_reprice"][1]*100),9811)

    def test_prices(self):
        self.assertEqual(self.ds,[F(20,21),F(330,371),F(13850,17013)])

    def test_wrong_schedule(self):
        for q,c in [([100,1,100],M),([100]*3,[[105,1,0],*M[1:]]),([1,2],M)]:
            with self.assertRaises(ValueError):strip(q,c)

    def test_backwards_hedge(self):
        h=holdings([0,0,10**6])
        self.assertEqual([dot(h,r) for r in zip(*M)],[0,0,10**6])
        self.assertEqual(-h[0],(strip(Q['short'])[-1]-self.ds[-1])*10**6)

    def test_mirror(self):
        up,down=strip(Q['opposite']),strip(Q['short'])
        self.assertEqual([a+b for a,b in zip(up,down)],[2*x for x in self.ds])

    def test_joint(self):
        self.assertEqual(forwards(strip(Q['joint']))[1][2],F(7,99))

    def test_swapped(self):
        rows=forwards(self.ds)
        rows[1],rows[2]=(*rows[1][:2],rows[2][2]),(*rows[2][:2],rows[1][2])
        self.assertEqual(rebuild(rows)[2],self.ds[2])
        with self.assertRaisesRegex(ValueError,'repricing'):check(rows,Q['base'])

    def test_bad_dates(self):
        r=forwards(self.ds)
        for bad in [r[:-1],r[::-1],[r[0],r[0],r[2]],[(*r[0][:2],-1),*r[1:]]]:
            with self.assertRaises(ValueError):rebuild(bad)

    def test_precision(self):
        self.assertEqual([k for k,e in self.grid['rounding_gbp'].items() if abs(e)<D('.01')],[6])

    def test_role(self):
        with self.assertRaises(ValueError):loan(self.ds,role='policy')
        self.assertEqual(loan(self.ds,635)[:3],[594000,752400,693000])
        self.assertEqual(loan(self.ds,policy=560)[:3],[594000,742500,702900])
        self.assertEqual(loan(self.ds,fixing=590),loan(self.ds,635,560,fixing=590))

    def test_interaction(self):
        a,b,c,d=[self.grid['loan'][k][3] for k in ['original','price','projection','both']]
        self.assertEqual(round(d-b-c+a,2),D('5.34'))
        self.assertEqual(round(d-a,2),D('8891.32'))

    def test_exchange(self):
        self.assertEqual({hedge(x) for x in range(0,1001)}, {742500})
        self.assertEqual(hedge(800,700),519750)

    def test_compounding(self):
        r=D(106)/99
        self.assertLess(abs(convert(r.ln(),1,'continuous')-r),D('1e-25'))
        self.assertNotEqual(convert(D('.06'),D('.5'),'effective'),convert(D('.06'),D('.5'),'simple'))
        with self.assertRaises(ValueError):convert(r,1,'instantaneous')

    def test_offgrid(self):
        for method in ('price','log'):
            for inputs in [(-1,2),(1,0),(3,2)]:
                with self.assertRaises(ValueError):interpolate(D(1),D('.9'),*inputs,method)
            self.assertEqual(interpolate(D(1),D('.81'),1,2,method),interpolate(D(1),D('.81'),2,4,method))
        self.assertEqual(interpolate(D('.81'),D(1),1,2,'price'),D('.905'))
        self.assertEqual(round(interpolate(D('.81'),D(1),1,2,'log'),6),D('.90'))

    def test_cancellation(self):
        m=self.grid['coupons']
        self.assertEqual({round(x['pv'],2) for x in m.values()},{D('628930.82')})
        self.assertEqual(m['broken']['september'],0)
        self.assertEqual(round(m['price']['shortfall'],2),D('3536.59'))
        self.assertEqual(m['log']['shortfall'],0)
        for col in ('partial','margin','capped'):
            self.assertNotEqual(m['price'][col],m['log'][col])

    def test_transfer(self):
        self.assertEqual(self.grid['domestic'][0],1000000)
        self.assertEqual(self.grid['interest_group'],[1082500,1067000,1089000])
        self.assertEqual(self.grid['INR'],[F('100.80'),2100000,2300000])

    def test_changed(self):
        for key,expected in [('V',[980,910,850]),('W',[975,D('937.5'),900])]:
            self.assertEqual([v*1000 for v in strip(Q[key])],expected)
        self.assertEqual([v[-1] for v in self.grid['offers'].values()],['refer','refer','cover'])
