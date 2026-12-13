import unittest
from fractions import Fraction as F
import bands15 as b
import view15 as v
from pathlib import Path

class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.x=v.make()
    def setUp(self):
        self.d=b.load()
        self.end=b.D('2029-01-20')
    def test_cash(self):
        for t,expected in [(90,[59400,54900,50400]),(59,[60950,58000,55050]),(0,[63900]*3)]:
            self.assertEqual([b.savings(r,t) for r in (25,50,75)],expected)
        for args in [(1,91),(True,1),(101,0),(1,30,21)]:
            with self.assertRaises(ValueError):b.savings(*args)
    def test_joint_price(self):
        self.assertEqual([r[2] for r in self.x['grid']],[59400,54900,50400,60300,56700,53100])
        self.assertEqual(sorted(r[2] for r in self.x['grid'] if r[3]),[53100,54900,56700,59400])
        self.assertEqual(146970-275*60-90*72,123990)
    def test_histories(self):
        self.assertEqual([y for _,y in sorted(b.bootstrap().items())],[1,4,10,20,31,40,44,40,31,20,10,4,1])
        self.assertEqual((self.x['percentiles'],self.x['histories']),([35,65],226))
        reduced=sorted(63900-60*(a+c+d) for a in [20,40,60] for c in [20,40,60] for d in [20,40,60])
        self.assertEqual([reduced[2],reduced[24]],[54300,59100])
    def test_prior(self):
        self.assertEqual([sum(y<=r for y in self.d['prior_absolute_errors']) for r in (2000,2500,3000)],[11,16,17])
    def test_roster(self):
        for key in ('cards','releases'):
            d=b.load();d[key].append(d[key][0])
            with self.assertRaises(ValueError):b.assess(d,self.end)
        self.d['cards'].pop()
        with self.assertRaises(ValueError):b.assess(self.d,self.end)
    def test_cut(self):
        for cut,hit,n,pending in [('2028-12-31',8,10,2),('2029-01-05',9,11,1),('2029-01-12',9,12,0)]:
            a=b.assess(self.d,b.D(cut))
            self.assertEqual((a['sums']['inside'],a['n'],a['pending']),(hit,n,pending))
        self.assertIsNone(b.assess(self.d,b.D('2027-12-31'))['coverage'])
    def test_future_correction(self):
        q=b.D('2029-01-19')
        prior=b.assess(self.d,q,policy='latest')
        r=next(r for r in self.d['releases'] if r['version']==2)
        r['value']=10000000
        self.assertEqual(prior,b.assess(self.d,q,policy='latest'))
        self.assertEqual(b.assess(self.d,self.end)['coverage'],F(3,4))
    def test_bad_requests(self):
        for kw in [dict(policy='best'),dict(radius=-1),dict(radius=True)]:
            with self.assertRaises(ValueError):b.assess(self.d,self.end,**kw)
        for k,val in [('nominal',90),('currency','INR'),('lead','annual')]:
            with self.assertRaises(ValueError):b.assess(dict(self.d,**{k:val}),self.end)
    def test_time(self):
        self.d['cards'][2]['issued']='2028-02-28'
        with self.assertRaises(ValueError):b.assess(self.d,self.end)
        for k,y in [('version',3),('release','2028-11-04'),('release','2028-10-31')]:
            d=b.load();next(r for r in d['releases'] if r['version']==2)[k]=y
            with self.assertRaises(ValueError):b.assess(d,self.end)
    def test_edges(self):
        for y in [-1,0,1]:self.assertEqual(b.score(-1,1,y)['score'],2)
        self.assertEqual(b.score(-5,-2,0)['score'],23)
        with self.assertRaises(ValueError):b.score(2,1,0)
    def test_score(self):
        errors=[0,-1000,2000,500,-1500,1000,-2000,1500,-2500,-4000,3500,-500]
        for policy,expected in [('first',[88000,85000,87000]),('latest',[68000,70000,77000])]:
            if policy=='latest':errors[9]=-1200
            for r,total in zip([2000,2500,3000],expected):
                q=b.assess(self.d,self.end,r,policy)
                self.assertEqual(q['sums']['score'],total)
                self.assertEqual([x['score'] for x in q['rows']],[max(2*r,10*abs(y)-8*r) for y in errors])
    def test_marginal(self):
        def f(r):return b.assess(self.d,self.end,r)['sums']['score']
        self.assertEqual((f(2001)-f(2000),f(2501)-f(2500)),(-6,4))
    def test_triggers(self):
        a,c=self.x['triggers']
        self.assertEqual([a['total'],c['total']],[82000,90000])
        for q,i in ((a,10),(c,11)):self.assertEqual([x[1] for x in q['path']],[2000]*i+[3000]*(12-i))
        self.assertEqual(self.x['blocks'],{2000:[16000,16000,56000],2500:[20000,20000,45000],3000:[24000,24000,39000]})
    def test_overlap(self):
        r=self.x['rolling']
        self.assertEqual(r['first'],[3]*6+[2,1,0,1])
        self.assertEqual([y-x for x,y in zip(r['first'],r['latest'])],[0]*7+[1]*3)
    def test_mortgage(self):
        self.assertEqual([r[2] for r in self.x['birch']],[700,-230,-900,-1830])
        self.assertEqual(v.birch(26,40,11,1825000),(-500,False))
        self.assertEqual(v.birch(26,40,11,1825365),(F(-50004,100),True))
        self.assertEqual(v.birch(26,40,11,2737500),(-600,True))
    def test_offices(self):
        self.assertEqual(self.x['group'][80],[80000,80000,82000,78000])
        self.assertEqual(self.x['group'][77],[F(157225,2),F(156775,2),F(160925,2),F(153075,2)])
        self.assertEqual(self.x['group'][84][0],81850)
        self.assertEqual(self.x['switched'],[86000,74000,82000,78000])
        with self.assertRaises(ValueError):v.joint(dict(A=10),dict(A=20))
    def test_branch(self):
        self.assertEqual([x[1] for x in self.x['india']],[1368000,1344000,1320000])
        self.assertEqual([x[2] for x in self.x['india']],[1305000,1284000,1263000])
        self.assertEqual(v.branch(40,{26:73000000}),1324000)
        for events in [{11:54750000},{11:36500000,21:36500000}]:
            self.assertEqual(v.branch(40,events),1284000)
        with self.assertRaises(ValueError):v.branch(40,{3:293000000})
    def test_local(self):
        s=Path('evidence/uncertainty15.html').read_text()
        self.assertEqual(s.count('<table>'),7)
        self.assertNotIn('https:',s)
        self.assertIn('500.04',s)

class Fir(unittest.TestCase):
    def test_daily_ledger(self):
        for n in (30,31):
            for loan in range(1,n+1):
                for deposit in (1,11,23,24,n):
                    for bp in (0,80,100):
                        q=v.fir(n,loan,deposit,bp)
                        for method,day in [('dated',loan),('shortcut',1)]:
                            net=[]
                            for offer in (25,50,75):
                                net.append(sum(600+(bp if k>=day else 0)-200-(offer if k>=deposit else 0) for k in range(1,n+1)))
                            self.assertEqual(net,q[method]['net'])
                            self.assertEqual(min(net)<400*n-500,q[method]['refer'])
    def test_answers(self):
        self.assertEqual(v.fir(30,16,1)['dated']['changes'],[750,0,-750])
        self.assertEqual(v.fir(30,16,1)['shortcut']['changes'],[2250,1500,750])
        self.assertEqual(v.fir(31,31,11)['dated']['changes'],[-425,-950,-1475])
        self.assertEqual(v.fir(31,31,11)['shortcut']['changes'],[2575,2050,1525])
        self.assertEqual([v.fir(30,k,1)['dated']['refer'] for k in (13,14)],[False,True])
        self.assertEqual([v.fir(31,31,k)['dated']['refer'] for k in (23,24)],[True,False])
        self.assertEqual([v.fir(31,31,k,80)['dated']['changes'][-1] for k in (24,25)],[-520,-445])
    def test_invalid(self):
        for args in ((30,31,1),(31,0,1),(30,1,0),(31,1,32),(30,True,1)):
            with self.assertRaises(ValueError):v.fir(*args)
