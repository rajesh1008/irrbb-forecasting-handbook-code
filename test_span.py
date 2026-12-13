import unittest,itertools
import span as s
import audit_axes as a
class Span(unittest.TestCase):
    def setUp(self):
        self.k,self.d=s.path()
        self.x=s.extract(self.k,self.d,'2026-11-30',12)
        self.y=s.extract(self.k,self.d,'2026-12-31',12)
    def test_totals(self):
        for v,amount in [(self.x,3030000),(self.y,2970000)]:
            self.assertEqual(sum(r[1] for r in v['rows']),amount)
            self.assertEqual(sum(r[2] for r in v['rows']),amount+600000)
        t=s.join(self.k,self.d,self.x,self.y)
        self.assertEqual((t['repeated'],t['base'],t['shock'],t['delta']),(11,3270000,3920000,650000))
        self.assertEqual(s.join(self.k,self.d,self.y,self.x),t)
        z=s.extract(self.k,self.d,'2026-11-30',1)
        self.assertEqual(s.join(self.k,self.d,z,self.y)['delta'],650000)
    def test_every_split(self):
        for n in range(1,13):
            left=s.extract(self.k,self.d,'2026-11-30',n)
            right=s.extract(self.k,self.d,['2026-12-31','2027-01-31','2027-02-28','2027-03-31','2027-04-30','2027-05-31','2027-06-30','2027-07-31','2027-08-31','2027-09-30','2027-10-31','2027-11-30'][n-1],13-n)
            q=s.join(self.k,self.d,left,right)
            self.assertEqual((q['repeated'],q['delta']),(0,650000))
    def test_mixed(self):
        for k in self.k:
            with self.assertRaises(ValueError):s.join(self.k,self.d,self.x,dict(self.y,key=dict(self.k,**{k:'wrong'})))
    def test_forged(self):
        self.y['rows'][0][1]+=1
        self.y['rows'][0][2]+=1
        with self.assertRaises(ValueError):s.join(self.k,self.d,self.x,self.y)
    def test_gap(self):
        with self.assertRaises(ValueError):s.join(self.k,self.d,s.extract(self.k,self.d,'2026-11-30',1),s.extract(self.k,self.d,'2027-01-31',11))
    def test_vintage(self):
        for t,gbp in [('2026-06-30T18:00Z',3030000),('2026-07-02T08:59:59Z',3030000),('2026-07-02T09:00Z',2910000)]:
            for rows in itertools.permutations(s.records()):
                q=s.recover(rows,'2026-06-30',t)
                self.assertEqual((q['base'],q['shock']),(gbp,gbp+600000))
    def test_ambiguous(self):
        rows=s.records()
        for t in ('2026-06-30T17:59Z','2026-06-30T18:00'):
            with self.assertRaises(ValueError):s.recover(rows,'2026-06-30',t)
        with self.assertRaises(ValueError):s.recover(rows+[dict(rows[1],id='J-alt')],'2026-06-30','2026-06-30T18:00Z')
class Axes(unittest.TestCase):
    def test_levels(self):
        self.assertFalse(a.audit(a.load()))
        self.assertEqual(a.paper((a.DATES[1],12,'down')),(4080000,3360000,-720000))
    def test_hidden(self):
        clean=a.load();bad=a.transpose(clean)
        self.assertEqual(sorted(map(a.values,clean)),sorted(map(a.values,bad)))
        self.assertEqual(len(a.audit(bad)),4)
        self.assertEqual(sum(all(a.values(r)==a.paper(a.coord(r)) for r in batch) for batch in itertools.combinations(bad,2)),6)
    def test_rebuild(self):
        rows=a.load()
        self.assertEqual(a.restore(rows[::-1]),rows)
        with self.assertRaises(ValueError):a.restore(a.transpose(rows))
    def test_negative(self):
        q=a.load()
        for r in [dict(q[0],delta_gbp=0),dict(q[0],model_id='M1'),dict(q[0],risk_horizon=6.0),q[1]]:
            with self.assertRaises(ValueError):a.audit([r]+q[1:])
        with self.assertRaises(ValueError):a.audit(q[:-1])

import growth
class Growth(unittest.TestCase):
    def test_vs_cube(self):
        p=growth.inputs()['group']
        r=growth.evaluate(p,p['offers']['mix'])
        self.assertEqual((r['base'],r['down'],-r['loss']),a.paper((a.DATES[1],12,'down')))
        self.assertFalse(r['passes'])
    def test_quotes(self):
        p=growth.inputs()['group']
        for bp in range(200,251):
            r=growth.evaluate(p,[20000000,bp,100])
            self.assertEqual((r['down'],r['loss'],r['passes']),(3360000+(220-bp)*2000,600000,bp<=225))
        with self.assertRaises(ValueError):growth.evaluate(p,[20000001,225,100])
    def test_branch(self):
        p=growth.inputs()['branch']
        out=[growth.evaluate(p,v) for v in p['offers'].values()]
        self.assertEqual([(r['base'],r['down'],r['passes']) for r in out],[(384000,321000,False),(360000,315000,False)])
    def test_january(self):
        from fractions import Fraction as F
        cost=F(400000,12)
        self.assertEqual((F(1000000,12)-cost,-cost),(50000,F(-100000,3)))
    def test_supplier(self):
        p=growth.inputs()['group']
        q=growth.evaluate(p,[20000000,225,90])
        self.assertEqual((q['loss'],q['down'],q['passes']),(620000,3330000,False))
        p=growth.inputs()['branch']
        self.assertEqual([growth.evaluate(p,[6000000,b,60])['floor_margin'] for b in (212,211)],[-200,400])
    def test_retest(self):
        from fractions import Fraction as F
        for principal,h,base,down in [(100,3,850,700),(100,9,2550,2100),(150,3,1275,1050),(150,9,3825,3150)]:
            self.assertEqual(F((principal*50-principal*8//10*20)*h,12),base)
            self.assertEqual(F((principal*40-principal*8//10*15)*h,12),down)
