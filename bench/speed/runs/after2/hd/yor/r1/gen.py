import random, json, base64, sys
from collections import OrderedDict
random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
MIN, MAX = -2**63, 2**63-1

def ev(s):
    toks=[]; i=0; n=len(s)
    while i<n:
        c=s[i]
        if c==' ': i+=1; continue
        if c in '0123456789':
            j=i
            while j<n and s[j] in '0123456789': j+=1
            toks.append(('n',int(s[i:j]))); i=j; continue
        if c in '+-*/%()': toks.append(('o',c)); i+=1; continue
        return [1,0]
    pos=[0]
    def peek(): return toks[pos[0]] if pos[0]<len(toks) else None
    def pexpr():
        node=pterm()
        while peek() in (('o','+'),('o','-')):
            op=peek()[1]; pos[0]+=1; node=(op,node,pterm())
        return node
    def pterm():
        node=pun()
        while peek() in (('o','*'),('o','/'),('o','%')):
            op=peek()[1]; pos[0]+=1; node=(op,node,pun())
        return node
    def pun():
        if peek()==('o','-'):
            pos[0]+=1; return ('neg',pun())
        return pprim()
    def pprim():
        t=peek()
        if t is None: raise SyntaxError
        if t[0]=='n': pos[0]+=1; return ('lit',t[1])
        if t==('o','('):
            pos[0]+=1; e=pexpr()
            if peek()!=('o',')'): raise SyntaxError
            pos[0]+=1; return e
        raise SyntaxError
    try:
        tree=pexpr()
        if pos[0]!=len(toks): raise SyntaxError
    except SyntaxError:
        return [1,0]
    class E(Exception): pass
    def chk(v):
        if v<MIN or v>MAX: raise E(3)
        return v
    def evn(t):
        if t[0]=='lit': return chk(t[1])
        if t[0]=='neg': return chk(-evn(t[1]))
        a=evn(t[1]); b=evn(t[2])
        if t[0]=='+': return chk(a+b)
        if t[0]=='-': return chk(a-b)
        if t[0]=='*': return chk(a*b)
        if b==0: raise E(2)
        if t[0]=='/': return chk(a//b)
        return chk(a%b)
    try: return [0,evn(tree)]
    except E as e: return [e.args[0],0]

NUMS=['0','1','2','3','7','10','00','007','9223372036854775807','9223372036854775808','4611686018427387904','3037000500','3037000499','99999999999999999999','2','5']
def sp(): return ' '*random.choice([0,0,0,1,2])
def gexp(d):
    r=random.random()
    if d>6 or r<0.35: return sp()+random.choice(NUMS+[str(random.randint(0,100))])+sp()
    if r<0.75: return gexp(d+1)+random.choice('+-*/%')+gexp(d+1)
    if r<0.88: return sp()+'-'+gexp(d+1)
    return sp()+'('+gexp(d+1)+')'+sp()
def mut(s):
    s=list(s); k=random.randint(1,3)
    for _ in range(k):
        r=random.random(); p=random.randint(0,len(s))
        if r<0.4 and s: del s[min(p,len(s)-1)]
        else: s.insert(p,random.choice('+-*/%() 0a9'))
    return ''.join(s)
fixed=["","  "," 1 ","-9223372036854775808","-9223372036854775807-1","(-9223372036854775807-1)/-1","(-9223372036854775807-1)%-1",
 "7/-2","7%-2","-7/2","-7%2","--3","2*-3","1/0","1%0","(1/0","1/0+99999999999999999999","99999999999999999999+1/0","1+","+1","()","( 1 )",
 "1 2","0/0","8-3-2","-2*3","2--3","1 -2","((((((((((((((((((((((((((((((1))))))))))))))))))))))))))))))","-"*100+"1","-"*101+"1","0"*119+"5",
 "9223372036854775807+1","9223372036854775807*1","-(-9223372036854775807-1)","3037000500*3037000500","12 3","1+(2","1)","(","-","1//2","1**2","1 % 0 * 99999999999999999999",
 "99999999999999999999 * (1 2)","1\t+2","5%-3","-5%3","-5/-3","100/7","0%5","0-0"]
with open('c_x03.jsonl','w') as f:
    cases=list(fixed)
    while len(cases)<900:
        s=gexp(0)
        if random.random()<0.3: s=mut(s)
        if len(s)<=120: cases.append(s)
    for s in cases:
        f.write(json.dumps({"args":[[ord(c) for c in s]],"expect":ev(s)})+"\n")

def b64ref(codes):
    s=bytes(codes)
    try: d=base64.b64decode(s, validate=True)
    except Exception: return [-1]
    if base64.b64encode(d)!=s: return [-1]
    return list(d)
AL=b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/'
with open('c_x05.jsonl','w') as f:
    cases=[b'',b'Zg==',b'Zh==',b'Zm8=',b'Zm9=',b'Zm9v',b'====',b'A===',b'AA==',b'AB==',b'AAA=',b'AAB=',b'Zg=A',b'Zg==Zg==',b'Zm9v\n',b'Zm9 ',b'////',b'++++',b'Zg',b'Zg=',b'Zm9vYmFy',b'Zm9vYg==',b'=Zg=',b'Z===']
    while len(cases)<900:
        d=bytes(random.randint(0,255) for _ in range(random.randint(0,30)))
        e=bytearray(base64.b64encode(d))
        r=random.random()
        if r<0.4 and e:
            p=random.randrange(len(e)); e[p]=random.choice(AL+b'=-_ \x00\x7f')
        elif r<0.55 and e:
            # perturb last data char
            q=len(e)-1
            while q>0 and e[q]==61: q-=1
            e[q]=AL[random.randrange(64)]
        elif r<0.65:
            e=bytearray(random.choice(AL+b'=') for _ in range(4*random.randint(0,10)))
        elif r<0.7 and e:
            del e[random.randrange(len(e))]
        if len(e)<=40: cases.append(bytes(e))
    for s in cases:
        f.write(json.dumps({"args":[list(s)],"expect":b64ref(s)})+"\n")

def bowl(r):
    frames=[]; i=0; n=len(r)
    if any(x<0 or x>10 for x in r): return -1
    for _ in range(9):
        if i>=n: return -1
        if r[i]==10: frames.append([10]); i+=1
        else:
            if i+1>=n: return -1
            if r[i]+r[i+1]>10: return -1
            frames.append([r[i],r[i+1]]); i+=2
    rest=r[i:]
    if len(rest)<2: return -1
    a,b=rest[0],rest[1]
    if a==10:
        if len(rest)!=3: return -1
        if b!=10 and b+rest[2]>10: return -1
    elif a+b==10:
        if len(rest)!=3: return -1
    else:
        if a+b>10 or len(rest)!=2: return -1
    flat=[x for fr in frames for x in fr]+rest
    sc=0; idx=0
    for fr in frames:
        sc+=sum(fr)
        if fr==[10]: sc+=flat[idx+1]+flat[idx+2]
        elif sum(fr)==10: sc+=flat[idx+2]
        idx+=len(fr)
    return sc+sum(rest)
def game():
    r=[]
    for _ in range(9):
        a=random.choice([10,10,10]+list(range(11)))
        if a==10: r.append(10)
        else:
            b=random.choice([10-a,10-a,random.randint(0,10-a)]); r+=[a,b]
    a=random.choice([10,10]+list(range(11)))
    if a==10:
        b=random.choice([10,10]+list(range(11)))
        c=random.randint(0,10) if b==10 else random.randint(0,10-b)
        r+=[a,b,c]
    else:
        b=random.choice([10-a,random.randint(0,10-a)])
        if a+b==10: r+=[a,b,random.randint(0,10)]
        else: r+=[a,b]
    return r
with open('c_x11.jsonl','w') as f:
    cases=[[10]*12,[0]*20,[5]*21,[10]*11,[10]*13,[],[0]*19,[0]*21,[9,1]*10+[10],[10]*9+[10,5,6],[10]*9+[10,5,5],[10]*9+[5,5,10],[10]*9+[10,10,10],[10]*9+[1,2,3],[10]*9+[0,10,10],[10]*9+[10,0,10],[10]*9+[10,10,0]]
    while len(cases)<900:
        g=game(); r=random.random()
        if r<0.5:
            k=random.randint(1,2)
            for _ in range(k):
                m=random.random(); p=random.randrange(len(g))
                if m<0.4: g[p]=random.randint(-1,11)
                elif m<0.6: del g[p]
                elif m<0.8: g.insert(p,random.randint(-1,11))
                else: g.append(random.randint(0,10))
        elif r<0.55:
            g=[random.randint(-1,11) for _ in range(random.randint(0,25))]
        if len(g)<=25: cases.append(g)
    for g in cases:
        f.write(json.dumps({"args":[g],"expect":bowl(g)})+"\n")

def lruref(cap,ops):
    c=OrderedDict(); out=[]
    for t in range(len(ops)//3):
        op,k,v=ops[3*t:3*t+3]
        if op==1:
            if k in c: c.move_to_end(k); out.append(c[k])
            else: out.append(-1)
        elif op==2:
            if cap==0: continue
            c[k]=v; c.move_to_end(k)
            if len(c)>cap: c.popitem(last=False)
    return out
with open('c_x14.jsonl','w') as f:
    for _ in range(700):
        cap=random.choice([0,1,1,2,3,random.randint(0,10)])
        pool=random.choice([[0,1,2],[0,1,2,3,4,5],[10**9,0,7],list(range(12))])
        ops=[]
        for _ in range(random.randint(0,30)):
            ops+=[random.choice([1,2,1,2,0,3,-1,1,2]),random.choice(pool),random.choice([-5,-1,0,1,10**9,random.randint(-5,100)])]
        f.write(json.dumps({"args":[cap,ops],"expect":lruref(cap,ops)})+"\n")
