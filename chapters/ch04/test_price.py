import unittest
from fractions import Fraction as Q
import price
class Replacement(unittest.TestCase):
    def setUp(self):
        self.p=price.fixture()
        self.a,self.b,self.c=[self.p[k] for k in ('short','long','prices')]
        self.d=price.factors(self.a,self.b,self.c)
    def test_sides(self):
        base,up=[price.one(self.p,b) for b in (500,600)]
        self.assertEqual(base['asset'],100)
        self.assertEqual(up['asset']*Q(106,100),105)
        self.assertEqual(base['net'],Q(3,1)/Q(105,100))
        self.assertEqual(up['net']-base['net'],Q(-10,371))
        self.assertEqual(base['accrued_half'],up['accrued_half'])
        self.assertEqual(Q(205,2)-base['half_asset'],Q(5,82))
        self.assertGreater(up['debt'],base['debt'])
    def test_zero_negative(self):
        self.assertGreater(price.discount(1,-100),1)
        self.assertEqual(price.discount(1,0),1)
        for bp in (-10000,-11000):
            with self.assertRaises(ValueError):price.discount(1,bp)
        for months in (0,13):
            with self.assertRaises(ValueError):price.discount(1,0,Q(months,12))
    def test_prices(self):
        self.assertEqual(self.d,(Q(20,21),Q(330,371)))
        for row,c in zip((self.a,self.b),self.c):
            self.assertEqual(price.present(row,self.d),c)
        self.assertEqual(self.d[0]/self.d[1]-1,Q(7,99))
        self.assertEqual(price.present([-99,106],self.d),0)
        self.assertEqual([self.b[i]-self.a[i] for i in range(2)],[-99,106])
    def test_exchange(self):
        for p in range(90,111):
            for first in (-10,0,5,10):
                for last in (-105,0,105):
                    prices=[100,p]; cash=[first,last]
                    pos=price.replicate(self.a,self.b,prices,cash)
                    matched=[pos['short']*x+pos['long']*y for x,y in zip(self.a,self.b)]
                    self.assertEqual(matched,cash)
                    self.assertEqual(pos['cost'],price.present(cash,price.factors(self.a,self.b,prices)))
    def test_false_friend(self):
        other=[self.d[0],Q(100,106)**2]
        offer=Q('98.18')
        self.assertLess(price.present(self.p['loan'],self.d),offer)
        self.assertGreater(price.present(self.p['loan'],other),offer)
        self.assertGreater(price.present(self.b,other),100)
        self.assertEqual(price.present(self.b,[Q(100,106),other[1]]),100)
    def test_bad_quote(self):
        for a,b,c in [(self.a,self.a,self.c),(self.a,self.b,[100,5]),(self.b,self.a,self.c)]:
            with self.assertRaises(ValueError):price.factors(a,b,c)
