"""Python driver: driver_py.py SOL REQ START OUT. One JSON line per call to OUT (appended, flushed)."""
import sys, os, json, copy, time, importlib.util
sys.setrecursionlimit(20000)
sol, req, start, outp = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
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
    return {"t": "py:" + type(x).__name__, "r": safe(lambda: repr(x))[:200]}
sys.path.insert(0, os.path.dirname(os.path.abspath(sol)))
spec = importlib.util.spec_from_file_location("solution", sol)
m = importlib.util.module_from_spec(spec); sys.modules["solution"] = m
try:
    spec.loader.exec_module(m)
except BaseException as e:
    emit({"load": "error", "err": type(e).__name__ + ": " + safe(lambda: e)}); os._exit(0)
emit({"load": "ok"})
for i in range(start, len(R["calls"])):
    c = R["calls"][i]
    f = getattr(m, c["fn"], None)
    if not callable(f):
        emit({"i": i, "ok": False, "err": "missing function " + c["fn"]}); continue
    args = c["args"]
    if c.get("mode") == "time":
        best = None; ok = True
        for _ in range(3):
            a2 = copy.deepcopy(args)
            t0 = time.perf_counter_ns()
            try:
                for _ in range(c.get("reps", 1)):
                    f(*a2)
            except BaseException:
                ok = False; break
            dt = time.perf_counter_ns() - t0
            best = dt if best is None else min(best, dt)
        emit({"i": i, "ok": ok, "ns": best}); continue
    a2 = copy.deepcopy(args)
    try:
        v = f(*a2)
        emit({"i": i, "ok": True, "v": enc(v), "mut": a2 != args})
    except BaseException as e:
        emit({"i": i, "ok": False, "err": type(e).__name__ + ": " + safe(lambda: e), "mut": a2 != args})
sys.stdout.flush(); sys.stderr.flush(); os._exit(0)
