import unittest
import collection as c
import deferral as d

class Collections(unittest.TestCase):
    def setUp(self):
        self.cfg,self.amounts=c.load()
        self.events=c.receipts(self.cfg,403750,'partial')
        self.due='2026-10-05'
    def test_origins(self):
        self.assertEqual(self.amounts,(323000,403750))
        for amount in self.amounts:
            for case,bal in [('full',0),('missing',amount),('partial',amount-300000),('late_record',amount)]:
                events=c.receipts(self.cfg,amount,case)
                rows=c.ledger(amount,events,self.due,self.due)
                self.assertEqual(rows[-1]['closing'],bal)
                self.assertEqual(sum(x['due_today'] for x in rows),amount)
                self.assertEqual(rows[-2]['status'],'pending due date')
                self.assertEqual(sum(x['cash'] for x in rows)+bal,amount)
    def test_late(self):
        e=c.receipts(self.cfg,403750,'late_record')
        a=c.ledger(403750,e,self.due,self.due)
        b=c.ledger(403750,e,self.due,'2026-10-06')
        self.assertEqual([a[-1]['cash'],b[-1]['cash']],[0,300000])
        self.assertEqual(a,c.ledger(403750,[dict(e[0],gbp=123)],self.due,self.due))
    def test_conserve(self):
        for amount in self.amounts:
            e=c.receipts(self.cfg,amount,'partial')
            rows=c.ledger(amount,e,'2026-10-07','2026-10-07')
            self.assertEqual(rows,c.ledger(amount,e[::-1],'2026-10-07','2026-10-07'))
            self.assertEqual(rows[-1]['closing'],0)
            for x,y in zip(rows,rows[1:]):
                self.assertEqual(x['closing'],y['opening'])
                self.assertEqual(y['opening']+y['earned']-y['cash'],y['closing'])
    def test_replay(self):
        with self.assertRaisesRegex(ValueError,'receipt ID'):
            c.ledger(403750,self.events*2,self.due,self.due)
    def test_bad(self):
        for change in [dict(gbp=True),dict(gbp=0),dict(gbp=403751),dict(claim='A'),dict(currency='INR'),dict(kind='principal'),dict(value='2026-10-06')]:
            with self.assertRaises(ValueError):c.ledger(403750,[dict(self.events[0],**change)],self.due,self.due)
    def test_every_reset(self):
        rows=d.sweep()
        self.assertEqual(len(rows),93)
        for i,r in enumerate(rows):
            inc=1000*max(47-i,0)+750*min(45,92-i)
            self.assertEqual((r['flat'],r['raised'],r['net']),(323000,323000+inc,inc-36800))
        self.assertEqual([rows[i]['net'] for i in (0,43,44,47,92)],[43950,950,-50,-3050,-36800])
    def test_limit(self):
        ctx=d.inputs()
        with self.assertRaises(ValueError):d.calculate(ctx,ctx[3]+d.DAY)

import timeline
class Transfer(unittest.TestCase):
    def test_local(self):
        p=timeline.load()['A']
        q=timeline.project(p)
        self.assertEqual(q['flat'][1][1:],[42700,-79300,122000])
        self.assertEqual(q['raised'][1][1:],[42700,-86950,129650])
        self.assertEqual([x[1] for x in q['delta']],[-3000,0,0])
        self.assertEqual(timeline.project(dict(p,reset='2026-10-16'))['delta'][1][1],-450)
        self.assertEqual(timeline.project(dict(p,reset='2026-10-16',deposit='2026-09-14'))['delta'][1][1],0)
    def test_packet(self):
        p=timeline.load()['G']
        q=timeline.project(p)
        self.assertEqual(q['delta'][1][1:],[-300,-7500,7200])
        self.assertEqual(q['flat'][1][1],36600)
        self.assertEqual(timeline.project(dict(p,reset='2026-12-06'))['delta'][1][1],300)
    def test_changed_fix(self):
        p=timeline.load()['H']
        self.assertEqual(timeline.project(p)['delta'][1][1:],[-10000,-10000,0])
        self.assertEqual(timeline.project(dict(p,fix='2027-02-11'))['delta'][1][1:],[2400,-10000,12400])
    def test_reconcile(self):
        for p in timeline.load().values():
            for rows in timeline.project(p).values():
                for t,e,c,a in rows:self.assertEqual(e,c+a)
            with self.assertRaises(ValueError):timeline.project(dict(p,fix=p['pay']))
            with self.assertRaises(ValueError):timeline.project(dict(p,other=[0,0,0]))
