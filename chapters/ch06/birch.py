"""Exact amounts in GBP millions. Single R6 Tuesday. No persistent or concurrent commits."""
from datetime import datetime
from pathlib import Path
import json
from fractions import Fraction as Q
from itertools import permutations
import desk,close6

def fixture():
    return json.loads(Path('fixtures/birch.json').read_text())

def stamp(x):
    a=datetime.fromisoformat(x)
    if a.utcoffset() is None: raise ValueError('missing zone')
    return a

def select(rows,cut):
    seen={}
    for code,prev,ts,basis in rows:
        if stamp(ts)>stamp(cut):continue
        if code in seen or not code:raise ValueError('identity')
        seen[code]=(prev,stamp(ts),basis)
    parent=None
    for _ in range(len(seen)):
        choices=[k for k,v in seen.items() if v[0]==parent]
        if len(choices)!=1:raise ValueError('broken or disputed history')
        key=choices[0]
        if parent and seen[key][1]<seen[parent][1]:raise ValueError('premature successor')
        parent=key
    if not parent or seen[parent][2] not in ('opening','remaining','cancel'):
        raise ValueError('no usable letter')
    return parent,seen[parent][2]

def apply(p,s,q,basis):
    if any(type(x) not in (int,Q) for x in (p,s,q)):raise ValueError('exact inputs')
    if p<=0 or not 0<=s<=p or not 0<=q<=1:raise ValueError('range')
    if basis not in ('opening','remaining','cancel'):raise ValueError('basis')
    extra=0 if basis=='cancel' else q*(p if basis=='opening' else p-s)
    if s+extra>p:raise ValueError('overpayment')
    return p-s-extra,extra

def review(packet,closed,ledger,request='R6-T1'):
    if packet['effective']!='2026-06-02':raise ValueError('day')
    records={}
    audit=[]
    for envelope,k,v in packet['envelopes']:
        if k not in ('BS','BV') or type(v)!=str:raise ValueError('unrecognised')
        if k in records and records[k]!=Q(v):raise ValueError('conflicting copy')
        audit.append([envelope,k,v,'repeat' if k in records else 'first'])
        records[k]=Q(v)
    if closed is not True or len(records)!=2:return {'pending':True,'audit':audit}
    version,basis=select(packet['history'],packet['cut'])
    start=close6.roll(close6.packet())
    p=start['live']['B0']
    s,q=records['BS'],records['BV']
    final,extra=apply(p,s,q,basis)
    if any(x*100000000%1 for x in (p,s,extra)):raise ValueError('penny rule')
    if [s,extra]!=list(map(Q,packet['settlement'])):raise ValueError('receipt split')
    terms=[start,packet['cut'],packet['effective'],version,basis,str(s),str(q),str(extra)]
    key=desk.digest(terms)
    if request in ledger and ledger[request]['key']!=key:raise ValueError('request reused')
    live={**start['live'],'B0':final}
    cash=start['cash']+s+extra
    assert sum(live.values())+cash==105
    stored=ledger.setdefault(request,dict(key=key,terms=terms,live={k:str(v) for k,v in live.items() if v},
                                    cash=str(cash),loans=str(sum(live.values()))))
    return dict(pending=False,audit=audit,stored=stored)

def run():
    packet=fixture()
    seqs=sorted(set(tuple((k,v) for _,k,v in seq) for seq in permutations(packet['envelopes'])))
    runs=[]
    for seq in seqs:
        full=[[str(i),k,v] for i,(k,v) in enumerate(seq)]
        for stop in range(4):
            ledger={}
            first=review(dict(packet,envelopes=full[:stop]),stop==3,ledger)
            done=review(dict(packet,envelopes=full),True,ledger)
            assert len(ledger)==1 and done['stored']['live']['B0']=='18'
            runs.append(dict(stop=stop,first=first,done=done))
    failures={}
    for name,patch in [('split',dict(settlement=['6','3'])),('conflict',dict(envelopes=full+[['x','BS','4']])),
                       ('basis',dict(cut='2026-05-29T17:49Z')),('fraction',dict(envelopes=[['a','BS','3'],['b','BV','1/7']]))]:
        try:review(dict(packet,**patch),True,{})
        except ValueError as e:failures[name]=str(e)
    assert len(failures)==4
    checked=0
    for p in range(1,41):
        for s in range(p+1):
            for i in range(101):
                q=Q(i,100)
                rem=apply(p,s,q,'remaining')[0]
                assert rem==(1-q)*(p-s)
                if q*p<=p-s:
                    assert rem-apply(p,s,q,'opening')[0]==s*q
                else:
                    try:apply(p,s,q,'opening')
                    except ValueError:pass
                    else:raise AssertionError('accepted impossible')
                checked+=1
    out=dict(grid=checked,replays=runs,holds=failures)
    desk.save('birch.json',out)
    return out
if __name__=='__main__':print(run()['grid'])
