from unittest import TestCase
from fractions import Fraction as Q
from itertools import permutations
import birch as b,week as w

class Birch(TestCase):
    def test_rule(self):
        self.assertEqual(b.apply(27,3,Q(1,4),'remaining'),(18,6))
        self.assertEqual(b.apply(27,3,Q(1,4),'opening')[0],Q(69,4))
        self.assertEqual(b.apply(27,3,Q(8,9),'opening')[0],0)
        self.assertEqual(b.apply(27,3,1,'remaining')[0],0)
        self.assertEqual(b.apply(27,3,1,'cancel')[0],24)
        for s,q in ((28,0),(3,1),(0,-1),(3,0.25)):
            with self.assertRaises(ValueError):b.apply(27,s,q,'opening')
    def test_time(self):
        p=b.fixture()
        for r in permutations(p['history']):
            for t,key in [('17:49Z','B1'),('17:50Z','B2'),('23:30+05:30','B2')]:
                self.assertEqual(b.select(r,'2026-05-29T'+t)[0],key)
        p['history'][1][2]='2026-05-29T18:01Z'
        self.assertEqual(b.select(p['history'],p['cut'])[0],'B1')
    def test_ambiguous(self):
        p=b.fixture()
        h=p['history']
        for r in [[],h[1:],h+h,h+[['B3','B1',p['cut'],'opening']],h+[['B3','B2',p['cut'],'unknown']]]:
            with self.assertRaises(ValueError):b.select(r,p['cut'])
        with self.assertRaises(ValueError):b.stamp('2026-05-29T17:45')
    def test_retry(self):
        p=b.fixture()
        ledger={}
        for seq in permutations(p['envelopes']):
            a=b.review(dict(p,envelopes=seq),True,ledger)
            self.assertEqual(a['stored']['loans'],'86')
            self.assertTrue(b.review(dict(p,envelopes=seq),False,ledger)['pending'])
        self.assertEqual(len(ledger),1)
        p['cut']='2026-05-29T17:49Z'
        p['settlement']=['3','27/4']
        with self.assertRaisesRegex(ValueError,'request reused'):b.review(p,True,ledger)
    def test_partial(self):
        p=b.fixture()
        for seq in [[],p['envelopes'][:1],p['envelopes'][::2]]:
            ledger={}
            self.assertTrue(b.review(dict(p,envelopes=seq),True,ledger)['pending'])
            self.assertFalse(ledger)
    def test_conflict(self):
        p=b.fixture()
        for k in ('BS','BV','BX'):
            with self.assertRaises(ValueError):b.review(dict(p,envelopes=p['envelopes']+[['04',k,'4']]),True,{})
    def test_settlement(self):
        p=b.fixture()
        for q,reason in [('1/7','penny'),('1','receipt')]:
            p['envelopes'][1][2]=q
            with self.assertRaisesRegex(ValueError,reason):b.review(p,True,{})
class Week(TestCase):
    def test_merge(self):
        self.assertEqual(w.exchange([['a',15],['b',25]],[['c',32]],[['a','c',12],['b','c',20]],{'a':3,'b':5},{}),8)
        with self.assertRaises(ValueError):w.exchange([['a',15],['b',25]],[['c',32]],[['a','c',17],['b','c',15]],{'b':10},{})
    def test_new_money(self):
        p=w.fixture()
        self.assertEqual(w.exchange(p['maturity'],[['D1',25],['D2',10]],p['links'],p['returned'],{'D1':3}),5)
    def test_links(self):
        p=w.fixture()
        for k in ('starts','links','maturity'):
            with self.assertRaises(ValueError):w.roll(dict(p,**{k:p[k]*2}))
        self.assertEqual([i for i,status in w.run()['allocations'] if status=='ok'],[22])
    def test_schedule(self):
        rows=w.run()['orders']
        self.assertEqual(sorted(x['required'] for x in rows),[24]*4+[30]*2)
        self.assertTrue(all(x['trail'][-1]==3 for x in rows))
        p=w.fixture()
        self.assertRaises(ValueError,w.roll,dict(p,repaired=p['tickets']))
        for floor in range(6):self.assertEqual(w.schedule(p['repaired'],floor=floor)['passable'],floor<=3)
        p['tickets'][-1][0]=12
        self.assertRaises(ValueError,w.schedule,p['tickets'])
    def test_cohorts(self):
        rows=w.roll(w.fixture())
        self.assertEqual([r['groups'] for r in rows],[[67,16,12],[58,16,12],[18,48,12],[18,48,32],[18,48,32]])
        self.assertEqual(rows[-1]['funding'],[36,20,14,31])
    def test_migration(self):
        for i in range(51):
            self.assertEqual(w.mix(i),[1600000+15000*i,1850000+10000*i,250000-5000*i])
    def test_exposure(self):
        data=w.run()['exposure']
        for k,s in [('D2',10),('E1',12)]:
            for i,(act,frozen,swap) in enumerate(data[k]):
                loss=s*(3-i)*2500
                self.assertEqual(Q(act),420000-loss)
                self.assertEqual(Q(frozen),420000-loss*(Q(5,16) if k=='D2' else 1))
                self.assertEqual(Q(swap),420000-loss*(Q(5,16) if k=='E1' else 1))

import runoff6 as r
class Follow(TestCase):
    def test_repairs(self):
        arms=r.run()['repair']
        self.assertEqual([Q(x['loans_cash_flowerror_stockerror'][-1][1]) for x in arms],[3,Q(9,4),Q(15,4),3])
        self.assertEqual(arms[-1]['income_shortfall'],['200','50','125/3'])
    def test_rate(self):
        for i in range(101):
            for rate in [400,500,600]:
                rows=r.runoff(Q(i,100),rate)
                self.assertEqual(sum(Q(row[1]) for row in rows)+Q(rows[-1][2]),80000000)
                self.assertEqual(Q(rows[0][5]),200000)
        self.assertEqual(list(map(Q,r.runoff(Q(1,8))[2][4:])),[168750,153125])
        self.assertRaises(ValueError,r.runoff,Q(5,4))
    def test_branch(self):
        a=('market','credit','K',9)
        b=('industrial','serve','K',9)
        self.assertEqual(r.branch([b,a],True),[80,240,60,675000])
        self.assertEqual(r.branch([a,b],False),'hold')
        self.assertEqual(r.branch([a,a],True),'hold')
    def test_transfer(self):
        self.assertEqual(w.exchange([['U',30],['V',20]],[['N',36]],[['U','N',24],['V','N',12]],{'U':6,'V':8},{}),14)
        self.assertEqual(w.exchange([['J',48]],[['K',30],['L',24]],[['J','K',30],['J','L',18]],{},{'L':6}),-6)
