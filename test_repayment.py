import unittest
from repayment import inputs,price,DAY

class Repayment(unittest.TestCase):
    def test_all_dates(self):
        ctx=inputs()
        self.assertEqual((ctx[3]-ctx[2]).days,92)
        for i in range(92):
            ctx[1]['received']=str(ctx[2]+i*DAY)
            for clause,remaining in [('opening',92-i),('close',91-i)]:
                q=price(ctx,clause)
                self.assertEqual([p['coupon'] for p in q['paths']],[368000-1000*remaining,460000-1250*remaining])
                self.assertEqual(q['delta']['net'],55200-250*remaining)
                self.assertTrue(all(p['principal_close']==27000000 for p in q['paths']))
    def test_clauses(self):
        a,b=[price(inputs(),c) for c in ('opening','close')]
        self.assertEqual([p['coupon'] for p in a['paths']],[323000,403750])
        self.assertEqual([p['coupon'] for p in b['paths']],[324000,405000])
        self.assertEqual([a['delta']['coupon'],b['delta']['coupon']],[80750,81000])
    def test_investment(self):
        for pol,lag,expected in [('idle',0,43950),('placed',0,50700),('placed',1,50550),('flat',0,43950)]:
            q=price(inputs(),'opening',pol,lag)
            self.assertEqual(q['delta']['net'],expected)
            self.assertEqual(q['delta']['expense'],36800)
        self.assertEqual([p['placement'] for p in price(inputs(),policy='flat')['paths']],[22500]*2)
    def test_invalid(self):
        for patch in [dict(received='2026-10-01'),dict(amount_gbp=-1),dict(amount_gbp=36000000)]:
            ctx=inputs()
            ctx[1].update(patch)
            with self.assertRaises(ValueError):price(ctx)
        with self.assertRaises(ValueError):price(inputs(),'close','placed')
