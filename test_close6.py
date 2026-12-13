from unittest import TestCase
from unittest.mock import patch
from itertools import product,permutations
from fractions import Fraction as F
import continuity as c, close6 as b

class Continuity(TestCase):
    def setUp(self):
        self.old=c.observations('C1')
    def ask(self,*args,**kw):return c.review(*args,old=self.old,**kw)['propose']
    def test_past(self):
        self.assertEqual([self.ask(events=[('P1',t)]) for t in ['08:54','08:55','09:07']],[None,None,'C2'])
    def test_common(self):
        for k in ['P1','D1','parallel-v1','zeroChange-v1','unknown']:
            r=c.review(events=[(k,'08:52')],old=self.old)
            self.assertIsNone(r['propose'])
            self.assertNotIn('£',r['notice'])
    def test_models(self):
        self.assertEqual(self.ask(events=[('M2','08:51')]),'C1')
        self.assertEqual(self.ask(events=[('M1','08:51')]),'C2')
    def test_no_substitution(self):
        self.assertIsNone(c.review('failed')['propose'])
        self.assertEqual(self.ask('stale'),'C1')
        self.assertIsNone(self.ask('correction'))
        for kw in [dict(chair=False),dict(approved=False),dict(role='operator'),dict(purpose='vote'),dict(issued='08:24'),dict(clock='08:56')]:
            self.assertIsNone(self.ask('stale',**kw))
    def test_mutation(self):
        links=c.dependencies()
        del links['C1']['P1']
        self.assertIsNone(self.ask('failed',links=links))
        self.old.pop('executive/chart')
        self.assertIsNone(self.ask('stale'))
    def test_balances(self):
        p,t=c.desk.inputs()
        p['snapshots']['2026-12-31']=101
        with patch.object(c.desk,'inputs',return_value=(p,t)):self.assertIsNone(self.ask())
    def test_grid(self):
        self.assertEqual([(i,j) for i,j in product(range(9),range(5)) if c.room(i,j)[3]],[(8,4)])
        self.assertEqual(c.room(F(36,5),4)[2:],[550000,False])
    def test_study(self):
        self.assertEqual([c.earnings(*a)[2] for a in [(100,80),(90,72),(90,80),(90,80,10)]],[600000,540000,500000,600000])
    def test_coverage(self):
        a,b2=c.read('C1'),c.read('C2')
        full=c.pairs(a,b2)
        self.assertEqual([x['change'] for x in full['rows'] if x['investigate']],[80000,-80000,96000,-96000])
        for i in range(8):
            bad=b2[:i]+b2[i+1:]
            self.assertFalse(c.pairs(a[:i]+a[i+1:],bad)['complete'])
            for row in bad:self.assertFalse(c.pairs(a,bad+[row])['complete'])
        b2[0]['currency']='EUR'
        self.assertEqual(len(c.pairs(a,b2)['outside']),1)
    def test_chain(self):
        rows=c.run()['late']
        for x,y in zip(rows,rows[1:]):self.assertEqual(c.desk.digest(x),y['previous'])
class Transfer(TestCase):
    def test_local(self):
        for i in range(41):self.assertEqual(b.domestic(i),F(-20000)+F((440+i)*1000,12))
        self.assertEqual(min(i for i in range(41) if b.domestic(i)>=18000),16)
    def test_group(self):
        self.assertEqual(b.group(90,80),[5940000,6614000,674000])
        self.assertEqual(b.group(80,80),[5920000,6584000,664000])
        self.assertEqual(b.group(0,0,80,85)[2],664000+2230000//20)
    def test_rupee(self):
        self.assertEqual(b.rupee(400),[-650000,100000,100000,1100000])
        for i in range(401):
            q=b.rupee(i)
            self.assertEqual(sum(q),5250000+F((800+i)*10000,12)-5600000)
            self.assertEqual(sum(q)>=500000,i>=220)
    def test_margins(self):
        for i in range(101):
            x,y=b.replace(i)
            self.assertEqual(y-x,-150000+7500*i)
        self.assertEqual(b.replace(20,50),[475000]*2)
        self.assertEqual(b.replace(20,50,True),[475000,325000])
    def test_roll(self):
        p=b.packet()
        for start in permutations(p['starts']):
            p['starts']=start
            r=b.roll(p)
            self.assertEqual([r['loans'],r['cash'],r['starts']],[95,10,28])
    def test_reject(self):
        for key,val in [('starts',[]),('links',[]),('payments',{}),('starts',b.packet()['starts']*2),('funding',[80,24])]:
            p=b.packet()
            p[key]=val
            with self.assertRaises(ValueError):b.roll(p)
    def test_collision(self):
        r=b.run()['fault']
        self.assertEqual(r['total'],95)
        self.assertEqual(set(r['exceptions']),{'A1','B0','E1'})

class Examination(TestCase):
    def test_exam(self):
        for loans,deposits,asset,cost,rise,months,x,y,delta in [
            (60,48,500,200,100,6,540000,600000,60000),
            (60,48,500,200,100,3,-210000,-300000,-90000),
            (80,60,600,300,75,9,1800000,1950000,150000),
            (80,60,600,300,75,3,-600000,-750000,-150000)]:
            paths=[sum(F(((asset+i*rise)*loans*(m<months)-(cost+i*50)*deposits)*100,12) for m in range(12)) for i in (0,1)]
            self.assertEqual(paths,[x,y])
            self.assertEqual(paths[1]-paths[0],delta)
    def test_sheets(self):
        old=c.observations('C1')
        self.assertEqual(c.review(events=[('M2','08:54'),('P1','08:56')],old=old)['propose'],'C1')
        self.assertIsNone(c.review(events=[('zeroChange-v1','08:55')],old=old)['propose'])
        self.assertIsNone(c.review(events=[('zeroChange-v1','08:56')],issued='08:24',old=old)['propose'])
