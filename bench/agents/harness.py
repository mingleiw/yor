#!/usr/bin/env python3
"""Hidden-test harness for the agent eval.

  harness.py gen SET                    write tests/SET/<id>.json from the references
  harness.py specs SET OUTDIR           write the public task specs (no tests, no reference)
  harness.py score SET ARM DIR [--json] score every <id>.<ext> solution in DIR
"""
import json, os, random, subprocess, sys, tempfile, importlib, time, shutil, re

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import I64_MIN, I64_MAX
from validators import V as VALID

YOR_REPO = os.environ.get("YOR_REPO", os.path.abspath(os.path.join(HERE, "..", "..")))
EXT = {"python": "py", "typescript": "ts", "rust": "rs", "yor": "yor"}
N_RANDOM = 300


def load(setname):
    mod = importlib.import_module("tasks_" + setname)
    return mod.TASKS


# ---------- signatures ----------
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


def spec_md(t, arm):
    return (f"## Task {t['id']}: `{t['name']}`\n\nSignature ({arm}):\n\n```\n{sig(t, arm)}\n```\n\n"
            f"{t['spec']}\n")


# ---------- generation ----------
def gen(setname):
    out = os.path.join(HERE, "tests", setname)
    os.makedirs(out, exist_ok=True)
    for t in load(setname):
        rng = random.Random(f"{setname}/{t['id']}")
        cases = [list(e) for e in t["edges"]]
        seen = set(json.dumps(c) for c in cases)
        tries = 0
        while len(cases) < len(t["edges"]) + N_RANDOM and tries < 20 * N_RANDOM:
            tries += 1
            c = t["gen"](rng)
            if t["id"] in VALID and not VALID[t["id"]](*c):
                continue  # outside the ranges the spec states
            k = json.dumps(c)
            if k in seen:
                continue
            seen.add(k)
            cases.append(c)
        tests = []
        for c in cases:
            for (pname, ty), v in zip(t["params"], c):
                vals = v if ty == "[int]" else [v] if ty == "int" else []
                for x in vals:
                    assert I64_MIN <= x <= I64_MAX, (t["id"], pname, x)
            exp = t["ref"](*[list(x) if isinstance(x, list) else x for x in c])
            if t["brute"]:
                assert t["brute"](*c) == exp, (t["id"], c)
            for x in (exp if isinstance(exp, list) else [exp] if not isinstance(exp, bool) else []):
                assert I64_MIN <= x <= I64_MAX, (t["id"], "result", x)
            tests.append({"args": c, "expected": exp})
        json.dump({"id": t["id"], "name": t["name"], "params": t["params"], "ret": t["ret"], "tests": tests},
                  open(os.path.join(out, t["id"] + ".json"), "w"))
        print(t["id"], len(tests), "tests")


# ---------- runners ----------
PY_DRIVER = r'''
import json, sys, importlib.util
spec = importlib.util.spec_from_file_location("sol", sys.argv[1])
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
T = json.load(open(sys.argv[2]))
f = getattr(m, T["name"])
out = []
for t in T["tests"]:
    try:
        v = f(*[list(a) if isinstance(a, list) else a for a in t["args"]])
        out.append({"ok": True, "v": v})
    except BaseException as e:
        out.append({"ok": False, "err": type(e).__name__ + ": " + str(e)[:200]})
print(json.dumps(out, default=str))
'''

TS_DRIVER = r'''
const fs = require("fs");
const sol = require(process.argv[2]);
const T = JSON.parse(fs.readFileSync(process.argv[3], "utf8"));
const f = sol[T.name];
const out = [];
for (const t of T.tests) {
  try {
    const args = t.args.map((a, i) => {
      const ty = T.params[i][1];
      if (ty === "[int]") return a.map((x) => BigInt(x));
      if (ty === "int") return BigInt(a);
      return a;
    });
    const v = f(...args);
    const conv = (x) => typeof x === "bigint" ? x.toString() : (typeof x === "number" ? "NUMBER:" + x : x);
    out.push({ ok: true, v: Array.isArray(v) ? v.map(conv) : conv(v) });
  } catch (e) { out.push({ ok: false, err: String(e).slice(0, 200) }); }
}
console.log(JSON.stringify(out));
'''


def ts_tests(T):
    # ints as strings so JSON keeps precision
    def s(v, ty):
        return [str(x) for x in v] if ty == "[int]" else str(v) if ty == "int" else v
    T2 = dict(T)
    T2["tests"] = [{"args": [s(a, ty) for a, (_, ty) in zip(t["args"], T["params"])]} for t in T["tests"]]
    return T2


def rust_main(T):
    lines = ["mod solution;", "use std::io::Read;", "fn pa(s: &str) -> Vec<i64> { s.split_whitespace().map(|x| x.parse().unwrap()).collect() }",
             "fn main() {", "  std::panic::set_hook(Box::new(|_| {}));",
             "  let mut inp = String::new(); std::io::stdin().read_to_string(&mut inp).unwrap();",
             "  for line in inp.lines() {", "    let parts: Vec<&str> = line.split('|').collect();"]
    args = []
    for i, (p, ty) in enumerate(T["params"]):
        if ty == "[int]":
            lines.append(f"    let a{i}: Vec<i64> = pa(parts[{i}]);")
            args.append(f"&a{i}")
        elif ty == "int":
            lines.append(f"    let a{i}: i64 = parts[{i}].trim().parse().unwrap();")
            args.append(f"a{i}")
        else:
            lines.append(f"    let a{i}: bool = parts[{i}].trim() == \"true\";")
            args.append(f"a{i}")
    lines.append(f"    let r = std::panic::catch_unwind(|| solution::{T['name']}({', '.join(args)}));")
    if T["ret"] == "[int]":
        fmt = 'v.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(" ")'
        lines.append(f'    match r {{ Ok(v) => println!("OK {{}}", {fmt}), Err(_) => println!("PANIC") }}')
    else:
        lines.append('    match r { Ok(v) => println!("OK {}", v), Err(_) => println!("PANIC") }')
    lines += ["  }", "}"]
    return "\n".join(lines)


def rust_input(T):
    rows = []
    for t in T["tests"]:
        cols = []
        for a, (_, ty) in zip(t["args"], T["params"]):
            cols.append(" ".join(map(str, a)) if ty == "[int]" else str(a).lower())
        rows.append("|".join(cols))
    return "\n".join(rows) + "\n"


YOR_DRIVER = r'''
import json, sys
sys.path.insert(0, sys.argv[3])
sys.setrecursionlimit(100000)
from yorc.lang import parse
from yorc.interp import Interp
src = open(sys.argv[1]).read()
T = json.load(open(sys.argv[2]))
out = []
try:
    prog = parse(src)
except BaseException as e:
    print(json.dumps({"compile_error": str(e)[:500]})); sys.exit(0)
for t in T["tests"]:
    try:
        v = Interp(prog, fuel=50_000_000).call(T["name"], [list(a) if isinstance(a, list) else a for a in t["args"]])
        out.append({"ok": True, "v": v})
    except BaseException as e:
        out.append({"ok": False, "err": type(e).__name__ + ": " + str(e)[:200]})
print(json.dumps(out))
'''


def run_arm(arm, sol, T, tfile, work):
    """Return (list of per-test results or None, error string)."""
    if arm == "python":
        d = os.path.join(work, "drv.py"); open(d, "w").write(PY_DRIVER)
        p = subprocess.run([sys.executable, "-I", d, sol, tfile], capture_output=True, text=True, timeout=30)
        if p.returncode != 0:
            return None, "crash: " + p.stderr[-500:]
        return json.loads(p.stdout.strip().splitlines()[-1]), ""
    if arm == "typescript":
        shutil.copy(sol, os.path.join(work, "solution.ts"))
        p = subprocess.run(["tsc", "--strict", "--target", "es2020", "--module", "commonjs", "--skipLibCheck",
                            "--lib", "es2020", "solution.ts"], cwd=work, capture_output=True, text=True, timeout=120)
        if p.returncode != 0 or not os.path.exists(os.path.join(work, "solution.js")):
            return None, "tsc: " + (p.stdout + p.stderr)[-800:]
        tf2 = os.path.join(work, "tests_ts.json"); json.dump(ts_tests(T), open(tf2, "w"))
        d = os.path.join(work, "drv.js"); open(d, "w").write(TS_DRIVER)
        p = subprocess.run(["node", d, os.path.join(work, "solution.js"), tf2], capture_output=True, text=True, timeout=30)
        if p.returncode != 0:
            return None, "crash: " + p.stderr[-500:]
        res = json.loads(p.stdout.strip().splitlines()[-1])
        for r in res:  # back to python values
            if r["ok"]:
                v = r["v"]
                cv = lambda x: int(x) if isinstance(x, str) and re.fullmatch(r"-?\d+", x) else x
                r["v"] = [cv(x) for x in v] if isinstance(v, list) else cv(v)
        return res, ""
    if arm == "rust":
        shutil.copy(sol, os.path.join(work, "solution.rs"))
        open(os.path.join(work, "main.rs"), "w").write(rust_main(T))
        p = subprocess.run(["rustc", "--edition", "2021", "-C", "opt-level=1", "-C", "overflow-checks=on",
                            "-A", "warnings", "main.rs", "-o", "main"], cwd=work, capture_output=True, text=True, timeout=180)
        if p.returncode != 0:
            return None, "rustc: " + p.stderr[-800:]
        p = subprocess.run([os.path.join(work, "main")], input=rust_input(T), capture_output=True, text=True, timeout=30)
        res = []
        for line in p.stdout.splitlines():
            if line.startswith("OK"):
                body = line[3:]
                if T["ret"] == "[int]":
                    res.append({"ok": True, "v": [int(x) for x in body.split()]})
                elif T["ret"] == "bool":
                    res.append({"ok": True, "v": body.strip() == "true"})
                else:
                    res.append({"ok": True, "v": int(body)})
            else:
                res.append({"ok": False, "err": "panic"})
        if len(res) != len(T["tests"]):
            return None, f"crash after {len(res)} tests: " + p.stderr[-300:]
        return res, ""
    if arm == "yor":
        d = os.path.join(work, "drv.py"); open(d, "w").write(YOR_DRIVER)
        p = subprocess.run([sys.executable, "-I", d, sol, tfile, YOR_REPO], capture_output=True, text=True, timeout=300)
        if p.returncode != 0:
            return None, "crash: " + p.stderr[-500:]
        r = json.loads(p.stdout.strip().splitlines()[-1])
        if isinstance(r, dict):
            return None, "parse: " + r["compile_error"]
        return r, ""


def score_one(setname, arm, sol, T):
    tfile = os.path.join(HERE, "tests", setname, T["id"] + ".json")
    work = tempfile.mkdtemp(prefix="score-")
    t0 = time.time()
    try:
        res, err = run_arm(arm, sol, T, tfile, work)
    except subprocess.TimeoutExpired:
        res, err = None, "timeout"
    finally:
        shutil.rmtree(work, ignore_errors=True)
    dt = time.time() - t0
    if res is None:
        return {"pass": False, "failed": len(T["tests"]), "total": len(T["tests"]), "error": err, "secs": dt}
    fails = []
    for t, r in zip(T["tests"], res):
        if not r["ok"] or r["v"] != t["expected"] or type(r["v"]) != type(t["expected"]):
            fails.append({"args": t["args"], "expected": t["expected"], "got": r.get("v"), "err": r.get("err")})
    return {"pass": not fails, "failed": len(fails), "total": len(T["tests"]), "first_fail": fails[:3], "secs": dt}


def score(setname, arm, soldir):
    out = {}
    for t in load(setname):
        T = json.load(open(os.path.join(HERE, "tests", setname, t["id"] + ".json")))
        sol = os.path.join(soldir, f"{t['id']}.{EXT[arm]}")
        if not os.path.exists(sol):
            out[t["id"]] = {"pass": False, "missing": True}
            continue
        out[t["id"]] = score_one(setname, arm, sol, T)
    return out


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "gen":
        gen(sys.argv[2])
    elif cmd == "specs":
        setname, outdir = sys.argv[2], sys.argv[3]
        for arm in EXT:
            d = os.path.join(outdir, arm)
            os.makedirs(d, exist_ok=True)
            for t in load(setname):
                open(os.path.join(d, t["id"] + ".md"), "w").write(spec_md(t, arm))
    elif cmd == "score":
        r = score(sys.argv[2], sys.argv[3], sys.argv[4])
        if "--json" in sys.argv:
            print(json.dumps(r))
        else:
            for k, v in r.items():
                print(k, "PASS" if v["pass"] else "FAIL", v.get("failed"), v.get("error", "")[:200] if v.get("error") else "")
            print("passed", sum(v["pass"] for v in r.values()), "/", len(r))
