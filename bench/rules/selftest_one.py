"""selftest_one.py SET PID: score the reference implementations and planted breaks of one program."""
import sys, os, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harness_rules as H
setname, pid = sys.argv[1], sys.argv[2]
prog = H.load(setname)[pid]
for arm, code in prog.get("impl", {}).items():
    if len(sys.argv) > 3 and arm not in sys.argv[3:]: continue
    d = tempfile.mkdtemp(prefix="st-"); open(os.path.join(d, "solution." + H.EXT[arm]), "w").write(code)
    H.print_score(H.score(setname, pid, arm, d))
for arm, code in prog.get("breakers", {}).items():
    if len(sys.argv) > 3 and "breakers" not in sys.argv[3:]: continue
    for j, c in enumerate(code):
        d = tempfile.mkdtemp(prefix="st-"); open(os.path.join(d, "solution." + H.EXT[arm]), "w").write(c)
        print("BREAKER", j, end=" "); H.print_score(H.score(setname, pid, arm, d))
