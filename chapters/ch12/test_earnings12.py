import unittest
from earnings12 import *

class Daily(unittest.TestCase):
    def test_release(self):
        for d in range(1,31):
            self.assertEqual(accrue(release(d,500))[0]['gross'],500*(31-d))
        self.assertEqual(accrue(release(13,500))[0]['gross'],9000)
    def test_cost(self):
        self.assertEqual(run()[0]['net'],dict(early=6000,late=-8500,line=16000,early_line=15500))
    def test_averages(self):
        a=run()[0]['accounts']
        for k in ('reset','rival'):
            self.assertEqual(a[k]['simple_product'],30000)
            self.assertEqual(a[k]['amount_days'],182500000)
        self.assertEqual(a['reset']['weighted_bp'],640)
        self.assertEqual(a['reset']['gross'],32000)
        self.assertEqual(a['rival']['gross'],29000)
    def test_calendar(self):
        for d in (9,11):
            with self.assertRaises(ValueError):accrue([(start,april(10),principal,500),(april(d),end,principal,400)])
        with self.assertRaises(ValueError):accrue(release(30,500)[1:])
        self.assertIsNone(accrue([(start,end,0,400)])[0]['weighted_bp'])
    def test_split(self):
        for d in range(2,31):
            self.assertEqual(accrue([(start,april(d),principal,500),(april(d),end,principal,500)])[0],accrue(release(1,500))[0])
