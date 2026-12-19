"""Convert cvc5 rewrite-rule definitions (define-rule / define-cond-rule) to the declare-rare-rule
form the proof checker reads. rules.rare was made with this, then cut to the rules yor's proofs use.
Usage: python3 rare2carcara.py cvc5/src/theory/{arith,booleans,builtin,uf}/rewrites > all.rare"""
import sys
def tok(s):
    out=[];i=0
    while i<len(s):
        c=s[i]
        if c==';':
            while i<len(s) and s[i]!='\n': i+=1
        elif c in '()': out.append(c); i+=1
        elif c.isspace(): i+=1
        else:
            j=i
            while j<len(s) and not s[j].isspace() and s[j] not in '();': j+=1
            out.append(s[i:j]); i=j
    return out
def parse(ts):
    st=[[]]
    for t in ts:
        if t=='(': st.append([])
        elif t==')': x=st.pop(); st[-1].append(x)
        else: st[-1].append(t)
    return st[0]
def show(x): return x if isinstance(x,str) else '('+' '.join(show(y) for y in x)+')'
n=0;skipped=[]
for path in sys.argv[1:]:
    for f in parse(tok(open(path).read())):
        if not isinstance(f,list) or not f: continue
        h=f[0]
        if h=='define-rule' and len(f)==5:
            _,name,ps,l,r=f; prem=None
        elif h=='define-cond-rule' and len(f)==6:
            _,name,ps,prem,l,r=f
        else:
            skipped.append(f[1] if len(f)>1 else h); continue
        if any(isinstance(z,list) and z and z[0]=='def' for z in f): skipped.append(name); continue
        args=' '.join(p[0] for p in ps)
        out=f"(declare-rare-rule {name} {show(ps)}\n"
        if prem is not None: out+=f"  :premises ({show(prem)})\n"
        out+=f"  :args ({args})\n  :conclusion (= {show(l)} {show(r)})\n)"
        print(out); n+=1
print(f"; converted {n}, skipped {len(skipped)}: {' '.join(skipped)}",file=sys.stderr)
