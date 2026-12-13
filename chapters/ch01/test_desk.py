import unittest,contextlib,io
from desk import *
from experiments import quarters,experiment
with contextlib.redirect_stdout(io.StringIO()):
    from quarter_oracle import shock_effect
class DeskTests(unittest.TestCase):
    def setUp(self):
        self.p,self.r=inputs()
        self.pos,_=freeze_plan(self.p,self.r)
    def test_opening(self):
        self.assertEqual(accrual(self.pos,12,0,50),3400000)
        self.assertEqual(accrual(self.pos,12,100,50),4000000)
        self.pos['loan']=(100,500,12)
        self.assertEqual(accrual(self.pos,12,100,50),3000000)
    def test_symmetric_shocks_and_closed_form(self):
        for lag in range(14):
            for h in (6,12):
                for beta in (0,25,50,75,100):
                    self.pos['loan']=(100,500,lag)
                    # Partial months may give fractional pounds. Require a hold in those cases.
                    d=F(1000000*max(0,h-lag)-8000*beta*h,12)
                    if d.denominator!=1:
                        with self.assertRaises(ValueError): accrual(self.pos,h,100,beta)
                    else:
                        for sign in (-1,1):
                            self.assertEqual(accrual(self.pos,h,sign*100,beta),3400000*h//12+sign*d)
    def test_two_oracles(self):
        for v in ([100,0,0,0],[100]*4,[100,100,0,0],[100,60,60,60]):
            self.assertEqual(F(quarters(v)[2]),shock_effect(v))
        self.assertEqual(quarters([100]*4,0,450),(D('3.025'),D('3.625'),D('.60')))
        with self.assertRaises(ValueError): quarters([100,0])
    def test_bad_packets(self):
        for k,v in [('currency','INR'),('known_at','2026-04-01T01:00Z'),('rate_bp',''),('position_id','D1A'),('effective','2026-03-30'),('principal_m','110')]:
            rows=deepcopy(self.r); rows[0][k]=v
            with self.subTest(field=k),self.assertRaises(ValueError): freeze_plan(self.p,rows)
        with self.assertRaises(ValueError): freeze_plan(self.p,self.r[:-1])
    def test_sql_hand_cells(self):
        db=seed()
        for (d,h,s),expected in {('2026-12-31',6,'down'):-300000,('2026-12-31',12,'up'):600000,('2027-03-31',6,'up'):360000,('2027-03-31',12,'down'):-720000,('2027-03-31',12,'up'):720000}.items():
            row=db.execute('SELECT * FROM result WHERE cube_id=? AND projection_date=? AND risk_horizon=? AND scenario_id=?',('C2',d,h,s)).fetchone()
            self.assertEqual(row['delta_gbp'],expected)
            self.assertEqual(db.execute(Path('query.sql').read_text(),dict(row)).fetchone()['delta_gbp'],expected)
        with self.assertRaises(sqlite3.IntegrityError): db.execute('INSERT INTO cell SELECT * FROM cell LIMIT 1')
        self.assertEqual(len(compare_challenger(db)),8)
    def test_visibility(self):
        db=seed(); old,new=[stage_extract(db,c) for c in ('C1','C2')]
        for case in ('stale','blind','wrong_cell','correction','failed','recovered','no_auth'):
            r=simulate(db,old,new,case,'analyst' if case=='no_auth' else 'controller')
            self.assertEqual(r['active_hash'],digest(new if case=='recovered' else old))
            if case=='stale': self.assertEqual(r['failed_views'],['executive/chart','executive/commentary'])
            if case=='wrong_cell': self.assertEqual(r['failed_views'],['executive/chart'])
        self.assertEqual(len(verify_served_cells(new,{})),4)
    def test_controlled_studies(self):
        experiment()
        scores=json.loads((OUT/'folds.json').read_text())['scores']
        for k,r in scores.items():
            self.assertEqual(r['curve_model']<r['mean_model'],k.endswith('revised'))
        a=json.loads((OUT/'axes.json').read_text())
        self.assertEqual(sum(x!=y for x,y in zip(a['correct'],a['transposed'])),4)
        self.assertEqual(quarters([100,60,60,60],20)[2],D('.225'))
if __name__=='__main__': unittest.main()
