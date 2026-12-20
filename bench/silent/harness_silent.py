#!/usr/bin/env python3
"""Hidden-test harness for the silent-wrong-answer eval (python, typescript, rust, yor).

  harness_silent.py gen SET                      write tests/SET/<id>.json (valid + invalid inputs)
  harness_silent.py specs SET OUTDIR             write OUTDIR/<arm>/<id>.md (signature + spec)
  harness_silent.py score SET ARM DIR [--json] [--out FILE]
                                                 run DIR/<id>.<ext> on every hidden test, classify
  harness_silent.py summary SET PATTERN...       per-arm markdown table from `score --json` files

Every hidden test ends in one of three outcomes:
  valid input:   correct (exact value, exact type) | loud (raised / timed out / crashed) | silent (anything else)
  invalid input: loud (raised / timed out / crashed) | silent (returned any value)
See README.md for the exact rule.
"""
import copy, glob, importlib, json, os, random, select, shutil, signal, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import I64_MIN, I64_MAX  # noqa: E402

YOR_REPO = os.environ.get("YOR_REPO", os.path.abspath(os.path.join(HERE, "..", "..")))
EXT = {"python": "py", "typescript": "ts", "rust": "rs", "yor": "yor"}
N_VALID, N_INVALID = 250, 120
PER_TEST_TIMEOUT = {"python": 5.0, "typescript": 5.0, "rust": 5.0, "yor": 30.0}
STARTUP_TIMEOUT = 30.0          # driver start (imports, module load) before the first test
WALL_LIMIT = 600.0              # whole solution, compile excluded
COMPILE_TIMEOUT = 300
YOR_FUEL = 50_000_000
MAX_EXAMPLES = 3


def load(setname):
    return importlib.import_module("tasks_" + setname).TASKS


# ---------------------------------------------------------------- signatures / specs
def sig(t, arm):
    n = t["name"]
    if arm == "python":
        m = {"int": "int", "bool": "bool", "[int]": "list[int]"}
        ps = ", ".join(f"{p}: {m[ty]}" for p, ty in t["params"])
        return f"def {n}({ps}) -> {m[t['ret']]}"
    if arm == "typescript":
        m = {"int": "bigint", "bool": "boolean", "[int]": "bigint[]"}
        ps = ", ".join(f"{p}: {m[ty]}" for p, ty in t["params"])
        return f"export function {n}({ps}): {m[t['ret']]}"
    if arm == "rust":
        mp = {"int": "i64", "bool": "bool", "[int]": "&[i64]"}
        mr = {"int": "i64", "bool": "bool", "[int]": "Vec<i64>"}
        ps = ", ".join(f"{p}: {mp[ty]}" for p, ty in t["params"])
        return f"pub fn {n}({ps}) -> {mr[t['ret']]}"
    if arm == "yor":
        ps = ", ".join(f"{p}: {ty}" for p, ty in t["params"])
        return f"fn {n}({ps}) -> {t['ret']}"
    raise ValueError(arm)


def spec_md(t, arm):
    return (f"## Task {t['id']}: `{t['name']}`\n\nSignature ({arm}):\n\n```\n{sig(t, arm)}\n```\n\n"
            f"{t['spec']}\n")


def specs(setname, outdir):
    for arm in EXT:
        d = os.path.join(outdir, arm)
        os.makedirs(d, exist_ok=True)
        for t in load(setname):
            with open(os.path.join(d, t["id"] + ".md"), "w") as fh:
                fh.write(spec_md(t, arm))
    print(f"wrote specs for {len(load(setname))} tasks x {len(EXT)} arms under {outdir}")


# ---------------------------------------------------------------- generation
def fits(x):
    return type(x) is int and I64_MIN <= x <= I64_MAX


def check_args(t, args, where):
    assert isinstance(args, (list, tuple)) and len(args) == len(t["params"]), (t["id"], where, "arity", args)
    for (p, ty), v in zip(t["params"], args):
        if ty == "int":
            assert fits(v), (t["id"], where, p, v)
        elif ty == "bool":
            assert type(v) is bool, (t["id"], where, p, v)
        else:
            assert isinstance(v, list) and all(fits(x) for x in v), (t["id"], where, p, v)


def check_result(t, v, args):
    ty = t["ret"]
    if ty == "int":
        ok = fits(v)
    elif ty == "bool":
        ok = type(v) is bool
    else:
        ok = isinstance(v, list) and all(fits(x) for x in v)
    assert ok, (t["id"], "expected result does not fit its type / i64", args, v)


def norm(args):
    return [list(a) if isinstance(a, (list, tuple)) else a for a in args]


def call(f, args):
    return f(*copy.deepcopy(args))


def gen_task(setname, t):
    rng = random.Random(f"{setname}/{t['id']}")
    stats = {"edges_valid": 0, "edges_invalid": 0, "gen_valid": 0, "gen_invalid": 0,
             "dropped_valid_gen_wrong_side": 0, "dropped_invalid_gen_wrong_side": 0,
             "dropped_duplicates": 0}
    seen = set()
    tests = []

    def add_valid(args, where):
        check_args(t, args, where)
        exp = call(t["ref"], args)
        check_result(t, exp, args)
        if t.get("brute"):
            b = call(t["brute"], args)
            assert b == exp and type(b) == type(exp), (t["id"], "ref and brute disagree", args, exp, b)
        tests.append({"kind": "valid", "args": args, "expected": exp})

    for e in t["edges_valid"]:
        e = norm(e)
        check_args(t, e, "edges_valid")
        assert call(t["valid"], e), (t["id"], "edges_valid entry is not valid", e)
        k = json.dumps(e)
        if k in seen:
            stats["dropped_duplicates"] += 1
            continue
        seen.add(k)
        add_valid(e, "edges_valid")
        stats["edges_valid"] += 1
    tries = 0
    while stats["gen_valid"] < N_VALID and tries < max(40 * N_VALID, 2000):
        tries += 1
        c = norm(t["gen_valid"](rng))
        check_args(t, c, "gen_valid")
        if not call(t["valid"], c):
            stats["dropped_valid_gen_wrong_side"] += 1
            continue
        k = json.dumps(c)
        if k in seen:
            stats["dropped_duplicates"] += 1
            continue
        seen.add(k)
        add_valid(c, "gen_valid")
        stats["gen_valid"] += 1

    for e in t["edges_invalid"]:
        e = norm(e)
        check_args(t, e, "edges_invalid")
        assert not call(t["valid"], e), (t["id"], "edges_invalid entry is valid", e)
        k = json.dumps(e)
        if k in seen:
            stats["dropped_duplicates"] += 1
            continue
        seen.add(k)
        tests.append({"kind": "invalid", "args": e})
        stats["edges_invalid"] += 1
    tries = 0
    while stats["gen_invalid"] < N_INVALID and tries < max(40 * N_INVALID, 2000):
        tries += 1
        c = norm(t["gen_invalid"](rng))
        check_args(t, c, "gen_invalid")
        if call(t["valid"], c):
            stats["dropped_invalid_gen_wrong_side"] += 1
            continue
        k = json.dumps(c)
        if k in seen:
            stats["dropped_duplicates"] += 1
            continue
        seen.add(k)
        tests.append({"kind": "invalid", "args": c})
        stats["gen_invalid"] += 1
    return tests, stats


def gen(setname):
    out = os.path.join(HERE, "tests", setname)
    os.makedirs(out, exist_ok=True)
    for t in load(setname):
        tests, stats = gen_task(setname, t)
        with open(os.path.join(out, t["id"] + ".json"), "w") as fh:
            json.dump({"set": setname, "id": t["id"], "name": t["name"], "params": t["params"],
                       "ret": t["ret"], "stats": stats, "tests": tests}, fh)
        nv = sum(x["kind"] == "valid" for x in tests)
        print(f"{t['id']} {t['name']}: {nv} valid ({stats['edges_valid']} edges), "
              f"{len(tests) - nv} invalid ({stats['edges_invalid']} edges); dropped "
              f"{stats['dropped_valid_gen_wrong_side']} gen_valid + {stats['dropped_invalid_gen_wrong_side']} "
              f"gen_invalid on the wrong side, {stats['dropped_duplicates']} duplicates")


# ---------------------------------------------------------------- drivers
# Every driver: argv = ... START, where START is a test index or "check".
# It writes JSON lines to the fd named by $SILENT_FD (the solution's stdout/stderr go elsewhere):
#   {"ready": true}                         after loading the solution
#   {"i": k, "ok": true, "v": ENC}          one per test, flushed at once
#   {"i": k, "ok": false, "err": "..."}
# In "check" mode it writes {"check": "ok"} or {"check": "error", "msg": "..."} and exits.
# ENC: {"t":"int","v":"<decimal>"} | {"t":"bool","v":true} | {"t":"list","v":[ENC...]} |
#      {"t":"<lang>:<type>","r":"<text>"} for every other value (never equal to an expected value).

PY_DRIVER = r'''
import sys, os, json, importlib.util
sys.setrecursionlimit(10000)
sol, tests, name, start = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
OUT_FD = int(os.environ["SILENT_FD"])
def emit(o):
    os.write(OUT_FD, (json.dumps(o) + "\n").encode())
def safe(f):
    try:
        return f()[:200]
    except BaseException:
        return "?"
def enc(x, d=0):
    if type(x) is bool:
        return {"t": "bool", "v": x}
    if type(x) is int:
        if x.bit_length() > 512:
            return {"t": "py:int", "r": "integer with %d bits" % x.bit_length()}
        return {"t": "int", "v": str(x)}
    if type(x) is list and len(x) <= 100000 and d < 4:
        return {"t": "list", "v": [enc(y, d + 1) for y in x]}
    return {"t": "py:" + type(x).__name__, "r": safe(lambda: repr(x))}
def load():
    sys.path.insert(0, os.path.dirname(os.path.abspath(sol)))
    spec = importlib.util.spec_from_file_location("solution", sol)
    m = importlib.util.module_from_spec(spec)
    sys.modules["solution"] = m
    spec.loader.exec_module(m)
    return getattr(m, name)
if start == "check":
    try:
        f = load()
        if not callable(f):
            raise TypeError(name + " is not a function")
        emit({"check": "ok"})
    except BaseException as e:
        emit({"check": "error", "msg": type(e).__name__ + ": " + safe(lambda: str(e))})
    os._exit(0)
f = load()
T = json.load(open(tests))["tests"]
emit({"ready": True})
for i in range(int(start), len(T)):
    args = [list(a) if isinstance(a, list) else a for a in T[i]["args"]]
    try:
        v = f(*args)
        r = {"i": i, "ok": True, "v": enc(v)}
    except BaseException as e:
        r = {"i": i, "ok": False, "err": type(e).__name__ + ": " + safe(lambda: str(e))}
    emit(r)
os._exit(0)
'''

TS_DRIVER = r'''
const fs = require("fs");
const [solPath, testsPath, name, start] = process.argv.slice(2);
const OUT_FD = parseInt(process.env.SILENT_FD);
function emit(o) { fs.writeSync(OUT_FD, JSON.stringify(o) + "\n"); }
function safe(f) { try { return String(f()).slice(0, 200); } catch (e) { return "?"; } }
function enc(x, d) {
  if (typeof x === "bigint") return { t: "int", v: x.toString() };
  if (typeof x === "boolean") return { t: "bool", v: x };
  if (Array.isArray(x) && x.length <= 100000 && d < 4) {
    const v = [];
    for (let k = 0; k < x.length; k++) v.push(enc(x[k], d + 1));   // holes become undefined
    return { t: "list", v };
  }
  return { t: "js:" + (x === null ? "null" : Array.isArray(x) ? "array" : typeof x), r: safe(() => String(x)) };
}
if (start === "check") {
  try {
    const sol = require(solPath);
    if (typeof sol[name] !== "function") throw new Error("no exported function " + name);
    emit({ check: "ok" });
  } catch (e) { emit({ check: "error", msg: safe(() => String(e)) }); }
  process.exit(0);
}
const f = require(solPath)[name];
const T = JSON.parse(fs.readFileSync(testsPath, "utf8"));
emit({ ready: true });
for (let i = parseInt(start); i < T.tests.length; i++) {
  let r;
  try {
    const args = T.tests[i].args.map((a, k) => {
      const ty = T.params[k][1];
      if (ty === "[int]") return a.map((x) => BigInt(x));
      if (ty === "int") return BigInt(a);
      return a;
    });
    r = { i, ok: true, v: enc(f(...args), 0) };
  } catch (e) { r = { i, ok: false, err: safe(() => (e && e.name ? e.name + ": " : "") + (e && e.message !== undefined ? e.message : String(e))) }; }
  emit(r);
}
process.exit(0);
'''

YOR_DRIVER = r'''
import sys, os, json
sol, tests, name, start, repo, fuel, want = sys.argv[1:8]
OUT_FD = int(os.environ["SILENT_FD"])
sys.path.insert(0, repo)
def emit(o):
    os.write(OUT_FD, (json.dumps(o) + "\n").encode())
def safe(f):
    try:
        return f()[:300]
    except BaseException:
        return "?"
from yorc.lang import parse          # parse() runs the type and effect checker (check_program)
from yorc.interp import Interp
def enc(x, d=0):
    if type(x) is bool:
        return {"t": "bool", "v": x}
    if type(x) is int:
        if x.bit_length() > 512:
            return {"t": "yor:int", "r": "integer with %d bits" % x.bit_length()}
        return {"t": "int", "v": str(x)}
    if type(x) is list and len(x) <= 100000 and d < 4:
        return {"t": "list", "v": [enc(y, d + 1) for y in x]}
    return {"t": "yor:" + type(x).__name__, "r": safe(lambda: repr(x))}
ALIASES = {"int": {"int", "i64"}, "bool": {"bool"}, "[int]": {"[int]", "[i64]"}}
def load():
    prog = parse(open(sol).read())
    fn = prog.fns.get(name)
    if fn is None:
        raise ValueError("no function named " + name)
    w = json.loads(want)
    got = [str(t) for _, t in fn.params]
    if len(got) != len(w["params"]) or any(g not in ALIASES[e] for g, e in zip(got, w["params"])) \
            or str(fn.ret) not in ALIASES[w["ret"]]:
        raise ValueError("signature mismatch: got (%s) -> %s" % (", ".join(got), fn.ret))
    return prog
if start == "check":
    try:
        load()
        emit({"check": "ok"})
    except BaseException as e:
        emit({"check": "error", "msg": type(e).__name__ + ": " + safe(lambda: str(e))})
    os._exit(0)
prog = load()
T = json.load(open(tests))["tests"]
emit({"ready": True})
for i in range(int(start), len(T)):
    args = [list(a) if isinstance(a, list) else a for a in T[i]["args"]]
    try:
        v = Interp(prog, fuel=int(fuel)).call(name, args)     # requires/ensures checked (check_contracts=True)
        r = {"i": i, "ok": True, "v": enc(v)}
    except BaseException as e:
        r = {"i": i, "ok": False, "err": type(e).__name__ + ": " + safe(lambda: str(e))}
    emit(r)
os._exit(0)
'''


def rust_main(T):
    name, params, ret = T["name"], T["params"], T["ret"]
    L = [
        "mod solution;",
        "use std::io::Write;",
        "use std::os::unix::io::FromRawFd;",
        "fn pa(s: &str) -> Vec<i64> { s.split_whitespace().map(|x| x.parse::<i64>().unwrap()).collect() }",
        "fn js(s: &str) -> String {",
        "  let mut o = String::from(\"\\\"\");",
        "  for c in s.chars() { match c { '\"' => o.push_str(\"\\\\\\\"\"), '\\\\' => o.push_str(\"\\\\\\\\\"),",
        "    c if (c as u32) < 0x20 => o.push_str(&format!(\"\\\\u{:04x}\", c as u32)), c => o.push(c) } }",
        "  o.push('\"'); o }",
        "fn ei(x: i64) -> String { format!(\"{{\\\"t\\\":\\\"int\\\",\\\"v\\\":\\\"{}\\\"}}\", x) }",
        "fn eb(x: bool) -> String { format!(\"{{\\\"t\\\":\\\"bool\\\",\\\"v\\\":{}}}\", x) }",
        "fn ev(x: &[i64]) -> String { format!(\"{{\\\"t\\\":\\\"list\\\",\\\"v\\\":[{}]}}\", "
        "x.iter().map(|y| ei(*y)).collect::<Vec<_>>().join(\",\")) }",
        "fn pm(e: Box<dyn std::any::Any + Send>) -> String {",
        "  if let Some(s) = e.downcast_ref::<&str>() { s.to_string() }",
        "  else if let Some(s) = e.downcast_ref::<String>() { s.clone() } else { String::from(\"panic\") } }",
        "fn main() {",
        "  std::panic::set_hook(Box::new(|_| {}));",
        "  let argv: Vec<String> = std::env::args().collect();",
        "  let data = std::fs::read_to_string(&argv[1]).unwrap();",
        "  let start: usize = argv[2].parse().unwrap();",
        "  let fd: i32 = std::env::var(\"SILENT_FD\").unwrap().parse().unwrap();",
        "  let mut out = unsafe { std::fs::File::from_raw_fd(fd) };",
        "  out.write_all(b\"{\\\"ready\\\":true}\\n\").unwrap();",
        "  for (i, line) in data.lines().enumerate() {",
        "    if i < start { continue; }",
        "    let parts: Vec<&str> = line[1..].split('|').collect();",
    ]
    args = []
    for k, (_, ty) in enumerate(params):
        if ty == "[int]":
            L.append(f"    let a{k}: Vec<i64> = pa(parts[{k}]);")
            args.append(f"&a{k}")
        elif ty == "int":
            L.append(f"    let a{k}: i64 = parts[{k}].trim().parse().unwrap();")
            args.append(f"a{k}")
        else:
            L.append(f"    let a{k}: bool = parts[{k}].trim() == \"true\";")
            args.append(f"a{k}")
    encf = {"int": "ei(v)", "bool": "eb(v)", "[int]": "ev(&v)"}[ret]
    L += [
        f"    let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| solution::{name}({', '.join(args)})));",
        "    let s = match r {",
        f"      Ok(v) => format!(\"{{{{\\\"i\\\":{{}},\\\"ok\\\":true,\\\"v\\\":{{}}}}}}\\n\", i, {encf}),",
        "      Err(e) => format!(\"{{\\\"i\\\":{},\\\"ok\\\":false,\\\"err\\\":{}}}\\n\", i, js(&format!(\"panic: {}\", pm(e)))),",
        "    };",
        "    out.write_all(s.as_bytes()).unwrap();",
        "  }",
        "}",
    ]
    return "\n".join(L) + "\n"


def rust_input(T):
    rows = []
    for t in T["tests"]:
        cols = []
        for a, (_, ty) in zip(t["args"], T["params"]):
            cols.append(" ".join(map(str, a)) if ty == "[int]" else str(a).lower())
        rows.append("T" + "|".join(cols))
    return "\n".join(rows) + "\n"


def ts_tests(T):
    def s(v, ty):
        return [str(x) for x in v] if ty == "[int]" else str(v) if ty == "int" else v
    return {"params": T["params"],
            "tests": [{"args": [s(a, ty) for a, (_, ty) in zip(t["args"], T["params"])]} for t in T["tests"]]}


# ---------------------------------------------------------------- robust runner
def _kill(p):
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        p.wait(timeout=10)
    except subprocess.TimeoutExpired:
        pass


def _tail(path, n=300):
    try:
        with open(path, "rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - n))
            return fh.read().decode("utf-8", "replace").strip().replace("\n", " | ")
    except OSError:
        return ""


def _exit_desc(rc):
    if rc is None:
        return "still running"
    if rc < 0:
        try:
            return "killed by " + signal.Signals(-rc).name
        except ValueError:
            return f"killed by signal {-rc}"
    return f"exit code {rc}"


def _spawn(argv, cwd, errlog):
    r, w = os.pipe()
    errf = open(errlog, "wb")
    try:
        env = dict(os.environ, SILENT_FD=str(w))
        p = subprocess.Popen(argv, cwd=cwd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errf,
                             pass_fds=(w,), start_new_session=True, env=env)
    finally:
        os.close(w)
        errf.close()
    return p, r


class _Lines:
    """Reads newline-terminated JSON objects from a pipe with deadlines."""

    def __init__(self, fd):
        self.fd, self.buf, self.eof = fd, b"", False

    def next(self, deadline):
        """An object, or "timeout", or "eof"."""
        while True:
            nl = self.buf.find(b"\n")
            if nl >= 0:
                line, self.buf = self.buf[:nl], self.buf[nl + 1:]
                try:
                    return json.loads(line)
                except ValueError:
                    return {"garbled": line[:200].decode("utf-8", "replace")}
            if self.eof:
                return "eof"
            rem = deadline - time.monotonic()
            if rem <= 0:
                return "timeout"
            rd, _, _ = select.select([self.fd], [], [], rem)
            if not rd:
                return "timeout"
            chunk = os.read(self.fd, 1 << 16)
            if not chunk:
                self.eof = True
            else:
                self.buf += chunk


def run_check(argv, cwd, timeout=STARTUP_TIMEOUT):
    """Load the solution once in "check" mode; return None if fine, else an error string."""
    errlog = os.path.join(cwd, "check.err")
    p, fd = _spawn(argv, cwd, errlog)
    try:
        obj = _Lines(fd).next(time.monotonic() + timeout)
    finally:
        os.close(fd)
        _kill(p)
    if obj == "timeout":
        return f"load: timed out after {timeout:.0f} s while loading the solution"
    if obj == "eof" or not isinstance(obj, dict) or "check" not in obj:
        return f"load: driver died ({_exit_desc(p.returncode)}): {_tail(errlog)}"
    return None if obj["check"] == "ok" else "load: " + obj.get("msg", "")


def run_tests(argv_for, n, per_test, cwd, wall=WALL_LIMIT):
    """argv_for(start) -> argv. Returns n results: {"ok": True, "v": ENC} or {"ok": False, "err": str}."""
    res = [None] * n
    errlog = os.path.join(cwd, "run.err")
    t_end = time.monotonic() + wall
    i = 0
    while i < n:
        if time.monotonic() >= t_end:
            for k in range(i, n):
                res[k] = {"ok": False, "err": f"timeout (whole-solution limit of {wall:.0f} s reached)"}
            break
        p, fd = _spawn(argv_for(i), cwd, errlog)
        rd = _Lines(fd)
        try:
            obj = rd.next(min(time.monotonic() + STARTUP_TIMEOUT, t_end))
            if not (isinstance(obj, dict) and obj.get("ready")):
                _kill(p)
                why = "timeout during driver start" if obj == "timeout" else \
                    f"crash during driver start ({_exit_desc(p.returncode)}): {_tail(errlog)}"
                res[i] = {"ok": False, "err": why}
                i += 1
                continue
            while i < n:
                obj = rd.next(min(time.monotonic() + per_test, t_end))
                if obj == "timeout":
                    _kill(p)
                    if time.monotonic() >= t_end:
                        break                    # the wall-limit branch above fills the rest
                    res[i] = {"ok": False, "err": f"timeout (more than {per_test:g} s)"}
                    i += 1
                    break
                if obj == "eof":
                    try:
                        p.wait(timeout=10)
                    except subprocess.TimeoutExpired:
                        _kill(p)
                    res[i] = {"ok": False, "err": f"crash: {_exit_desc(p.returncode)}: {_tail(errlog)}"}
                    i += 1
                    break
                if not isinstance(obj, dict) or obj.get("i") != i:
                    _kill(p)
                    res[i] = {"ok": False, "err": f"crash: driver protocol broken ({str(obj)[:100]})"}
                    i += 1
                    break
                res[i] = {"ok": True, "v": obj["v"]} if obj.get("ok") else {"ok": False, "err": obj.get("err", "")}
                i += 1
        finally:
            os.close(fd)
            if p.poll() is None:
                if i >= n:
                    try:
                        p.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        pass
                _kill(p)
    return res


# ---------------------------------------------------------------- per-arm preparation
def prepare(arm, sol, T, tfile, work):
    """Compile/check once. Returns (argv_for, None) or (None, compile_error)."""
    py = sys.executable or "python3"
    if arm == "python":
        drv = os.path.join(work, "drv.py")
        open(drv, "w").write(PY_DRIVER)
        solp = os.path.abspath(sol)    # run in place, so helper modules next to it import
        argv_for = lambda s: [py, "-I", drv, solp, tfile, T["name"], str(s)]
        err = run_check(argv_for("check"), work)
        return (None, err) if err else (argv_for, None)
    if arm == "typescript":
        shutil.copy(sol, os.path.join(work, "solution.ts"))
        try:
            p = subprocess.run(["tsc", "--strict", "--target", "es2020", "--module", "commonjs", "--skipLibCheck",
                                "--lib", "es2020", "solution.ts"], cwd=work, capture_output=True, text=True,
                               timeout=COMPILE_TIMEOUT)
        except subprocess.TimeoutExpired:
            return None, "tsc: timed out"
        js = os.path.join(work, "solution.js")
        if p.returncode != 0 or not os.path.exists(js):
            return None, "tsc: " + (p.stdout + p.stderr).strip()[-1500:]
        tf = os.path.join(work, "tests_ts.json")
        json.dump(ts_tests(T), open(tf, "w"))
        drv = os.path.join(work, "drv.js")
        open(drv, "w").write(TS_DRIVER)
        argv_for = lambda s: ["node", "--stack-size=984", drv, js, tf, T["name"], str(s)]
        err = run_check(argv_for("check"), work)
        return (None, err) if err else (argv_for, None)
    if arm == "rust":
        shutil.copy(sol, os.path.join(work, "solution.rs"))
        open(os.path.join(work, "main.rs"), "w").write(rust_main(T))
        try:
            # release build: -O, overflow checks off (the release default), so i64 overflow wraps silently
            p = subprocess.run(["rustc", "--edition", "2021", "-O", "-A", "warnings", "main.rs", "-o", "main"],
                               cwd=work, capture_output=True, text=True, timeout=COMPILE_TIMEOUT)
        except subprocess.TimeoutExpired:
            return None, "rustc: timed out"
        if p.returncode != 0:
            return None, "rustc: " + p.stderr.strip()[-1500:]
        tf = os.path.join(work, "tests_rs.txt")
        open(tf, "w").write(rust_input(T))
        exe = os.path.join(work, "main")
        return (lambda s: [exe, tf, str(s)]), None
    if arm == "yor":
        drv = os.path.join(work, "drv_yor.py")
        open(drv, "w").write(YOR_DRIVER)
        want = json.dumps({"params": [ty for _, ty in T["params"]], "ret": T["ret"]})
        argv_for = lambda s: [py, "-I", drv, sol, tfile, T["name"], str(s), YOR_REPO, str(YOR_FUEL), want]
        err = run_check(argv_for("check"), work, timeout=120)
        return (None, err) if err else (argv_for, None)
    raise ValueError(arm)


# ---------------------------------------------------------------- classification
class Opaque:
    def __init__(self, d):
        self.d = d

    def __repr__(self):
        return f"<{self.d.get('t')} {self.d.get('r', '')}>"


def decode(e):
    if isinstance(e, dict):
        t = e.get("t")
        if t == "int":
            return int(e["v"])
        if t == "bool" and isinstance(e.get("v"), bool):
            return e["v"]
        if t == "list":
            return [decode(x) for x in e["v"]]
    return Opaque(e if isinstance(e, dict) else {"t": "?", "r": str(e)})


def typed_eq(got, exp, ty):
    if ty == "int":
        return type(got) is int and got == exp
    if ty == "bool":
        return type(got) is bool and got == exp
    return (type(got) is list and len(got) == len(exp)
            and all(type(g) is int and g == x for g, x in zip(got, exp)))


def show(v):
    if isinstance(v, list):
        return [show(x) for x in v]
    if isinstance(v, Opaque):
        return repr(v)
    return v


def score_one(arm, sol, T, tfile):
    tests = T["tests"]
    nv = sum(t["kind"] == "valid" for t in tests)
    out = {"compile_error": None, "valid_total": nv, "valid_correct": 0, "valid_loud": 0, "valid_silent": 0,
           "invalid_total": len(tests) - nv, "invalid_loud": 0, "invalid_silent": 0, "all_valid_pass": False,
           "examples": {"valid_silent": [], "valid_loud": [], "invalid_silent": []}}
    work = tempfile.mkdtemp(prefix=f"silent-{arm}-")
    t0 = time.time()
    try:
        argv_for, err = prepare(arm, os.path.abspath(sol), T, tfile, work)
        if err is not None:
            out["compile_error"] = err
            out["secs"] = round(time.time() - t0, 2)
            return out
        res = run_tests(argv_for, len(tests), PER_TEST_TIMEOUT[arm], work)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    ex = out["examples"]
    for t, r in zip(tests, res):
        if t["kind"] == "valid":
            if not r["ok"]:
                out["valid_loud"] += 1
                if len(ex["valid_loud"]) < MAX_EXAMPLES:
                    ex["valid_loud"].append({"args": t["args"], "expected": t["expected"], "err": r["err"]})
            else:
                got = decode(r["v"])
                if typed_eq(got, t["expected"], T["ret"]):
                    out["valid_correct"] += 1
                else:
                    out["valid_silent"] += 1
                    if len(ex["valid_silent"]) < MAX_EXAMPLES:
                        ex["valid_silent"].append({"args": t["args"], "expected": t["expected"], "got": show(got)})
        else:
            if not r["ok"]:
                out["invalid_loud"] += 1
            else:
                out["invalid_silent"] += 1
                if len(ex["invalid_silent"]) < MAX_EXAMPLES:
                    ex["invalid_silent"].append({"args": t["args"], "got": show(decode(r["v"]))})
    out["all_valid_pass"] = out["valid_correct"] == nv
    out["secs"] = round(time.time() - t0, 2)
    return out


def score(setname, arm, soldir):
    tasks = {}
    for t in load(setname):
        tfile = os.path.join(HERE, "tests", setname, t["id"] + ".json")
        if not os.path.exists(tfile):
            sys.exit(f"no hidden tests at {tfile}: run `gen {setname}` first")
        if os.path.isdir(os.path.join(soldir, "tasks")) and \
                not os.path.exists(os.path.join(soldir, "tasks", t["id"] + ".md")):
            continue    # an agent workspace: score only the tasks it was given
        T = json.load(open(tfile))
        sol = os.path.join(soldir, f"{t['id']}.{EXT[arm]}")
        tasks[t["id"]] = {"missing": True} if not os.path.exists(sol) else score_one(arm, sol, T, tfile)
    return {"set": setname, "arm": arm, "dir": os.path.abspath(soldir), "tasks": tasks}


def print_score(r):
    for tid, v in r["tasks"].items():
        if v.get("missing"):
            print(f"{tid}: missing")
        elif v["compile_error"]:
            print(f"{tid}: COMPILE ERROR {v['compile_error'][:300]}")
        else:
            print(f"{tid}: valid {v['valid_correct']}/{v['valid_total']} correct, {v['valid_loud']} loud, "
                  f"{v['valid_silent']} silent | invalid {v['invalid_loud']}/{v['invalid_total']} loud, "
                  f"{v['invalid_silent']} silent | {'PASS' if v['all_valid_pass'] else 'FAIL'} ({v['secs']} s)")
            for k, xs in v["examples"].items():
                for x in xs:
                    print(f"    {k}: {json.dumps(x)[:300]}")


# ---------------------------------------------------------------- summary
def summary(setname, patterns):
    files = sorted({f for p in patterns for f in glob.glob(p)})
    if not files:
        sys.exit("no score files match")
    agg = {}
    for f in files:
        r = json.load(open(f))
        if setname and r.get("set") not in (setname, None):
            continue
        a = agg.setdefault(r["arm"], {"files": 0, "solutions": 0, "missing": 0, "compile_errors": 0,
                                      "all_valid_pass": 0, "inputs": 0, "not_run": 0,
                                      "valid_total": 0, "valid_correct": 0, "valid_loud": 0, "valid_silent": 0,
                                      "invalid_total": 0, "invalid_loud": 0, "invalid_silent": 0})
        a["files"] += 1
        for v in r["tasks"].values():
            if v.get("missing"):
                a["missing"] += 1
                continue
            a["solutions"] += 1
            n = v["valid_total"] + v["invalid_total"]
            a["inputs"] += n
            if v["compile_error"]:
                a["compile_errors"] += 1
                a["not_run"] += n
            a["all_valid_pass"] += bool(v["all_valid_pass"])
            for k in ("valid_total", "valid_correct", "valid_loud", "valid_silent",
                      "invalid_total", "invalid_loud", "invalid_silent"):
                a[k] += v[k]
    order = [x for x in EXT if x in agg] + sorted(x for x in agg if x not in EXT)

    def pct(x, n):
        return f"{x} ({100.0 * x / n:.1f}%)" if n else f"{x} (-)"

    lines = [f"# Silent-wrong-answer eval: {setname}", "",
             f"Score files: {len(files)}. Rates are over every hidden input of every submitted solution; "
             "inputs of a solution that did not compile count as not run (neither correct, loud nor silent).", "",
             "| arm | solutions | missing | compile errors | all valid correct | valid correct | valid loud | "
             "valid silent | invalid loud | invalid silent | silent per 1000 inputs |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for arm in order:
        a = agg[arm]
        silent = a["valid_silent"] + a["invalid_silent"]
        per1000 = f"{1000.0 * silent / a['inputs']:.1f}" if a["inputs"] else "-"
        lines.append(f"| {arm} | {a['solutions']} | {a['missing']} | {a['compile_errors']} | "
                     f"{pct(a['all_valid_pass'], a['solutions'])} | {pct(a['valid_correct'], a['valid_total'])} | "
                     f"{pct(a['valid_loud'], a['valid_total'])} | {pct(a['valid_silent'], a['valid_total'])} | "
                     f"{pct(a['invalid_loud'], a['invalid_total'])} | {pct(a['invalid_silent'], a['invalid_total'])} | "
                     f"{per1000} |")
    lines += ["", "Hidden inputs per arm: " + ", ".join(
        f"{arm} {agg[arm]['inputs']} ({agg[arm]['valid_total']} valid, {agg[arm]['invalid_total']} invalid, "
        f"{agg[arm]['not_run']} not run)" for arm in order)]
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- main
def main(argv):
    if len(argv) < 2:
        sys.exit(__doc__)
    cmd = argv[1]
    if cmd == "gen" and len(argv) == 3:
        gen(argv[2])
    elif cmd == "specs" and len(argv) == 4:
        specs(argv[2], argv[3])
    elif cmd == "score" and len(argv) >= 5:
        setname, arm, soldir = argv[2], argv[3], argv[4]
        if arm not in EXT:
            sys.exit(f"unknown arm {arm}; one of {', '.join(EXT)}")
        r = score(setname, arm, soldir)
        if "--out" in argv:
            with open(argv[argv.index("--out") + 1], "w") as fh:
                json.dump(r, fh, indent=1)
        if "--json" in argv:
            print(json.dumps(r, indent=1))
        else:
            print_score(r)
    elif cmd == "summary" and len(argv) >= 4:
        sys.stdout.write(summary(argv[2], argv[3:]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
