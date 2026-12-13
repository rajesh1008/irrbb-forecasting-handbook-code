import unittest
from fractions import Fraction as F
from datetime import date as D,timedelta
import boundary_lab as b

class Boundaries(unittest.TestCase):
    def setUp(self):self.p=b.load()
    def test_invoice(self):
        q=b.split(self.p)
        self.assertEqual([q[k] for k in ['days','opening','earned','invoice']],[93,8000,364000,372000])
        self.assertEqual(b.funded(self.p)['quarter_net'],F(728000,3))
    def test_all_splits(self):
        for divisor in (360,365):
            for n in range(94):
                cut=D(2026,3,30)+timedelta(days=n)
                r=b.split(dict(self.p,opening=str(cut)),divisor)
                daily=F(1440000,divisor)
                self.assertEqual(r['opening'],sum(daily for j in range(93) if j<n))
                self.assertEqual(r['earned'],sum(daily for j in range(93) if j>=n))
    def test_late_funding(self):
        self.p['funding'][0]['start']='2026-04-01'
        with self.assertRaisesRegex(ValueError,'unreconciled'):b.funded(self.p)
    def test_leap(self):
        p=dict(self.p,principal=36500000,loan_bp=300,fix='2027-12-28',draw='2027-12-29',opening='2028-01-01',stop='2028-03-01',payment='2028-03-03')
        q=b.split(p,365)
        self.assertEqual((q['days'],q['opening'],q['earned'],q['invoice']),(63,9000,180000,189000))
        self.assertEqual(b.split(p,360)['invoice'],191625)
    def test_pennies(self):
        q=b.split(self.p,365)
        self.assertEqual(q['invoice_pence'],round(F(144000000*93,365)))
        self.assertEqual(b.pennies(F(1,200)),1)
    def test_calendar(self):
        # Daily oracle uses hard-coded counts from the paper calendars.
        for rule,pay,days,due in [('following',False,33,'2026-11-03'),('modified',False,29,'2026-10-30'),('following',True,30,'2026-11-03')]:
            r=b.changeover(self.p,rule,pay)
            self.assertEqual(r['due'],due)
            self.assertEqual(r['total'],sum(4000 if j<days else 5000 for j in range(61)))
        with self.assertRaises(ValueError):b.changeover(self.p,'modified',True)
    def test_secondary_calendar(self):
        self.p['roll']['closed']=[]
        self.assertEqual(b.changeover(self.p,'following')['reset'],'2026-11-02')
    def test_cutoffs(self):
        c=self.p['clock']
        for k in ['observed','released','received']:
            self.assertIsNone(b.price_asof(c,c[k])['coupon_bp'])
        self.assertEqual(b.price_asof(c,'2026-06-29T14:42:00+05:30')['coupon_bp'],500)
        self.assertIsNone(b.price_asof(c,'2026-06-29T09:11:59Z')['coupon_bp'])
    def test_time_order(self):
        c=self.p['clock']
        with self.assertRaises(ValueError):b.price_asof(dict(c,accepted=c['observed']),c['received'])
        with self.assertRaises(ValueError):b.price_asof(c,'2026-06-29T10:11')
        with self.assertRaises(ValueError):b.scenario_delta(c,'2026-06-29T09:00Z')
        self.assertEqual(b.scenario_delta(c,'2026-06-29T08:59Z'),92000)
        self.assertEqual(b.scenario_delta(c,'2026-06-29T09:01Z'),0)
    def test_postings(self):
        series=b.postings(F(288000,73),93)
        self.assertEqual(series[:3],[394521,394520,394521])
        self.assertEqual(sum(series),36690411)
        self.assertEqual(93*series[0]-sum(series),42)
        self.assertEqual(b.postings(F(1,250),2),[0,1])
        for k in range(94):
            self.assertEqual(sum(series[:k]),round(F(144000000*k,365)))
    def test_offices(self):
        t=D(2026,11,3)
        self.assertEqual(b.lookback(t,2,set()),D(2026,10,30))
        self.assertEqual(b.lookback(t,2,{D(2026,11,2)}),D(2026,10,29))
        with self.assertRaises(ValueError):b.lookback(t,-1,set())
    def test_price_coverage(self):
        sat,tue=D(2026,10,31),D(2026,11,3)
        for a,z,money,n in [(sat,tue,260000,0),(tue,sat,287000,2),(tue,tue,272000,1)]:
            q=b.owners(self.p,a,z)
            self.assertEqual(q['total'],money)
            self.assertEqual(q['invalid_dates'],{} if n==1 else dict.fromkeys(['2026-10-31','2026-11-01','2026-11-02'],n))
        q=b.changeover(self.p,'following')
        r=b.changeover(self.p,'following',True)
        self.assertEqual((q['first']-r['first'],q['total']-r['total']),(12000,-3000))
    def test_replay(self):
        c=self.p['clock']
        altered=dict(c,rate_bp=425)
        for t,state in zip(['08:59','09:01','09:05','09:10'],['unfixed','await publication','await feed','await validation']):
            cut='2026-06-29T'+t+'Z'
            self.assertEqual(b.price_asof(c,cut),dict(state=state,coupon_bp=None))
            self.assertEqual(b.price_asof(c,cut),b.price_asof(altered,cut))
        self.assertEqual(b.price_asof(altered,c['accepted'])['coupon_bp'],525)
    def test_exercise_f(self):
        x=dict(self.p,principal=18250000,fix='2027-12-28',draw='2027-12-30',opening='2028-01-01',stop='2028-03-02',payment='2028-03-03')
        r=b.split(x,365)
        self.assertEqual([r[k] for k in ('days','opening','earned','invoice')],[63,4000,122000,126000])
