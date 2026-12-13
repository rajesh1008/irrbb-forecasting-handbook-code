from unittest import TestCase
from datetime import timedelta
from fractions import Fraction as F
import close_lab as local,calendar_lab as cal

class Local(TestCase):
    def test_mortgage(self):
        for lag,level,delta in [(6,870000,-30000),(3,990000,90000)]:
            v=local.calculate(dict(local.fixture(),locked_months=lag))
            t=v['totals']
            self.assertEqual((t['base'],t['shock'],t['change']),(900000,level,delta))
            self.assertEqual(F(t['base']*100,48000000),F(15,8))
            self.assertEqual(v['rows'][lag-1]['change'],-22500)
            self.assertEqual(v['rows'][lag]['change'],17500)
    def test_every_lock(self):
        for lag in range(13):
            p=dict(local.fixture(),locked_months=lag)
            self.assertEqual(local.calculate(p)['totals']['change'],local.oracle(p))
    def test_scope(self):
        for kwargs in [dict(currency='INR'),dict(locked_months=-1),dict(locked_months=13),dict(fixed_m=14),dict(deposit_bp='250')]:
            with self.assertRaises(ValueError):local.calculate(dict(local.fixture(),**kwargs))
    def test_controls(self):
        a=local.calculate(local.fixture())
        b=local.calculate(dict(local.fixture(),plan='A2',locked_months=3))
        for copy,role,token in [(a,'treasurer',b),(dict(b,note=a['note']),'treasurer',b),(b,'analyst',b),(b,'treasurer',a)]:
            self.assertEqual(local.decide(a,b,copy,role,local.digest(token))['active'],'A1')
        self.assertEqual(local.decide(a,b,b,'treasurer',local.digest(b))['active'],'A2')
    def test_reassessment(self):
        p=dict(local.fixture(),loan_m=60,deposit_m=48,fixed_m=12,loan_bp=500,deposit_bp=300,fixed_bp=250,deposit_move_bp=50,locked_months=8)
        self.assertEqual(local.calculate(p)['totals']['shock'],1220000)
        self.assertEqual(local.calculate(dict(p,locked_months=6))['totals']['shock'],1320000)

class Dates(TestCase):
    def test_ledger(self):
        p=cal.fixture()
        for stress,levels in [(False,(488000,120000,368000)),(True,(524800,64800,460000))]:
            r=cal.daily(p,stress)
            a=cal.totals(r,p['end'])
            self.assertEqual((a['accrual'],a['cash'],a['receivable']),levels)
            self.assertEqual(cal.totals(r,'2026-10-06')['cash'],levels[0])
    def test_boundary(self):
        p=cal.fixture()
        for shock,answer in [('2026-06-29',54400),('2026-06-30',-37200),('2026-05-16',36800)]:
            self.assertEqual(cal.oracle(dict(p,shock=shock)),answer)
    def test_exhaustive(self):
        p=cal.fixture()
        for n in range(184):
            q=dict(p,shock=(cal.D(p['draw'])+timedelta(days=n)).isoformat())
            self.assertEqual(cal.totals(cal.daily(q,True),q['end'])['accrual']-488000,cal.oracle(q))
    def test_missing_interval(self):
        p=cal.fixture(); p['coupons'][1]['start']='2026-07-02'
        with self.assertRaises(ValueError):cal.daily(p,True)
    def test_payment_lag(self):
        p=cal.fixture();p['coupons'][1]['pay']='2026-10-08'
        a=cal.totals(cal.daily(p,True),'2026-10-06')
        self.assertEqual((a['cash'],a['accrual']),(64800,524800))
    def test_first_payment(self):
        r=cal.daily(cal.fixture(),True)
        for stop,amt in [('2026-07-03',0),('2026-07-04',364000)]:
            self.assertEqual(cal.totals(r,stop)['received'],amt)
        self.assertEqual(cal.totals(r,'2026-07-04')['payable'],5200)

class TransferChallenge(TestCase):
    def test_blind_case(self):
        # Monthly arithmetic versus independent manually labelled annual results
        for lock,extra,expected in [(7,0,1110000),(7,100,1065000),(8,0,1050000),(8,100,1005000)]:
            cash=0
            for m in range(12):
                cash+=(72*(400+100*(m>=lock))-54*250-18*(400+extra*(m>=9)))*F(100,12)
            self.assertEqual(cash,expected)
    def test_mixed_cohorts(self):
        for early,expected in [(10,-5000),(12,0),(14,5000)]:
            self.assertEqual(sum(F(10000,12)*(early*(m>=3)+(48-early)*(m>=6))-22500 for m in range(12)),expected)
