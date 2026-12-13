import unittest,json
from pathlib import Path
from fractions import Fraction as F
import trial16 as t
class Selection(unittest.TestCase):
    def setUp(self):self.r=t.fixture()
    def test_source(self):
        self.assertEqual(self.r,json.loads(Path('fixtures/harbour16.json').read_text()))
    def test_quay(self):
        q=t.quay()
        self.assertEqual([len(v) for v in q.values()],[0,0,*range(1,11),10,11,12,12])
        self.assertEqual([sum(r['error'] for r in v) for v in q.values()][-5:],[-6000,-6000,-6500,-3000,-3000])
        self.assertEqual(q['2029-01-05'][-1]['target'],'2028-12')
    def test_separate_oracle(self):
        # Independently reconstruct plan, outcomes and labels by direct month arithmetic.
        def base(j):return 40000+200*j+[400,0,1200,-800][j%4]
        def y(j):return base(j)+[0,-600,0,600,0,1200,-300,-900,300][j%9]+1800*(31<=j<=49)-1200*(50<=j<=60)+600*(61<=j)
        def plan(j,h):return base(j)+(h-1)*(600*(j%2)-300)
        def mid(vals):
            s=sorted(vals);m=len(s)
            return F(s[m//2]+s[(m-1)//2],2)
        fs=t.predict(self.r)
        self.assertEqual(len(fs),96)
        for f in fs:
            target,h=f['t'],f['h']
            cut=target-h
            ids=[j for j in range(1,cut) if j not in [29,43,49,56,67] or j<=cut-3]
            self.assertEqual(ids,f['train'])
            self.assertEqual(y(ids[-1]),f['carry'])
            for k,a in [('short',ids[-3:]),('long',ids)]:
                self.assertEqual(plan(target,h)+mid([y(j)-plan(j,h) for j in a]),f[k])
    def test_release(self):
        old=t.freeze(self.r)[1];self.r[28]['release']=30
        self.assertEqual([b['t'] for a,b in zip(old,t.freeze(self.r)[1]) if a!=b],[31,32,33,34])
    def test_future(self):
        old=t.predict(self.r);self.r[48]['y']+=99999
        self.assertEqual([f for f in old if f['cut']<52],[f for f in t.predict(self.r) if f['cut']<52])
    def test_hole(self):
        self.r[29]['y']+=600
        f=t.predict(self.r)[7]
        self.assertEqual(f['train'][-3:],[27,28,30])
        self.assertEqual(f['short'],46800)
    def test_plan(self):
        self.r[24]['plans'][0]['amount']+=100
        f=t.predict(self.r)[0]
        self.assertEqual([f[k] for k in t.MODELS],[45000,45100,45700])
    def test_bad_data(self):
        for field,value in [('release',1),('t',2),('y',False),('plans',[])]:
            r=t.fixture();r[0][field]=value
            with self.assertRaises(ValueError):t.freeze(r)
        self.r[0]['plans'][0]['issued']=1
        with self.assertRaises(ValueError):t.freeze(self.r)
    def test_card(self):
        c=t.card(self.r)
        for field,answers in [('cost',[123600,115200,90300,112200,137850,135600]),('mae',[1237.5,1218.75,756.25,1375,1250,1137.5]),('below',[3,3,2,3,4,4])]:
            self.assertEqual([c[h][k][field] for h in ['1','3'] for k in t.MODELS],answers)
        self.assertEqual(t.metrics([-2000])['below'],0)
    def test_diagnostics(self):
        z=t.analyse(self.r);d=z['diagnostics']
        self.assertEqual([d['1'+k]['excess'] for k in t.MODELS],[3500,900,3200])
        self.assertEqual([d['1'+k]['movement'] for k in ('long','short')],[1500,13500])
        self.assertEqual([a['cost'] for a in d['1short']['blocks']],[18300,14700,44100,13200])
        self.assertEqual(z['separate'],[1,2,2,1,1,0]);self.assertEqual(z['merged'],[0]*6)
    def test_investigation(self):
        a=t.investigation()
        self.assertEqual([a[k]['scores']['distance_error'] for k in ('random','purged','rolling')],[5.125,6.375,5.375])
        self.assertEqual(sum(len(r['late']) for r in a['random']['rows']),28)
        self.assertEqual(sum(r['near'] in r['late'] for r in a['random']['rows']),6)
        for r in a['rolling']['rows']:
            self.assertFalse(r['late']);self.assertAlmostEqual(r['first'],11*r['revised'])
        self.assertAlmostEqual(a['rolling']['scores']['first'],10.42,4)
        self.assertAlmostEqual(a['rolling']['scores']['revised'],.9473,4)
    def test_transfer(self):
        for cap,x in [(0,20000),(2000,10000),(2400,8000),(3000,5000),(6000,0)]:
            self.assertEqual([r['points'] for r in t.group(cap)],[x,8000])
        with self.assertRaises(ValueError):t.group(-1)
    def test_india(self):
        self.assertEqual(t.branch(True)['points'],[128000,32000,18000])
        self.assertEqual(t.branch(False)['points'],[256000,0,56000])
        self.assertEqual(4*18000+56000,4*32000)
    def test_key(self):
        a=[-900,0,300,600,2100,-600];d=[2,3,4,5,8,7]
        self.assertEqual(t.exercise(a,d,21100,4),[[21000,100],[21300,800]])
        self.assertEqual(t.exercise(a,[2,3,4,5,7,7],21100,1),[[21150,50],[21600,500]])
        self.assertEqual(t.exercise([-300,600,900,300,-900,1200],d,21700,4),[[21600,100],[21900,800]])
