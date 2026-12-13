from fractions import Fraction as F
from unittest import TestCase
import rights,defence,transfer_price
class Ownership(TestCase):
    def test_ledger(self):
        p=rights.packet()
        for q in (7765,7768,7770):
            x=rights.split(p|dict(offer_pence=q))
            self.assertEqual(x['before'],transfer_price.settle(6,F(199,2),'excluding','per100')['fair'])
            self.assertEqual(x['required'],F(8000,103))
            self.assertEqual(sum(r['amount'] for r in x['ledger'] if r['day']==p['due']),84)
            self.assertEqual(x['buyer'],-x['margin'])
    def test_calendar(self):
        for q,last in [(7765,-1),(7768,15),(7770,47)]:
            for n in range(366):
                x=rights.split(rights.packet()|dict(lag_days=n,offer_pence=q))
                owed=F(840000-103*q,10000)
                end=4-owed*F(3650000+600*n,3650000)
                self.assertEqual(x['covers'],n<=last)
                self.assertEqual(x['margin']*F(103,100)*F(3650000+600*n,3650000),end)
    def test_zero_and_negative(self):
        for bp in [-100,0]:
            x=rights.split(rights.packet()|dict(lag_days=90,lag_bp=bp))
            self.assertEqual(x['loss']<0,bp<0)
            self.assertEqual(x['loss']==0,bp==0)
    def test_bad_claim(self):
        for k,v in [('collector','seller'),('coupon_owner','buyer'),('basis','clean'),('lag_days',None),('lag_days',366),('accrued_extra',2),('offer_pence',7.5),('unit','USD')]:
            with self.assertRaises(ValueError):rights.split(rights.packet()|{k:v})
class Review(TestCase):
    def test_hand_trace(self):
        p=defence.load()
        q=defence.examine(p)
        self.assertEqual(q['opening'],F('121.512'))
        self.assertEqual(q['rolled'],F('126.575'))
        self.assertEqual(q['gain'],F(10600,105)-F('99.375'))
        self.assertEqual(q['carry']+q['gain'],q['total_change'])
        for i in (508,509):
            self.assertEqual(defence.examine(p|dict(new_bp=i))['review'],i==508)
    def test_false_agreement(self):
        q=defence.examine(defence.load()|dict(recorded=['28.20','104.95']))
        self.assertEqual(q['reported'],q['combined'])
        self.assertEqual(len(q['errors']),2)
        self.assertFalse(q['usable'])
    def test_transfer(self):
        for a,b,c,d,e,f,g in [(50,800,'56','104','147.36','153.50',False),(30,400,'36','124.8','146.88','153',True)]:
            p=defence.load()|dict(principal=150,rate_bp=400,repay=a,new_bp=b,recorded=[c,d])
            q=defence.examine(p)
            self.assertEqual((q['opening'],q['rolled'],q['review'],q['usable']),(F(e),F(f),g,True))
            if g:
                z=defence.examine(p|dict(recorded=['37','123.76']))
                self.assertEqual(z['reported'],q['combined'])
                self.assertFalse(z['usable'])
