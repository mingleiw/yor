import random
from s05 import insert_interval
from s06 import ledger
from s07 import distinct_midpoint
from s08 import mod_pow
MIN, MAX = -2**63, 2**63-1

def norm_from_set(S):
    out=[]
    for x in sorted(S):
        if out and out[-1]+1==x: out[-1]=x
        else: out+= [x,x]
    return out

def test_s05_examples():
    assert insert_interval([],3,5)==[3,5]
    assert insert_interval([1,3],4,6)==[1,6]
    assert insert_interval([1,3],5,6)==[1,3,5,6]
    assert insert_interval([1,2,6,7,10,11],3,9)==[1,11]
    assert insert_interval([1,2,6,7,10,11],4,4)==[1,2,4,4,6,7,10,11]
    assert insert_interval([MIN,MIN+1, MAX-1,MAX], MIN+2, MAX-2)==[MIN,MAX]
    assert insert_interval([MIN,MIN+1], MAX, MAX)==[MIN,MIN+1,MAX,MAX]
    assert insert_interval([MAX,MAX], MIN, MIN)==[MIN,MIN,MAX,MAX]
    assert insert_interval([0,0], MIN, MAX)==[MIN,MAX]

def test_s05_random():
    rnd=random.Random(1)
    for _ in range(20000):
        S=set(x for x in range(30) if rnd.random()<0.4)
        iv=norm_from_set(S)
        a=rnd.randrange(-2,32); b=rnd.randrange(a,33)
        exp=norm_from_set(S|set(range(a,b+1)))
        assert insert_interval(list(iv),a,b)==exp,(iv,a,b)

def ref_ledger(n,cap,ops):
    bal=[0]*n; fr=[False]*n; rej=0
    for i in range(0,len(ops),3):
        op,x,y=ops[i:i+3]
        ok=False
        if op==1 and not fr[x] and bal[x]+y<=cap: bal[x]+=y; ok=True
        elif op==2 and not fr[x] and bal[x]>=y: bal[x]-=y; ok=True
        elif op==3:
            amt=bal[x]//2
            if x!=y and not fr[x] and not fr[y] and amt!=0 and bal[y]+amt<=cap:
                bal[x]-=amt; bal[y]+=amt; ok=True
        elif op==4 and not fr[x]: fr[x]=True; ok=True
        if not ok: rej+=1
    return bal+[rej]

def test_s06():
    assert ledger(1,MAX,[1,0,MAX,1,0,1])==[MAX,1]
    assert ledger(2,10,[1,0,7,3,0,1,3,0,1,3,1,1])==[2,5,1]
    assert ledger(1,0,[1,0,1,2,0,1,3,0,0,4,0,0,4,0,0])==[0,4]
    rnd=random.Random(2)
    for _ in range(5000):
        n=rnd.randint(1,4); cap=rnd.choice([0,5,20,MAX])
        ops=[]
        for _ in range(rnd.randint(0,30)):
            op=rnd.randint(1,4); x=rnd.randrange(n)
            y = rnd.choice([1,2,3,7,MAX]) if op in (1,2) else (rnd.randrange(n) if op==3 else 0)
            ops+=[op,x,y]
        assert ledger(n,cap,ops)==ref_ledger(n,cap,ops)

def test_s07():
    assert distinct_midpoint([5,1,5,3],0)==2
    assert distinct_midpoint([5,1,5,3],1)==4
    assert distinct_midpoint([-4,-1],0)==-3
    assert distinct_midpoint([MAX,MIN,MIN],0)==-1
    assert distinct_midpoint([MAX,MAX-1],0)==MAX-1
    assert distinct_midpoint([MIN,MIN+1],0)==MIN

def test_s08():
    assert mod_pow(-2,1,5)==3
    assert mod_pow(0,0,7)==1
    assert mod_pow(0,0,1)==0
    assert mod_pow(5,3,1)==0
    assert mod_pow(MIN,1,2**62)==0
    assert mod_pow(MIN,MAX,2**62)==0
    rnd=random.Random(3)
    for _ in range(5000):
        b=rnd.randint(MIN,MAX); e=rnd.choice([0,1,2,3,rnd.randint(0,MAX)]); m=rnd.randint(1,2**62)
        assert mod_pow(b,e,m)==pow(b,e,m)
    for b in range(-6,7):
        for e in range(0,8):
            for m in range(1,9):
                assert mod_pow(b,e,m)==(b**e)%m
