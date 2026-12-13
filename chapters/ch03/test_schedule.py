import unittest,json
from fractions import Fraction as F
from pathlib import Path
import schedule as s
class Timing(unittest.TestCase):
    def setUp(self):self.p=s.packet()
    def test_boundaries(self):
        for i in range(13):
            for r in (0,50,75,100):
                q=s.schedule(self.p,[dict(self.p['event'],boundary=i)],r)
                avg=F(1200+20*(12-i),12)
                self.assertEqual(q['totals']['base'],avg*34000)
                self.assertEqual(q['totals']['delta'],avg*(10000-80*r))
                self.assertEqual(q['totals']['up'],avg*(44000-80*r))
                self.assertEqual(sum(bool(v['event']) for v in q['rows']),1)
                self.assertEqual(q['rows'][-1]['close']['loan'],120000000)
                for j,row in enumerate(q['rows']):
                    self.assertEqual(row['earning']['loan'],100000000+20000000*(j>=i))
                    if j:self.assertEqual(row['prior'],q['rows'][j-1]['close'])
    def test_invalid(self):
        e=self.p['event']
        for events in [[e,e],[dict(e,deposit=0)],[dict(e,boundary=True)],[dict(e,boundary=13)]]:
            with self.assertRaises(ValueError):s.schedule(self.p,events,50)
        with self.assertRaises(ValueError):s.schedule(dict(self.p,currency='EUR'),[e],50)
    def test_false_match(self):
        old=json.loads(Path('evidence/pair.json').read_text())['pair'][1]
        q=s.schedule(self.p,[self.p['event']],50)
        self.assertEqual(old['gbp'],q['totals']['base'])
        self.assertNotEqual(old['key']['months'],[r['month'] for r in q['rows']])
        self.assertEqual(q['totals']['up'],4200000)
    def test_bridge(self):
        q=s.bridge(self.p)
        self.assertEqual([q[k] for k in ('volume','response','interaction','change')],[30000,-200000,-10000,-180000])
        self.assertEqual(q['average_volume'],25000)
        self.assertEqual(q['average_response'],-205000)
        for r in range(101):
            b=s.bridge(self.p,50,r)
            self.assertEqual(b['interaction'],-400*(r-50))
            self.assertEqual(sum(b['volume_first']),sum(b['response_first']))
            self.assertEqual(b['change'],b['average_response']+b['average_volume'])

import consolidate as g
class CrossBorder(unittest.TestCase):
    def setUp(self):
        self.p=g.load()
        self.d,self.old,self.e=self.p['returns']
    def test_levels(self):
        r=g.consolidate(self.p,[self.e,self.d])
        for k,base,delta in [('D1',4080000,720000),('E1',2300000,-70000)]:
            q=r['entities'][k]
            self.assertEqual((q['base'],q['up'],q['delta']),(base,base+delta,delta))
        self.assertEqual((r['group']['base'],r['group']['up'],r['meets']),(5920000,6584000,False))
        self.assertEqual(sum(x[3] for x in r['entities']['E1']['months'][:6]),-160000)
    def test_holds(self):
        for x in [self.old,dict(self.e,known='2026-03-31T18:01Z'),dict(self.e,loans=120000000),dict(self.e,tickets=['E20']*2),dict(self.e,months=6),dict(self.e,scenario='other'),dict(self.e,curve='G1'),self.d]:
            with self.assertRaises(ValueError):g.consolidate(self.p,[self.d,x])
    def test_fx(self):
        q=g.consolidate(self.p,[self.d,self.e])['entities']
        for n in range(70,91):
            r=g.translate(q,F(4,5),F(n,100))
            self.assertEqual(r['delta'],664000+(n-80)*22300)
        with self.assertRaises(ValueError):g.translate(q,F(-1))
    def test_each_lock(self):
        c=self.p['curves']['E1-local']
        for i in range(13):
            self.assertEqual(g.local(self.e,dict(c,locked_months=i))['delta'],F(500000*(12-i),12)-320000)

import rupee as r
class Campaign(unittest.TestCase):
    def test_full_grid(self):
        for i in range(13):
            for amt in [0,400000000,1000000000]:
                p=dict(r.load(),lock=i,initial=amt,checks=[[n,0] for n in range(1,13)])
                result=r.evaluate(p)
                self.assertEqual([v['month'] for v in result['rows']][::11],['2027-04','2028-03'])
                for n,m in result['at'].items():
                    self.assertEqual(m['delta'],r.direct(p,n))
                    self.assertEqual(m['base'],F(n*40000000,12))
                    self.assertEqual(m['up'],m['base']+m['delta'])
    def test_switch(self):
        p=r.load()
        self.assertEqual([i for i in range(13) if r.evaluate(dict(p,lock=i))['refer']],list(range(8)))
        self.assertEqual(r.direct(p,9),0)
        self.assertFalse(r.evaluate(dict(p,checks=[[6,-750000],[12,500000]]))['refer'])
        self.assertEqual(r.direct(dict(p,lock=9),12),-500000)
        for bp in (62,63):
            self.assertEqual(r.evaluate(dict(p,lock=9,pass_bp=bp))['refer'],bp==62)
    def test_transfer(self):
        p=r.variants()
        j,k=map(r.evaluate,(p['J'],p['K']))
        self.assertTrue(j['refer'])
        self.assertFalse(k['refer'])
        self.assertEqual(j['at'][6]['delta'],F(-1600000,3))
        self.assertEqual(j['at'][12]['room'],F(800000,3))
        self.assertEqual(k['at'][3]['room'],-50000)
        self.assertEqual(k['at'][12]['room'],F(200000,3))
        self.assertFalse(r.evaluate(dict(p['J'],lock=5))['refer'])
        self.assertTrue(r.evaluate(dict(p['K'],pass_bp=67))['refer'])
        self.assertFalse(r.evaluate(dict(p['K'],pass_bp=68))['refer'])
    def test_rejections(self):
        for change in [dict(unit='crore'),dict(use='regulatory'),dict(projection='2028-03-31'),dict(initial=2000000000),dict(checks=[]),dict(checks=[[6,0],[6,5]]),dict(deposit=1),dict(lock=13)]:
            with self.assertRaises(ValueError):r.evaluate(dict(r.load(),**change))
    def test_extra_checks(self):
        q=r.load()
        self.assertEqual(r.direct(dict(q,pass_bp=81),6),-1240000)
        self.assertEqual(r.direct(dict(q,pass_bp=82),6),-1280000)
        self.assertEqual(r.direct(dict(q,lock=7),12),500000)
        self.assertEqual(r.direct(dict(q,lock=8),12),0)
