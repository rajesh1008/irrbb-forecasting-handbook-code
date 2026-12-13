import unittest
from windows import matrix,load
class Windows(unittest.TestCase):
    def test_members(self):
        w=matrix(load())
        for row,(first,last,k,money) in zip(w.values(),[('2026-01','2026-12',3,3540000),('2026-04','2027-03',0,3510000),('2027-01','2027-12',0,2970000)]):
            self.assertEqual((row['months'][0][0],row['months'][-1][0],row['observed'],row['total']),(first,last,k,money))
            self.assertEqual(len(set(x[0] for x in row['months'])),12)
        self.assertEqual([x['headroom'] for x in w.values() if x['eligible']],[-30000])
    def test_revise(self):
        self.assertEqual([x['total'] for x in matrix(load(),5000).values()],[3540000,3525000,3030000])
        self.assertEqual(matrix(load(),2500)['projected_forward']['headroom'],0)
    def test_bad(self):
        for col,val in [(0,'2026-03'),(1,8),(3,'observed')]:
            p=load()
            p['blocks'][1][col]=val
            with self.assertRaises(ValueError):matrix(p)
        with self.assertRaises(ValueError):matrix(dict(load(),origin='2026-03-30'))

import pairing
class Pairs(unittest.TestCase):
    def test_levels(self):
        a,b=pairing.levels(pairing.load(),load())
        self.assertEqual([a['gbp'],b['gbp']],[2970000,3570000])
        self.assertEqual(pairing.compare([b,a],a['key']),12*50000)
        x,y=pairing.levels(dict(pairing.load(),deposits=[80000000,200,75]),load())
        self.assertEqual(y['gbp'],3370000)
        self.assertEqual(pairing.compare([x,y],x['key']),400000)
    def test_wrong_strip(self):
        a,b=pairing.levels(pairing.load(),load())
        for k in a['key']:
            with self.assertRaises(ValueError):pairing.compare([a,dict(b,key=dict(b['key'],**{k:None}))],a['key'])
        for rows in [[a],[a,a],[a,b,b],[a,dict(b,gbp=True)]]:
            with self.assertRaises(ValueError):pairing.compare(rows,a['key'])
    def test_wrong_pair(self):
        a,b=pairing.levels(pairing.load(),load())
        with self.assertRaises(ValueError):pairing.compare([a,b],dict(a['key'],close='2026-03-31'))
