import random, json, sys, re
sys.setrecursionlimit(100000)
random.seed(int(sys.argv[1]) if len(sys.argv)>1 else 1)
KW={'define','lambda','if','let','begin'}
class E(Exception): pass
def ref(src):
    s=''.join(map(chr,src)); n=len(s)
    SEP=set(' \n;()'); OK=set('abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_')
    stack=[[]]; i=0
    while i<n:
        c=s[i]
        if c in ' \n': i+=1
        elif c==';':
            while i<n and s[i]!='\n': i+=1
        elif c=='(': stack.append([]); i+=1
        elif c==')':
            if len(stack)==1: return [-1,i]
            l=stack.pop(); stack[-1].append(('L',l)); i+=1
        else:
            j=i
            while j<n and s[j] not in SEP: j+=1
            tok=s[i:j]
            if re.fullmatch(r'-?[0-9]+',tok):
                v=int(tok)
                if abs(v)>10**12: return [-1,i]
                stack[-1].append(('I',v))
            elif all(ch in OK for ch in tok): stack[-1].append(('S',tok))
            else: return [-1,i]
            i=j
    if len(stack)>1: return [-1,n]
    out=[]; st={'calls':0}
    glob={b:('B',b) for b in ['+','-','*','/','mod','<','=','print']}
    LO,HI=-2**63,2**63-1
    def err(c): raise E(c)
    def isname(x): return x[0]=='S' and x[1] not in KW
    def params(l):
        if not all(isname(x) for x in l): err(6)
        names=[x[1] for x in l]
        if len(set(names))!=len(names): err(6)
        return names
    def look(sym,env):
        e=env
        while e is not None:
            if sym in e[0]: return e[0][sym]
            e=e[1]
        if sym in glob: return glob[sym]
        err(1)
    def td(x,y):
        q=abs(x)//abs(y); return -q if (x<0)!=(y<0) else q
    def chk(r):
        if r<LO or r>HI: err(5)
        return ('I',r)
    def ev(x,env,depth,top):
        k,v=x
        if k=='I': return x
        if k=='S':
            if v in KW: err(6)
            return look(v,env)
        if not v: err(6)
        h=v[0]
        if h[0]=='S' and h[1] in KW:
            kw=h[1]
            if kw=='define':
                if not top or len(v)!=3: err(6)
                a=v[1]
                if a[0]=='S':
                    if a[1] in KW: err(6)
                    val=ev(v[2],env,depth,False); glob[a[1]]=val; return val
                if a[0]=='L' and len(a[1])>=1 and isname(a[1][0]):
                    ps=params(a[1][1:]); glob[a[1][0][1]]=('F',ps,v[2],env); return None
                err(6)
            if kw=='lambda':
                if len(v)!=3 or v[1][0]!='L': err(6)
                return ('F',params(v[1][1]),v[2],env)
            if kw=='if':
                if len(v)!=4: err(6)
                c=ev(v[1],env,depth,False)
                if c[0]!='I': err(2)
                return ev(v[2] if c[1]!=0 else v[3],env,depth,False)
            if kw=='let':
                if len(v)!=3 or v[1][0]!='L': err(6)
                bs=v[1][1]
                for b in bs:
                    if b[0]!='L' or len(b[1])!=2: err(6)
                names=params([b[1][0] for b in bs])
                vals=[ev(b[1][1],env,depth,False) for b in bs]
                return ev(v[2],(dict(zip(names,vals)),env),depth,False)
            if len(v)<2: err(6)
            r=None
            for y in v[1:]: r=ev(y,env,depth,False)
            return r
        f=ev(h,env,depth,False)
        args=[ev(y,env,depth,False) for y in v[1:]]
        if f[0]=='I': err(2)
        if f[0]=='B':
            b=f[1]; na=len(args)
            ar={'+':[2],'-':[1,2],'*':[2],'/':[2],'mod':[2],'<':[2],'=':[2],'print':[1]}[b]
            if na not in ar: err(3)
            if any(a[0]!='I' for a in args): err(2)
            xs=[a[1] for a in args]
            if b=='print':
                if len(out)>=30: err(9)
                out.append(xs[0]); return args[0]
            if b=='-' and na==1: return chk(-xs[0])
            x,y=xs
            if b=='+': return chk(x+y)
            if b=='-': return chk(x-y)
            if b=='*': return chk(x*y)
            if b in ('/','mod') and y==0: err(4)
            if b=='/': return chk(td(x,y))
            if b=='mod': return ('I',x-y*td(x,y))
            if b=='<': return ('I',int(x<y))
            return ('I',int(x==y))
        _,ps,body,cenv=f
        if len(ps)!=len(args): err(3)
        if depth>=100: err(7)
        if st['calls']>=2000: err(8)
        st['calls']+=1
        return ev(body,(dict(zip(ps,args)),cenv),depth+1,False)
    try:
        for fm in stack[0]: ev(fm,None,0,True)
    except E as e:
        return [e.args[0]]+out
    return [0]+out
def V(): return random.choice(['x','y','z','n','f','g','a'])
def atom():
    c=random.random()
    if c<0.45: return str(random.choice([0,1,2,3,-1,5,10,-7,100,1000000000000,-1000000000000,999999999999]))
    if c<0.8: return V()
    return random.choice(['+','-','*','/','mod','<','=','print','if','zz'])
def ex(d):
    if d<=0 or random.random()<0.3: return atom()
    k=random.random()
    if k<0.12: return f"(if {ex(d-1)} {ex(d-1)} {ex(d-1)})"
    if k<0.22:
        bs=' '.join(f"({V()} {ex(d-1)})" for _ in range(random.randint(0,2)))
        return f"(let ({bs}) {ex(d-1)})"
    if k<0.32:
        ps=' '.join(random.sample(['x','y','z','n'],random.randint(0,2)))
        return f"(lambda ({ps}) {ex(d-1)})"
    if k<0.37: return "(begin "+' '.join(ex(d-1) for _ in range(random.randint(1,3)))+")"
    if k<0.42: return random.choice(["()","(if 1 2)","(lambda x x)","(let ((x)) 1)","(define x 1)","(lambda (x x) x)","(let ((x 1) (x 2)) x)","(begin)","(let x 1)","(lambda (1) 1)","(define)","(let ((if 1)) 2)"])
    if k<0.5: return f"((lambda ({' '.join(random.sample(['x','y'],random.randint(0,2)))}) {ex(d-1)}) {' '.join(ex(d-1) for _ in range(random.randint(0,2)))})"
    op=random.choice(['+','-','*','/','mod','<','=','print','f','g','+','-','*','print'])
    return f"({op} "+' '.join(ex(d-1) for _ in range(random.randint(0,3)))+")"
def prog():
    parts=[]
    for _ in range(random.randint(1,5)):
        c=random.random()
        if c<0.2: parts.append(f"(define (f {' '.join(random.sample(['x','y','n'],random.randint(0,2)))}) {ex(3)})")
        elif c<0.35: parts.append(f"(define g (lambda (x y) {ex(3)}))")
        elif c<0.5: parts.append(f"(define {V()} {ex(2)})")
        else: parts.append(f"(print {ex(3)})")
    return random.choice(['\n',' ','  ; c\n']).join(parts)
FIXED=["(print (+ 1 2))","(print (- 5)) (print (- 7 10)) (print (* -3 4))",
"(print (/ 7 2)) (print (/ -7 2)) (print (/ 7 -2)) (print (/ -7 -2)) (print (mod 7 2)) (print (mod -7 2)) (print (mod 7 -2)) (print (mod -7 -2)) (print (/ 0 -3))",
"(print 1) (print (/ 1 0)) (print 2)","(print (mod 1 0))",
"(define a (* 1000000 1000000000000)) (print (+ a (* 8 a))) (print (* 10 a))",
"(define t 1000000000000) (define m (- (* -9223372 t) 36854775808)) (print m) (print (mod m -1)) (print (/ m 1)) (print (- m))",
"(define t 1000000000000) (define m (- (* -9223372 t) 36854775808)) (print (/ m -1))",
"(define t 1000000000000) (define m (- (* -9223372 t) 36854775807)) (print (- m)) (print (- m 2))",
"(define (f n) (if (< n 1) 0 (+ 1 (f (- n 1))))) (print (f 99)) (print (f 100))",
"(define (f n) (if (< n 1) 0 (+ 1 (f (- n 1))))) (print (f 150))",
"(define (l n) (if (= n 0) 0 (l (- n 1))))"+" (l 99)"*20+" (print 7) (l 0) (print 8)",
"(define (p n) (if (= n 0) 0 (begin (print n) (p (- n 1))))) (p 35)",
"(define (mk x) (lambda (y) (+ x y))) (define a (mk 3)) (print (a 4)) (print ((mk 10) 5))",
"(define (f + x) (+ x x)) (print (f * 3))","(define (f) 5) (print (f)) (print (f 1))",
"(print ((lambda () 3)))","(print ((lambda (x) x) print))","(print (print 4))",
"(if + 1 2)","(1 2)","(1 (print 5))","(print x)","(print define)","()","(define x)","(begin (define x 1))",
"(let ((x 1) (y 2)) (print (+ x y)))","(let () (print 9))","(let ((x 1)) (let ((x 2) (y x)) (print (+ x y))))",
"(define x 5) (define (gx) x) (define x 6) (print (gx))","(define (f x) (g x)) (define (g x) (* x 2)) (print (f 21))",
"(lambda (x x) 1)","(define (f x x) 1)","(define (f f) f) (print (f 3))","(define (if) 1)","(define (f if) 1)",
"(print (- 1 2 3))","(print (+ 1))","(print)","(print 1 2)","(print (< 1 2)) (print (< 2 1)) (print (= 3 3)) (print (= 3 4))",
"(print 1000000000000) (print -1000000000000) (print -0) (print 007)","1000000000001","-1000000000001","(print 1))","(print (",
"abc ; comment (\n(print 3)","(a#b)","Abc","--1","(print -)","1-","(print x) )",")","(",""," \n ","; only comment",
"(print 1)(print 2)","(print(+ 1 2))","(print -5)","(print (- -5))","(define x 1) (set! x 2)","(print (mod -7 0))",
"(begin 1 (print 2) 3)","(print (begin 1 2))","(print (if 0 1 2)) (print (if -1 1 2)) (print (if (lambda () 1) 1 2))",
"(print (let ((f (lambda (x) (* x x)))) (f 12)))",
"(define (fact n) (if (< n 2) 1 (* n (fact (- n 1))))) (print (fact 20)) (print (fact 21))",
"(define (fib n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2))))) (print (fib 15)) (print (fib 16))",
"(define x 1) (print x) (define (x) 2) (print (x)) (print x)","(define print 3) (print 4)","(define + -) (print (+ 5 2))",
"(print (let ((a 1)) (lambda () a)))","(f)","(define f (lambda (n) (if n (f (- n 1)) 7))) (print (f 50))",
"(print 1 (print 2))","(define (h) (define y 1)) (h)","(define a 1 2)","(lambda () 1 2)","(if 1 2 3 4)","(let ((x 1)) )",
"(print ((if 1 + -) 4 3))","(let ((x 1) (y)) 2)","(let (x) 1)","(define 5 1)","(define (5) 1)","(define () 1)","x_y?!<>=",
"(print (mod 7 3)) (print (mod -7 3)) (print (/ -1 2)) (print (mod -1 2))"]
cases=[[ord(c) for c in p] for p in FIXED]
N=int(sys.argv[2]) if len(sys.argv)>2 else 500
while len(cases)<N:
    if random.random()<0.12:
        p=''.join(random.choice("()abcXyz019-+ ;\n#.\"'_?!<>=*/") for _ in range(random.randint(0,40)))
    else: p=prog()
    if len(p)<=300: cases.append([ord(c) for c in p])
for c in cases: print(json.dumps({"args":[c],"expect":ref(c)}))
