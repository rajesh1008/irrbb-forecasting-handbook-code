import unittest
from volume11 import *
class Fenwick(unittest.TestCase):
    def setUp(self):
        self.d=load()
        self.p=forecast(self.d)
    def test_future(self):
        h=self.d['eligible_history']
        self.assertEqual(fit(h+[['2027-04-30',118]],self.d['origin']),100)
        self.assertEqual(fit(h[:-1],self.d['origin']),99)
        with self.assertRaises(ValueError):fit(h+h,self.d['origin'])
    def test_principal(self):
        for case,expected in [('persistence',[6,11,3]),('runoff',[0,0,0]),('repair',[6,9,5]),('earlier',[5,10,5])]:
            self.assertEqual([r['fresh'] for r in self.p[case]['rows']],expected)
        self.assertEqual([r['facility_flow'] for r in self.p['repair']['rows']],[0,4,-1])
        self.assertEqual([r['cash'] for r in self.p['repair']['rows']],[6,5,5])
    def test_disposition(self):
        self.assertFalse(self.p['persistence']['admissible'])
        self.assertEqual(self.p['persistence']['gap'],2)
        self.assertFalse(card(self.d,[100,98,100],[0,10,0])['admissible'])
        self.assertTrue(card(self.d,[99,98,100],[0,10,0])['admissible'])
        self.assertFalse(card(self.d,[100,99,100],[6,10,0])['admissible'])
        self.assertTrue(card(dict(self.d,limit=5),[100,99,100],[6,10,0])['admissible'])
    def test_scores(self):
        y=[100,99,100]
        self.assertEqual([score(c,y,3)['weighted'] for c in self.p.values()],[7,42,1,2])
        self.assertEqual(score(self.p['persistence'],y,0)['weighted'],1)
        self.assertFalse(self.p['persistence']['admissible'])
    def test_grid(self):
        for a in range(94,107):
            for b in range(83,104):
                for c in range(93,103):
                    t=card(self.d,[a,b,c])
                    self.assertEqual(t['admissible'],a<=105 and b<=98 and c<=101 and b>=a-11 and c>=b-3)
                    self.assertEqual(sum(i['fresh'] for i in t['rows']),c-80)
