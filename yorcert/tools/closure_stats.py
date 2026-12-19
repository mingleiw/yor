"""How the separate checker closes the VCs of every example: by checked proof, by both solvers, or not.
Run from the repository root: python3 yorcert/tools/closure_stats.py"""
import sys, os, json, tempfile, time
sys.path.insert(0, os.getcwd()); sys.path.insert(0, os.getcwd()+'/yorcert')
import yorcert as Y
from yorc.certify import make
tot={"vcs":0,"proof":0,"solvers":0,"holey":0,"open":0}
rows=[]
for name in sorted(os.listdir('examples')):
    if not name.endswith('.yor'): continue
    text=open('examples/'+name).read()
    try: Y.all_vcs(text)
    except Y.Reject: continue
    d=tempfile.mkdtemp(); p=os.path.join(d,name); open(p,'w').write(text)
    t=time.time(); c=make(text,p); tm=time.time()-t
    cp=p+'.json'; json.dump(c,open(cp,'w'))
    t=time.time(); ok,res=Y.check(p,cp); tc=time.time()-t
    for fn,r in res['functions'].items():
        tot['vcs']+=r['vcs']; tot['proof']+=r['proof']; tot['solvers']+=r['solvers']; tot['holey']+=r['proof_holey']; tot['open']+=r['vcs']-r['proof']-r['solvers']
        rows.append(f"{name}:{fn} {r['vcs']} VCs: proof {r['proof']}, solvers {r['solvers']}, open {r['vcs']-r['proof']-r['solvers']}")
    rows.append(f"  [{name}: certificate {tm:.1f}s, check {tc:.1f}s, size {os.path.getsize(cp)//1024} KB]")
print("\n".join(rows)); print(tot)
