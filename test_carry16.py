import unittest
import carry16 as c
import bands15 as b

class Carry(unittest.TestCase):
    def test_oracle(self):
        z=c.evaluate(b.load())
        self.assertEqual([x['source'] and x['source']['value'] for x in z['issues']],
                         [None,None,20000,20000,21000,22500,18500,24000,19000,25500,19500,21000])
        self.assertEqual(z['totals'],dict(carry=dict(signed=12000,absolute=26000),plan=dict(signed=-2000,absolute=19000),invalid_shift=dict(signed=5500,absolute=37500)))
        self.assertTrue(all(r['unavailable'] for r in z['paired']))
        self.assertEqual(sum(abs(r['carry'])-abs(r['plan']) for r in z['paired'][:8]),-500)
    def test_order(self):
        d=b.load()
        d['cards'].reverse();d['releases'].reverse()
        self.assertEqual(c.evaluate(d),c.evaluate(b.load()))
    def test_future(self):
        d=b.load()
        z=c.evaluate(d)
        next(r for r in d['releases'] if r['month']=='2028-11')['value']=999999
        y=c.evaluate(d)
        self.assertEqual(z['issues'],y['issues'])
        self.assertNotEqual(z['paired'][-1]['invalid_shift'],y['paired'][-1]['invalid_shift'])
        self.assertNotEqual(z['paired'][-2]['carry'],y['paired'][-2]['carry'])
    def test_tray(self):
        d=b.load()
        for day in ('05','12','20'):
            self.assertEqual(c.source(d,b.D('2029-01-'+day))['month'],'2028-12')
        cut=b.D('2028-12-31')
        self.assertEqual(c.source(d,cut)['value'],21000)
        next(r for r in d['releases'] if r['month']=='2028-11')['release']='2028-12-05'
        self.assertEqual(c.source(d,cut)['value'],26500)
        self.assertEqual(c.issue(d),c.issue(b.load()))
