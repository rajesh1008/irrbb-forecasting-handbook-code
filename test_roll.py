from fractions import Fraction as F
from unittest import TestCase
from datetime import date,timedelta
import roll,ladder,price

class Roll(TestCase):
    def setUp(self):
        self.p,self.r=roll.inputs()
        self.pay=[('M5','2028-03-31',5)]
    def test_event_conservation(self):
        a=roll.event(self.p,self.r,'before',[])
        b=roll.event(self.p,self.r,'paid',self.pay)
        self.assertEqual(a['wealth'],b['wealth'])
        self.assertEqual(b['wealth'],F(109250,1113)*F(105,100))
        self.assertEqual(a['loan']-b['loan'],5)
        self.assertEqual(b['loan'],105*F(99,106))
        self.assertEqual(b['loan']-105*F(330,371),F(495,106))
        self.assertEqual(roll.event(self.p,self.r,'paid',self.pay,600)['loan']-b['loan'],F(105,106))
    def test_delay(self):
        for n in (1,30,364):
            dt=(date(2028,3,31)+timedelta(days=n)).isoformat()
            for bp in (0,600):
                a=roll.event(self.p,dict(self.r,deferred=dt,delay_bp=bp),'deferred',[])
                self.assertEqual(a['claim']*(3650000+n*bp),5*3650000)
                self.assertEqual(a['cash'],0)
    def test_bad_packet(self):
        for state,rows in [('paid',[]),('paid',self.pay*2),('before',self.pay),('unknown',[]),('deferred',self.pay),('paid',[('M5','2028-04-01',5)]),('paid',[('M5','2028-03-31',6)])]:
            with self.assertRaises(ValueError):roll.event(self.p,self.r,state,rows)
        for change in [dict(as_of='2028-04-01'),dict(origin='2027-03-30'),dict(unit='EUR'),dict(deferred='2028-03-31'),dict(deferred='2029-03-31')]:
            with self.assertRaises(ValueError):roll.event(self.p,self.r|change,'deferred',[])
    def test_split(self):
        for i in range(101):
            first,last=roll.stream(100,500,i)
            self.assertEqual(first['close'],last['open'])
            self.assertEqual(first['repay']+last['repay'],100)
            self.assertEqual(first['interest']+last['interest'],F(200-i,20))
            d=price.factors([105,0],[6,106],[100,100])
            self.assertEqual(price.present([first['total'],last['total']],d),F(109250,1113)+i*(1-F(105,100)*F(99,106))*F(20,21))
    def test_amend(self):
        for i in range(1,101):
            for bp in (400,500,600,632,633):
                self.assertEqual(roll.amend(i,bp)*(10000+bp),(bp-500)*i-F(10000+bp,2))
        self.assertEqual(roll.amend(53,600),0)
        self.assertLess(roll.amend(40,632),0)
        self.assertGreater(roll.amend(40,633),0)
        for n in (0,101):
            with self.assertRaises(ValueError):roll.amend(n,500)
    def test_funded(self):
        for b in range(41):
            for bp in (600,700):
                v=roll.pair(self.p,self.r,40,b,bp)
                self.assertEqual(v['wealth'],43-b+(F(102*b,100)-39)*F(10000,10000+bp))
                self.assertLess(v['debt'],0)
        with self.assertRaises(ValueError):roll.pair(self.p,self.r,40,40,600,40)
    def test_placement(self):
        for n in range(44):
            a,b=[roll.pair(self.p,self.r,40,0,bp,n) for bp in (600,700)]
            self.assertEqual(a['wealth'],43-F(3900,106))
            self.assertEqual(b['wealth']>a['wealth'],n<=36)
            self.assertEqual(3+F(380,107),roll.pair(self.p,self.r,40,0,700)['wealth'])

class Ladder(TestCase):
    def test_bridge(self):
        p=ladder.load()
        for i in range(-100,1001,50):
            for j in range(-100,1001,50):
                terminal=40-40*F((10000+j)**2,10000*(10000+i))
                self.assertEqual(ladder.value(p,[i,j])['total'],2+terminal*F(10000,10000+j)**2)
    def test_four(self):
        p=ladder.load()
        v=ladder.compare(p)
        self.assertEqual(v['both']['change'],v['front']['change']+v['back']['change'])
        self.assertEqual([k for k,x in v.items() if not x['pass']],['back','twist'])
        rev=ladder.compare(dict(p,asset=[80,0]))
        for k in v:self.assertEqual(v[k]['change'],-rev[k]['change'])
        self.assertTrue(all(x['pass'] for x in rev.values()))
    def test_tasks(self):
        p=ladder.load()
        for a,b,g,fail in [([0,80],[30,50],-60,'twist'),([80,0],[50,30],-25,'front')]:
            self.assertEqual([k for k,v in ladder.compare(dict(p,asset=a,funding=b,floor_pence=g)).items() if not v['pass']],[fail])
    def test_invalid(self):
        p=ladder.load()
        for k in [dict(dates=p['dates'][::-1]),dict(funding=[-40,40]),dict(asset=[80]),dict(unit='USD')]:
            with self.assertRaises(ValueError):ladder.value(p|k,[500,500])
        with self.assertRaises(ValueError):ladder.value(p,[0,-10000])

import reset_value
class Projection(TestCase):
    def test_cancellation(self):
        p=ladder.load()
        for i in range(-100,1001,50):
            for j in range(-100,1001,50):
                p['rates_bp']['trial']=[i,j]
                v=reset_value.case(p,'trial','reset')
                self.assertEqual(v['total'],2+F(400000,10000+i)-40*F(10000,10000+j)**2)
                self.assertEqual(v['change'],-ladder.compare(p)['trial']['change'])
    def test_signed_terms(self):
        p=ladder.load()
        for key in p['rates_bp']:
            q=reset_value.case(p,key,'fixed')
            self.assertEqual((q['coupon'],q['interaction']),(4,0))
            self.assertEqual(q['passes'],key not in ['back','twist'])
            r=reset_value.case(p,key,'reset')
            self.assertTrue(r['passes'])
            self.assertEqual(r['price'],q['change'])
    def test_gap(self):
        p=ladder.load()
        for i in range(301):
            q=reset_value.case(p,'twist','reset',i)
            self.assertEqual(q['passes'],i<=217)
        with self.assertRaises(ValueError):reset_value.case(p,'twist','fixed',10)
        with self.assertRaises(ValueError):reset_value.case(p,'twist','pending')

import transfer_price as sale
class Sale(TestCase):
    def test_quotes(self):
        for m in range(12):
            for rate in (-100,0,500,600,900):
                q=sale.settle(m,F(199,2),'excluding','per100',rate)
                self.assertEqual(q['cash'],F(398,5)+F(m,3))
                self.assertEqual(q['fair']*(120000+rate*(12-m)),84*120000)
                self.assertEqual(q,sale.settle(m,q['cash'],'including','GBP',rate))
                self.assertEqual(sale.settle(m,q['minimum_per100'],'excluding','per100',rate)['excess'],0)
    def test_flip(self):
        self.assertTrue(sale.settle(6,F(199,2),'excluding','per100')['covers'])
        self.assertFalse(sale.settle(7,F(199,2),'excluding','per100')['covers'])
        self.assertFalse(sale.settle(6,F(199,2),'including','per100')['covers'])
    def test_incomplete(self):
        for m,k,u in [(12,'including','GBP'),(6,'unknown','GBP'),(6,'excluding','')]:
            with self.assertRaises(ValueError):sale.settle(m,100,k,u)
