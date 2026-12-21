"""yor driver: driver_yor.py SOL REQ START OUT REPO FUEL. Runs functions in yor's interpreter, contracts checked."""
import sys, os, json, copy, time
sol, req, start, outp, repo, fuel = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5], int(sys.argv[6])
sys.path.insert(0, repo)
sys.setrecursionlimit(20000)
R = json.load(open(req))
out = open(outp, "a", buffering=1)
def emit(o):
    out.write(json.dumps(o) + "\n"); out.flush()
def safe(f):
    try:
        return str(f())[:2000]
    except BaseException:
        return "?"
def enc(x, d=0):
    if type(x) is bool: return {"t": "bool", "v": x}
    if type(x) is int: return {"t": "int", "v": str(x)} if x.bit_length() < 600 else {"t": "big"}
    if type(x) is list and d < 3: return {"t": "list", "v": [enc(y, d + 1) for y in x]}
    return {"t": "yor:" + type(x).__name__, "r": safe(lambda: repr(x))[:200]}
from yorc.lang import parse
from yorc.interp import Interp
LOCK = sys.argv[7] if len(sys.argv) > 7 else ""
try:
    try:
        from yorc.module import parse_file
        prog = parse_file(sol)
    except ImportError:
        prog = parse(open(sol).read())
    if LOCK:                       # the project's canonical rules lock (what CI would enforce)
        from yorc.rules import enforce
        enforce(prog, lock=json.load(open(LOCK)))
except BaseException as e:
    emit({"load": "error", "err": type(e).__name__ + ": " + safe(lambda: e)}); os._exit(0)
emit({"load": "ok"})
def run(name, args):
    it = Interp(prog, fuel=fuel)
    it.invariant_checks = "sparse"     # the same checks as `yor run` / `yor call`
    try:
        return it, it.call(name, [copy.deepcopy(a) for a in args]), None
    finally:
        for line in getattr(it, "out", []) or []:
            sys.stdout.write(str(line) + "\n")
        sys.stdout.flush()
for i in range(start, len(R["calls"])):
    c = R["calls"][i]
    if c["fn"] not in prog.fns:
        emit({"i": i, "ok": False, "err": "missing function " + c["fn"]}); continue
    args = c["args"]
    if c.get("mode") == "time":
        best = None; ok = True
        for _ in range(3):
            t0 = time.perf_counter_ns()
            try:
                for _ in range(c.get("reps", 1)):
                    run(c["fn"], args)
            except BaseException:
                ok = False; break
            dt = time.perf_counter_ns() - t0
            best = dt if best is None else min(best, dt)
        emit({"i": i, "ok": ok, "ns": best}); continue
    try:
        _, v, _ = run(c["fn"], args)
        emit({"i": i, "ok": True, "v": enc(v), "mut": False})
    except BaseException as e:
        emit({"i": i, "ok": False, "err": type(e).__name__ + ": " + safe(lambda: e), "mut": False})
sys.stdout.flush(); sys.stderr.flush(); os._exit(0)
