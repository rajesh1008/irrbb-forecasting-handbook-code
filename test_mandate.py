from unittest import TestCase
from copy import deepcopy
from datetime import timedelta
from itertools import permutations
import mandate as m

class Mandate(TestCase):
    def setUp(self):
        self.p=m.packet()
        self.rows=m.bundle('recovered')
    def test_inclusive(self):
        for name,s in self.p['sources'].items():
            for sec in [-1,0,1]:
                x=deepcopy(self.p)
                x['sources'][name][1]=(m.instant(x['origin'])-timedelta(minutes=s[-1])+timedelta(seconds=sec)).isoformat()
                check=m.audit(x)[name]
                self.assertEqual('old' in check['failures'],sec<0)
        self.assertEqual(m.audit(self.p)['curve']['age_seconds'],1800)
    def test_separate_clocks(self):
        for minute in [45,55,56]:
            q=self.p|dict(check=f'2026-04-01T08:{minute}Z')
            v=m.decide(q,'recovered',self.rows)
            self.assertEqual(v['reasons'],[] if minute<=55 else ['permission'])
        self.p['sources']['response'][2]='2026-03-31T18:01Z'
        self.assertEqual(m.audit(self.p)['response']['failures'],['late'])
    def test_position(self):
        self.p['sources']['positions'][2]='2026-03-31T14:59Z'
        self.assertIn('tape incomplete',m.audit(self.p)['positions']['failures'])
    def test_rule_change(self):
        self.p['sources']['curve'][3]=31
        self.assertIn('version or rule',m.audit(self.p)['curve']['failures'])
        for update in [dict(owner='operator'),dict(candidate=self.p['prior']),dict(check='2026-04-01T09:01Z'),dict(sources={})]:
            with self.assertRaises(ValueError):m.audit(self.p|update)
        with self.assertRaises(ValueError):m.instant('2026-03-31T18:00')
    def test_reorder(self):
        for rows in permutations(self.rows):
            self.assertTrue(m.decide(self.p,'recovered',rows)['ask_controller'])
    def test_receipt_integrity(self):
        for i in range(4):
            for key in ['served_id','cube_id','workbook','extract_id','content_hash','audience','view_name']:
                rows=deepcopy(self.rows)
                rows[i][key]='other'
                self.assertFalse(m.decide(self.p,'recovered',rows)['ask_controller'])
            self.assertFalse(m.decide(self.p,'recovered',self.rows[:i]+self.rows[i+1:])['ask_controller'])
            self.assertFalse(m.decide(self.p,'recovered',self.rows+[self.rows[i]])['ask_controller'])
    def test_counterexamples(self):
        for case,n in [('stale',4),('blind',2),('wrong_cell',1)]:
            self.assertEqual(len(m.decide(self.p,case,m.bundle(case))['reasons']),n)
        self.assertEqual(m.decide(self.p,'recovered',self.rows,withdrawn=True)['reasons'],['withdrawn'])
        self.assertEqual(m.decide(self.p,'recovered',self.rows,job='queued')['reasons'],['job'])
    def test_reissue(self):
        for case,tag in [('stale','P'),('blind','Q')]:
            v=m.decide(self.p,case,m.bundle(case))
            self.assertEqual(v,m.decide(self.p,tag,m.learner(case,tag)))

import timing_review as t
class Timetable(TestCase):
    def test_cases(self):
        staff=t.cases()
        for name,mins in [('two',6),('cover',8),('late',7),('flex',6)]:
            v=t.solve(staff[name])
            self.assertEqual(v['minutes'],mins)
            self.assertEqual(v['feasible'],mins<=6)
            self.assertEqual(set(t.TASKS),{x['task'] for x in v['steps']})
            slots=set()
            for x in v['steps']:
                self.assertIn(x['task'].split()[0],staff[name][x['who']][1])
                slots.add((x['who'],x['start']))
            self.assertEqual(len(slots),4)
        self.assertEqual(t.solve(staff['absence'])['tested'],0)
        self.assertTrue(t.solve(staff['cover'],release=1)['feasible'])
    def test_capacity(self):
        for n in range(1,5):
            staff={i:(0,['executive','treasury']) for i in range(n)}
            for ready in range(6):
                v=t.solve(staff,ready)
                self.assertEqual(v['minutes'],ready+(4+n-1)//n+1)
                self.assertEqual(v['tested'],n**4)
    def test_extended_deadline(self):
        v=t.solve(t.cases()['cover'],deadline=9)
        self.assertTrue(v['within'])
        self.assertFalse(v['permission'])
        self.assertFalse(v['feasible'])
    def test_earlier_refresh(self):
        self.assertEqual(t.solve(t.cases()['late'],release=2)['finish'],'08:56')
