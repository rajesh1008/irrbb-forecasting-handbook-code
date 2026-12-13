from unittest import TestCase
from behaviour8 import F,run,cfg,rows,fit,path,book,notice,voluntary,switch,H,L,M,cost

class BehaviourTests(TestCase):
    @classmethod
    def setUpClass(cls):cls.r=run()

    def test_notices(self):
        n=cfg['notices']
        self.assertEqual([notice(n,'2027-05-31',d) for d in ('2027-05-31','2027-06-01')],[200,230])
        late=[n[0],[*n[1][:2],'2027-06-02',*n[1][3:]]]
        self.assertEqual(notice(late,'2027-05-31','2027-06-01'),200)
        self.assertEqual(notice(late,'2027-06-02','2027-06-01'),230)
        self.assertEqual(self.r['annual_notice'],1800000)

    def test_population(self):
        self.assertEqual(self.r['mix'],[2000000,1876000])
        self.assertEqual(cost(M,80,12),8000)

    def test_lag(self):
        self.assertEqual(self.r['sse'],[1270,1020,20])
        self.assertEqual(self.r['mixed'],[(F(11,40),F(11,40),F(21,40)),50])
        self.assertEqual(self.r['lag'],H)

    def test_instability(self):
        for y,expect in [(F(61,4),H),(F(63,4),(F(3,4),F(3,4),0))]:
            self.assertEqual(fit([(20,20,15),(21,20,y)]),expect)
        with self.assertRaises(ValueError):fit(rows([20]*4,[15]*4,20))
        with self.assertRaises(ValueError):rows([20],[10],None)

    def test_ledger(self):
        self.assertEqual([e[0] for e in self.r['exceptions']],['singular','opening','ambiguous','gap','ineligible'])

    def test_shadow(self):
        a,b=[self.r['paths'][k] for k in ('fresh','shadow')]
        self.assertEqual([v['paid'] for v in a],[102,100,105,115])
        self.assertEqual([v['paid'] for v in b],[102,100,100,100])
        self.assertEqual(112+sum(v['delta']+v['blocked'] for v in a),115)

    def test_touch(self):
        for level in range(100,151):
            for fall in range(0,81):
                a,b=path([-fall,0],level,100,H)
                self.assertEqual(b['paid'],max(100,level-F(3*fall,4)))
                self.assertEqual(b['blocked']>0,level-F(3*fall,4)<100 and fall>0)
        self.assertEqual(len(self.r['cuts']),81)

    def test_regime(self):
        self.assertEqual([self.r[k] for k in ('common_error','intercept_error')],[F('62.5'),F('34.375')])
        self.assertEqual([v['error'] for v in self.r['trial'].values()],[-28000,-13000,2000])
        self.assertEqual([v['mae'] for v in self.r['trial'].values()],[F('3.625'),F('1.75'),F('.625')])

    def test_limits(self):
        p=self.r['paths']
        self.assertEqual([p[k][-1]['paid'] for k in ('raw','limited')],[275,230])
        self.assertTrue(all(r['review'] for r in p['limited']))
        self.assertEqual([r['review'] for r in p['diagnostic']],[False,True,False])
        self.assertEqual([r['paid'] for r in p['diagnostic']],[215,F('217.5'),F('212.5')])

    def test_direction(self):
        k=fit(rows(cfg['moves'],cfg['early']),True)
        self.assertEqual([r['paid'] for r in path([40,-40,0]*11,k=k)][-3:],[110,100,100])
        self.assertEqual(path([-20],k=k,prev=40)[0]['change'],0)

    def test_prepayment(self):
        self.assertFalse(switch(200000,422))
        self.assertTrue(switch(200000,421))
        self.assertEqual(self.r['prepay'][:2],[600000,F(1,20)])
        self.assertIsNone(voluntary(100,100,0))
        with self.assertRaises(ValueError):voluntary(100,100,1)

    def test_earnings(self):
        self.assertEqual(self.r['four'],[3400000,F(10660000,3),3062500,F(9647500,3)])
        self.assertEqual(self.r['cases'],1586)
        self.assertLess(book(14*M,3),3400000)
        self.assertEqual(book(14*M,3,instant=True),3402500)
        self.assertGreater(book(30*M,9),3400000)
        self.assertGreater(book(11*M,3,cap=10*M),3400000)
        self.assertLess(book(12*M,3,cap=10*M),3400000)

    def test_group(self):
        self.assertEqual(self.r['transfers'],[10000,F(125500,3),F(27625,3),F(100000,3),F(19550000,3)])

    def test_pending_notice(self):
        self.assertEqual(self.r['worksheet'],dict(X=102000,Y_immediate=96000,Y_effective=93000,pending=110,net=[F(5000,3),F(20000,3)]))

    def test_worksheets(self):
        self.assertEqual([[v['paid'] for v in self.r['paths'][key]] for key in ('X','Y')],[[110,110,120],[110,100,110]])
