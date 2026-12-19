"""Differential check: mutate the example sources, then compare yorc's verifier with the separate
checker on every proved function of every variant: same verdict, same number of obligations.
Run from the repository root: python3 yorcert/tools/differential.py"""
import sys, os, re, random
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.getcwd()+'/yorcert')
import yorcert as Y
from yorc.lang import parse
from yorc.verify import FnVerifier
random.seed(1)
SWAPS=[("<=","<"),("<",">="),(">=",">"),(">","<="),("==","!="),("+","-"),("-","+"),("*","+"),("&&","||"),(" 0"," 1"),(" 1"," 2"),(" 2"," 1")]
agree=dis=skip=0; bad=[]
for name in sorted(os.listdir('examples')):
    if not name.endswith('.yor'): continue
    text=open('examples/'+name).read()
    cands=[]
    for a,b in SWAPS:
        for m in re.finditer(re.escape(a), text):
            # skip comments
            ls=text.rfind('\n',0,m.start()); line=text[ls+1:m.start()]
            if '//' in line: continue
            cands.append(text[:m.start()]+b+text[m.end():])
    random.shuffle(cands)
    for mt in cands[:25]:
        try: prog=parse(mt)
        except Exception: skip+=1; continue
        try: vcs=Y.all_vcs(mt)
        except Y.Reject as ex: skip+=1; continue
        for fn,vs in vcs.items():
            try: obs=FnVerifier(prog,prog.fns[fn],5000).run()
            except Exception: skip+=1; continue
            st={o.status for o in obs}
            if 'unknown' in st: skip+=1; continue
            theirs= st=={'proved'} or not obs
            ans=[Y.z3_answer(v['smt'],5000) for v in vs]
            if 'unknown' in ans or 'error' in ans: skip+=1; continue
            mine=all(a=='unsat' for a in ans)
            if theirs==mine and len(obs)==len(vs): agree+=1
            else: dis+=1; bad.append((name,fn,theirs,mine,len(obs),len(vs)))
print("agree",agree,"disagree",dis,"skipped",skip); print(bad[:20])
