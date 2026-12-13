import unittest
from unittest.mock import patch
import intake as lab
from itertools import permutations

class Intake(unittest.TestCase):
    def setUp(self):
        self.p=lab.packet()
    def test_before_accrual(self):
        with patch('intake.statement',side_effect=AssertionError('unsafe calculation')):
            r=lab.review(self.p,'repeat','single')
            self.assertIn('position L1',r['errors'])
            self.assertEqual([x[0] for x in r['packet']['rows'] if x[1]=='L1'],[1,4])
            self.assertEqual(r['gap_m'],100)
            self.assertIsNone(r['result'])
    def test_distinct_tickets(self):
        self.assertEqual(lab.sql_demo(self.p),[100,200])
        self.assertEqual(lab.review(self.p,'funded','double')['result'],dict(base=5400000,shock=7000000,delta=1600000))
        self.p['tickets']['L2'][-1]='draw-701'
        self.assertIn('ticket draw-701',lab.review(self.p,'funded','double')['errors'])
    def test_gap_and_omissions(self):
        r=lab.review(self.p,'unfunded','double')
        self.assertEqual((r['gap_m'],r['missing']),(100,['note-44']))
        r=lab.review(self.p,'original','double')
        self.assertEqual((r['gap_m'],r['errors']),(0,['coverage']))
        self.assertEqual(lab.statement(lab.unpack(self.p,'repeat')),dict(base=8400000,shock=10000000,delta=1600000))
    def test_replay(self):
        for rows in permutations(self.p['history']):
            p={**self.p,'history':rows}
            for t,b in [('2026-03-31T18:00:00Z',3400000),('2026-04-01T08:09:59Z',3400000),('2026-04-01T13:40:00+05:30',3150000)]:
                self.assertEqual(lab.replay(p,t)['result'],dict(base=b,shock=b+600000,delta=600000))
    def test_ambiguous_or_empty(self):
        with self.assertRaisesRegex(ValueError,'no admissible'):lab.replay(self.p,'2026-03-31T14:59:59Z')
        with self.assertRaisesRegex(ValueError,'timezone'):lab.replay(self.p,'2026-03-31T18:00')
        self.p['history'].append(dict(self.p['history'][0],id='R4',bp=450))
        with self.assertRaisesRegex(ValueError,'ambiguous'):lab.replay(self.p,self.p['origin'])
    def test_tiers(self):
        for m in range(202):
            self.assertEqual(lab.tier(m),sum(2500 if j<=50 else 7500 for j in range(1,m+1)))
        for a,d,res in [(100,[80],650000),(50,[40],400000),(100,[40,40],800000),(200,[160],1050000),(200,[80,80],1300000)]:
            self.assertEqual(lab.branch(a,d)['delta'],res)
        with self.assertRaises(ValueError):lab.tier(-1)
    def test_signed_statement_probe(self):
        from fractions import Fraction
        for extra,expected in [(0,65),(25,52)]:
            interest=extra*500*100
            flat=(5000000+interest)-(1600000+interest)
            stressed=(6000000+interest)-(1950000+interest)
            self.assertEqual((flat,stressed),(3400000,4050000))
            self.assertEqual(Fraction(stressed-flat,(100+extra)*100),expected)
    def test_ceiling_alternative(self):
        def net(rate,move):
            return min(rate+move,550)*10000-(200+move//2)*8000
        self.assertEqual(net(500,100)-net(500,0),100000)
        self.assertEqual(net(475,100)-net(475,0),350000)
        self.assertEqual(3750000-3400000,350000)
