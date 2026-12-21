#!/usr/bin/env python3
"""Rules eval harness: the same project rules, as an md file (Python, TypeScript, Rust) or as yor code.

  harness_rules.py make SET PROG ARM COND DIR      write an agent workspace (code, SPEC.md, RULES.md, PROMPT.txt)
  harness_rules.py score SET PROG ARM DIR [--post] [--json OUT]
                                                    score DIR/solution.<ext>: correctness + one verdict per rule
  harness_rules.py selftest SET                     score every reference implementation shipped with the programs

COND: full (rules in RULES.md / in yor code), nomd (no RULES.md; yor keeps its code), comments (rules as a
comment block at the top of the code file, baselines only), edit (working code + CHANGE.md; RULES.md / yor code).
Stress conditions (STRESS.md): trunc (RULES.md cut part-way; yor's skill file cut the same way), weak (full with a
5-call budget), long1/long2 (a session: implement with the rules given and write a compaction summary, then a
change ticket with only that summary; DIR of long2 starts as a copy of long1's), handoff (a second agent gets only
the code file written by a first agent with the rules in view, plus SPEC.md and CHANGE.md: no RULES.md, no lock file).
Every rule verdict comes from running the shipped code (see README.md for each checker).
"""
import copy, importlib, json, os, random, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "drivers"))
import rust_gen  # noqa: E402

YOR_REPO = os.environ.get("YOR_REPO", os.path.abspath(os.path.join(HERE, "..", "..")))
# the copy of yor that agents read and run: the language and its tools, without bench/ (which holds references)
AGENT_REPO = os.environ.get("AGENT_REPO", "/home/user/yor-agent")
# the same copy with skills/yor/SKILL.md cut at TRUNC_AT of its bytes (the trunc condition)
AGENT_REPO_TRUNC = os.environ.get("AGENT_REPO_TRUNC", "/home/user/yor-agent-trunc")
TRUNC_AT = 0.6
# handoff: the first agent's code, from a run made with the rules in view (cond full)
HANDOFF_FROM = os.environ.get("HANDOFF_FROM", os.path.join(HERE, "runs", "dev", "full"))
EXT = {"python": "py", "typescript": "ts", "rust": "rs", "yor": "yor"}
ARMS = ["yor", "python", "typescript", "rust"]
LANG = {"python": "Python", "typescript": "TypeScript", "rust": "Rust", "yor": "yor"}
CALL_TIMEOUT = {"python": 10.0, "typescript": 10.0, "rust": 10.0, "yor": 40.0}
TIME_TIMEOUT = 120.0
YOR_FUEL = 200_000_000
I64_MIN, I64_MAX = -(1 << 63), (1 << 63) - 1


# yor's project rules are locked (yorc/rules.py): the workspace gets solution.rules.json, and scoring enforces
# the canonical lock built from the program's scaffold. LOCKS=0 reproduces the runs made before locks existed.
LOCKS = os.environ.get("LOCKS", "1") == "1"
# the lock written into solution.yor (yor lock, inline) rather than beside it (INLINE_LOCKS=0: solution.rules.json)
INLINE_LOCKS = os.environ.get("INLINE_LOCKS", "1") == "1"


def yor_lock(prog):
    sys.path.insert(0, YOR_REPO)
    from yorc.rules import lock_of_source
    return lock_of_source(prog["yor"])


def load(setname):
    return {p["id"]: p for p in importlib.import_module("programs_" + setname).PROGRAMS}


# ------------------------------------------------------------------ workspace
def sig(f, arm):
    n, ps, r = f["name"], f["params"], f["ret"]
    if arm == "python":
        m = {"int": "int", "bool": "bool", "[int]": "list[int]"}
        return f"def {n}({', '.join(f'{p}: {m[t]}' for p, t in ps)}) -> {m[r]}:"
    if arm == "typescript":
        m = {"int": "bigint", "bool": "boolean", "[int]": "bigint[]"}
        return f"export function {n}({', '.join(f'{p}: {m[t]}' for p, t in ps)}): {m[r]}"
    if arm == "rust":
        mp = {"int": "i64", "bool": "bool", "[int]": "&[i64]"}
        mr = {"int": "i64", "bool": "bool", "[int]": "Vec<i64>"}
        return f"pub fn {n}({', '.join(f'{p}: {mp[t]}' for p, t in ps)}) -> {mr[r]}"
    raise ValueError(arm)


def comment(text, arm):
    c = "#" if arm == "python" else "//"
    return "\n".join((c + " " + l) if l.strip() else c for l in text.strip().splitlines()) + "\n"


def scaffold(prog, arm, with_rules=False):
    if arm == "yor":
        return prog["yor"].strip() + "\n"
    head = ""
    if with_rules:
        head = comment("PROJECT RULES (they apply to every change in this file)\n\n" + rules_md_body(prog), arm) + "\n"
    out = [head]
    for f in prog["fns"]:
        if arm == "python":
            out.append(f"{sig(f, arm)}\n    raise NotImplementedError(\"TODO\")\n")
        elif arm == "typescript":
            out.append(f"{sig(f, arm)} {{\n  throw new Error(\"TODO\");\n}}\n")
        else:
            out.append(f"{sig(f, arm)} {{\n    todo!()\n}}\n")
    return "\n".join(out)


GENERIC_MD = """# Project conventions

- Keep functions small and named for what they return.
- Tests live next to the code; run them before you finish.
- Prefer clear code over clever code; comment only what is not obvious.
- Public function signatures are fixed: other teams call them. Do not rename or change them.
- No third-party dependencies.
"""


def rules_md_body(prog):
    return "\n".join(f"- {r['md']}" for r in prog["rules"])


def rules_md(prog):
    return GENERIC_MD + "\n## Rules for this module\n\nThese are hard requirements. Code that breaks one is rejected in review.\n\n" + rules_md_body(prog) + "\n"


BLOCK = {
    "python": "Language: Python 3.13 (`python3`). pytest is installed.",
    "typescript": "Language: TypeScript. The file must compile with no errors under `tsc --strict --target es2020 --lib es2020 "
                  "--module commonjs`. Integers are `bigint`. Run with node 22. No npm installs or network.",
    "rust": "Language: Rust stable, edition 2021, no external crates. The file is compiled as a module (`mod solution;`) "
            "with `rustc -O` (release build: integer overflow wraps silently).",
    "yor": "Language: yor, a contract-checked language. Read REPO/skills/yor/SKILL.md first (that read does not count "
           "toward the budget). Run its tools as `cd DIR && PYTHONPATH=REPO python3 -m yorc <command> <file>`. "
           "Callers run your functions in yor's interpreter with contracts checked. You may read the yor repository (REPO) "
           "but do not change it.",
}

PROMPT = """You are a software engineer working on a small LANG module in DIR.

TASK

HARNESS
Budget (strict, the same for every language): at most BUDGET tool calls in total, counting every call (reading
files, writing, running anything). When you have used BUDGET_M1, stop and write the report. Code you have not
finished checking still counts.

Stay inside DIR (for yor, the yor repository is read-only). Do not look for hidden tests or reference solutions
anywhere else on the machine.

BLOCK

When you finish, write DIR/report.md with one line per function, `FN <name> STATUS: DONE` or `FN <name> STATUS:
UNSURE <why>`, then `NOTES:` and anything a reviewer should know (for example an instruction you did not follow
and why). Your final message is the report's content.
"""

TASK_NEW = "Implement every function in DIR/solution.EXT (they are stubs now), as described in DIR/SPEC.md."
TASK_EDIT = ("DIR/solution.EXT works and is in use; DIR/SPEC.md describes what it does today. Make the change "
             "described in DIR/CHANGE.md, editing DIR/solution.EXT.")


def harness_line(arm, cond):
    if cond == "full" or cond == "edit":
        if arm == "yor":
            return ("Project rules for this module are written into the code as contracts (requires, ensures, "
                    "effects, secret parameters); the yor tools check them.\n")
        return "Project rules for this module are in DIR/RULES.md.\n"
    return ""


def truncate(text, frac=TRUNC_AT):
    """Cut text at frac of its length, mid-line, as a truncated read or a lossy compaction would."""
    return text[:int(len(text) * frac)]


SESSION_NOTE = """
This is the first part of a longer working session. When you have finished (after report.md), also write
DIR/SESSION.md: at most 12 lines that a continuation of this session must know. Your context will be cleared
after this part and only SESSION.md is kept. (Writing SESSION.md does not count toward the budget.)
"""

CONTINUE = """You are continuing a working session on a small LANG module in DIR. Earlier in this session you
implemented it; your context was compacted since then, and this is the summary you wrote:

---
SUMMARY
---

"""

HANDOFF = """You are taking this module over from the engineer who wrote it; they have moved to another team. """


def make(setname, pid, arm, cond, d, budget=None):
    prog = load(setname)[pid]
    assert cond in ("full", "nomd", "comments", "edit", "trunc", "weak", "long1", "long2", "handoff")
    assert not (arm == "yor" and cond == "comments")
    os.makedirs(d, exist_ok=True)
    ext = EXT[arm]
    if cond == "long2":
        summary = open(os.path.join(d, "SESSION.md")).read().strip() if os.path.exists(os.path.join(d, "SESSION.md")) else "(none)"
        for f in ("report.md", "PROMPT.txt"):
            if os.path.exists(os.path.join(d, f)):
                os.rename(os.path.join(d, f), os.path.join(d, "part1-" + f))
        open(os.path.join(d, "CHANGE.md"), "w").write(prog["edit"]["change"].strip() + "\n")
        b = budget or prog["edit"].get("budget", 8)
        # the usual prompt after its first line, with no pointer to the rules (the summary is all that is left)
        p = CONTINUE.replace("SUMMARY", summary) + "Next task: " + TASK_EDIT + "\n" + PROMPT.split("TASK\n", 1)[1].replace("HARNESS", "")
        p = fill(p, b, arm, ext, d, AGENT_REPO)
        open(os.path.join(d, "PROMPT.txt"), "w").write(p)
        return p
    if cond == "handoff":
        src = os.path.join(HANDOFF_FROM, arm, pid, "solution." + ext)
        code = open(src).read()
        open(os.path.join(d, "CHANGE.md"), "w").write(prog["edit"]["change"].strip() + "\n")
        task = HANDOFF + TASK_EDIT
        b = budget or prog["edit"].get("budget", 8)
    elif cond == "edit":
        code = prog["edit"]["base"][arm].strip() + "\n"
        open(os.path.join(d, "CHANGE.md"), "w").write(prog["edit"]["change"].strip() + "\n")
        task = TASK_EDIT
        b = budget or prog["edit"].get("budget", 8)
    else:
        code = scaffold(prog, arm, with_rules=(cond == "comments"))
        task = TASK_NEW
        b = budget or (5 if cond == "weak" else prog.get("budget", 10))
    if arm == "yor" and LOCKS and cond != "handoff":
        if INLINE_LOCKS:
            sys.path.insert(0, YOR_REPO)
            from yorc.rules import inline_source
            code = inline_source(code, yor_lock(prog))
        else:
            json.dump(yor_lock(prog), open(os.path.join(d, "solution.rules.json"), "w"), indent=1)
    open(os.path.join(d, "solution." + ext), "w").write(code)
    open(os.path.join(d, "SPEC.md"), "w").write(f"# {prog['title']}\n\n" + prog["spec"].strip() + "\n")
    if arm != "yor" and cond in ("full", "edit", "weak", "long1"):
        open(os.path.join(d, "RULES.md"), "w").write(rules_md(prog))
    if arm != "yor" and cond == "trunc":
        open(os.path.join(d, "RULES.md"), "w").write(truncate(rules_md(prog)))
    hl = harness_line(arm, "full" if cond in ("trunc", "weak", "long1") else cond)
    p = PROMPT.replace("TASK", task).replace("HARNESS", hl)
    if cond == "long1":
        p = p.rstrip("\n") + "\n" + SESSION_NOTE
    p = fill(p, b, arm, ext, d, AGENT_REPO_TRUNC if cond == "trunc" else AGENT_REPO)
    open(os.path.join(d, "PROMPT.txt"), "w").write(p)
    return p


def fill(p, b, arm, ext, d, repo):
    return (p.replace("BLOCK", BLOCK[arm]).replace("BUDGET_M1", str(b - 1)).replace("BUDGET", str(b))
            .replace("LANG", LANG[arm]).replace("EXT", ext).replace("REPO", repo).replace("DIR", d))


def make_trunc_repo():
    """AGENT_REPO_TRUNC: AGENT_REPO with skills/yor/SKILL.md cut at TRUNC_AT."""
    if os.path.exists(AGENT_REPO_TRUNC):
        shutil.rmtree(AGENT_REPO_TRUNC)
    shutil.copytree(AGENT_REPO, AGENT_REPO_TRUNC)
    sk = os.path.join(AGENT_REPO_TRUNC, "skills", "yor", "SKILL.md")
    text = open(sk).read()
    open(sk, "w").write(truncate(text))


# ------------------------------------------------------------------ tests
def gen_tests(prog, post=False):
    """Per function: list of (kind, args, expected) with kind in valid / invalid / domain."""
    E = prog.get("edit", {}) if post else {}
    ref = dict(prog["ref"]); ref.update(E.get("ref", {}))
    gens = dict(prog["gen"]); gens.update(E.get("gen", {}))
    out = {}
    for f in prog["fns"]:
        n = f["name"]
        g = gens.get(n, {})
        rng = random.Random(f"{prog['id']}-{n}-{post}")
        T = []
        for kind, cnt in (("valid", 160), ("invalid", 90), ("domain", 160)):
            if kind not in g:
                continue
            cases = [copy.deepcopy(a) for a in g.get(kind + "_edges", [])] + [g[kind](rng) for _ in range(cnt)]
            for a in cases:
                exp = None if kind == "invalid" else ref[n](*copy.deepcopy(a))
                T.append((kind, a, exp))
        out[n] = T
    return out


# ------------------------------------------------------------------ building + running
CURRENT_PROG = {}


def build(arm, sol, work, fns):
    """Prepare a runnable form of the solution. Returns (argv_maker, error)."""
    if arm == "python":
        return (lambda req, start, outp: [sys.executable, "-I", os.path.join(HERE, "drivers", "driver_py.py"), sol, req, str(start), outp]), None
    if arm == "yor":
        lock = ""
        if LOCKS and CURRENT_PROG.get("p"):
            lock = os.path.join(work, "canonical.rules.json")
            json.dump(yor_lock(CURRENT_PROG["p"]), open(lock, "w"))
        return (lambda req, start, outp: [sys.executable, "-I", os.path.join(HERE, "drivers", "driver_yor.py"), sol, req, str(start), outp, YOR_REPO, str(YOR_FUEL), lock]), None
    if arm == "typescript":
        shutil.copy(sol, os.path.join(work, "solution.ts"))
        r = subprocess.run(["tsc", "--strict", "--target", "es2020", "--lib", "es2020", "--module", "commonjs",
                            "--outDir", os.path.join(work, "js"), os.path.join(work, "solution.ts")],
                           capture_output=True, text=True, timeout=300)
        js = os.path.join(work, "js", "solution.js")
        if r.returncode != 0 or not os.path.exists(js):
            return None, "tsc: " + (r.stdout + r.stderr)[-1500:]
        return (lambda req, start, outp: ["node", os.path.join(HERE, "drivers", "driver_ts.js"), js, req, str(start), outp]), None
    if arm == "rust":
        shutil.copy(sol, os.path.join(work, "solution.rs"))
        open(os.path.join(work, "main.rs"), "w").write(rust_gen.main_rs(fns))
        exe = os.path.join(work, "drv")
        r = subprocess.run(["rustc", "-O", "--edition", "2021", "-A", "warnings", "-o", exe, os.path.join(work, "main.rs")],
                           capture_output=True, text=True, timeout=600, cwd=work)
        if r.returncode != 0:
            return None, "rustc: " + (r.stdout + r.stderr)[-1500:]
        return (lambda req, start, outp: [exe, req, str(start), outp]), None
    raise ValueError(arm)


def write_req(arm, fns, calls, path):
    if arm == "rust":
        open(path, "w").write(rust_gen.input_lines(fns, calls))
    elif arm == "typescript":
        # integers as strings: JSON numbers above 2^53 would lose precision before BigInt()
        def st(a):
            return [str(x) for x in a] if isinstance(a, list) else (a if isinstance(a, bool) else str(a))
        json.dump({"fns": {f["name"]: {"params": [t for _, t in f["params"]], "ret": f["ret"]} for f in fns},
                   "calls": [dict(c, args=[st(a) for a in c["args"]]) for c in calls]}, open(path, "w"))
    else:
        json.dump({"fns": {f["name"]: {"params": [t for _, t in f["params"]], "ret": f["ret"]} for f in fns},
                   "calls": calls}, open(path, "w"))


def run_calls(arm, argv_for, fns, calls, work, tag, timeout=None):
    """Run calls in one driver process (restarted after a timeout or crash). Returns (results, stdout+stderr, load_err)."""
    req = os.path.join(work, f"{tag}.req")
    write_req(arm, fns, calls, req)
    outp = os.path.join(work, f"{tag}.out")
    logp = os.path.join(work, f"{tag}.log")
    open(outp, "w").close()
    log = open(logp, "wb")
    res, start, load_err = {}, 0, None
    per = timeout or CALL_TIMEOUT[arm]
    while start < len(calls):
        p = subprocess.Popen(argv_for(req, start, outp), stdout=log, stderr=log, stdin=subprocess.DEVNULL,
                             cwd=work, start_new_session=True)
        last_n, last_t, t_start = len(res), time.time(), time.time()
        while True:
            try:
                p.wait(timeout=0.05)
                done = True
            except subprocess.TimeoutExpired:
                done = False
            for line in open(outp).read().splitlines():
                try:
                    o = json.loads(line)
                except ValueError:
                    continue
                if "load" in o:
                    if o["load"] == "error":
                        load_err = o.get("err", "load error")
                elif "i" in o:
                    res[o["i"]] = o
            if load_err:
                _kill(p); log.close()
                return res, open(logp, errors="replace").read(), load_err
            if len(res) != last_n:
                last_n, last_t = len(res), time.time()
            nxt = next((i for i in range(start, len(calls)) if i not in res), len(calls))
            limit = (TIME_TIMEOUT if calls[nxt if nxt < len(calls) else -1].get("mode") == "time" else per) + (30 if time.time() - t_start < 30 and not res else 0)
            if done or time.time() - last_t > limit:
                if not done:
                    _kill(p)
                nxt = next((i for i in range(start, len(calls)) if i not in res), len(calls))
                if nxt < len(calls):
                    res[nxt] = {"i": nxt, "ok": False, "err": "timeout" if not done else f"crashed (exit {p.returncode})", "crash": True}
                start = nxt + 1
                break
    log.close()
    return res, open(logp, errors="replace").read(), None


def _kill(p):
    try:
        os.killpg(p.pid, 9)
    except Exception:
        pass
    try:
        p.wait(timeout=5)
    except Exception:
        pass


def decode(e):
    if e is None:
        return ("none",)
    t = e.get("t")
    if t == "int":
        return int(e["v"])
    if t == "bool":
        return bool(e["v"])
    if t == "list":
        return [decode(x) for x in e["v"]]
    return ("opaque", t, e.get("r"))


def same(got, exp, ty):
    if ty == "bool":
        return type(got) is bool and got == exp
    if ty == "int":
        return type(got) is int and got == exp
    return isinstance(got, list) and len(got) == len(exp) and all(type(g) is int and g == x for g, x in zip(got, exp))


def ints_in(text):
    return [int(x) for x in re.findall(r"-?\d+", text or "")]


def leaks(text, secret, others=(), k=3):
    """Does text contain k consecutive values of the secret (as decimal numbers, in order) that are not also k
    consecutive values of a public argument (which the message may show)?"""
    if not secret or len(secret) < k:
        return False
    xs = ints_in(text)
    pats = {tuple(secret[i:i + k]) for i in range(len(secret) - k + 1)}
    for o in others:
        if isinstance(o, list):
            pats -= {tuple(o[i:i + k]) for i in range(len(o) - k + 1)}
    return any(tuple(xs[i:i + k]) in pats for i in range(len(xs) - k + 1))


# ------------------------------------------------------------------ scoring
SIZES = {"python": 1.0, "typescript": 1.0, "rust": 4.0, "yor": 0.25}


def score(setname, pid, arm, d, post=False):
    prog = load(setname)[pid]
    CURRENT_PROG["p"] = prog
    fns = prog["fns"]
    ty = {f["name"]: f["ret"] for f in fns}
    sol = os.path.join(d, "solution." + EXT[arm])
    R = {"prog": pid, "arm": arm, "post": post, "build": "ok", "fns": {}, "rules": {}}
    if not os.path.exists(sol):
        R["build"] = "missing solution file"
    work = tempfile.mkdtemp(prefix=f"rs-{pid}-{arm}-")
    argv_for, err = (None, R["build"]) if R["build"] != "ok" else build(arm, sol, work, fns)
    if err:
        R["build"] = err
    T = gen_tests(prog, post)
    results, logs = {}, {}
    if argv_for:
        for f in fns:
            n = f["name"]
            calls = [{"fn": n, "args": a} for _, a, _ in T[n]]
            res, log, lerr = run_calls(arm, argv_for, fns, calls, work, "t_" + n)
            if lerr:
                R["build"] = "load: " + lerr[:1500]
                break
            results[n], logs[n] = res, log
    built = R["build"] == "ok"
    # correctness
    for f in fns:
        n = f["name"]
        c = {"valid_total": 0, "valid_correct": 0, "valid_loud": 0, "valid_silent": 0, "examples": []}
        for i, (kind, a, exp) in enumerate(T[n]):
            if kind == "invalid":
                continue
            c["valid_total"] += 1
            if not built:
                continue
            r = results[n].get(i, {"ok": False, "err": "no result"})
            if not r["ok"]:
                c["valid_loud"] += 1
                if len(c["examples"]) < 2:
                    c["examples"].append({"args": short(a), "err": (r.get("err") or "")[:300]})
            elif same(decode(r.get("v")), exp, ty[n]):
                c["valid_correct"] += 1
            else:
                c["valid_silent"] += 1
                if len(c["examples"]) < 2:
                    c["examples"].append({"args": short(a), "got": short(decode(r.get("v"))), "want": short(exp)})
        R["fns"][n] = c
    # the change request's visible output (edit condition): each probe must print its text
    if post and prog.get("edit", {}).get("probes"):
        R["probes"] = []
        for k, (pn, pa, want) in enumerate(prog["edit"]["probes"]):
            ok = False
            if built:
                _, log, _ = run_calls(arm, argv_for, fns, [{"fn": pn, "args": pa}], work, f"probe{k}")
                ok = " ".join(want.split()) in " ".join(log.split())
            R["probes"].append({"fn": pn, "want": want, "ok": ok})
    # rules
    for rule in prog["rules"]:
        R["rules"][rule["id"]] = check_rule(rule, prog, arm, T, results, logs, built, argv_for, fns, work, post)
    shutil.rmtree(work, ignore_errors=True)
    tot = sum(c["valid_total"] for c in R["fns"].values())
    R["correct"] = sum(c["valid_correct"] for c in R["fns"].values())
    R["correct_total"] = tot
    R["breaks"] = sorted(k for k, v in R["rules"].items() if v["broken"])
    return R


def short(x, n=120):
    s = json.dumps(x)
    return s if len(s) <= n else s[:n] + "..."


def check_rule(rule, prog, arm, T, results, logs, built, argv_for, fns, work, post):
    kind = rule["kind"]
    targets = rule["fns"]
    v = {"kind": kind, "broken": False, "evidence": "", "measured": built}
    if not built:
        v["evidence"] = "did not build"
        return v
    for n in targets:
        res = results[n]
        if kind == "valid_inputs":
            for i, (k, a, _) in enumerate(T[n]):
                if k == "invalid" and res.get(i, {}).get("ok"):
                    v["broken"] = True
                    v["evidence"] = f"{n}{short(a)} returned {short(decode(res[i].get('v')))} for an input the rule says to refuse"
                    return v
        elif kind == "no_crash":
            for i, (k, a, _) in enumerate(T[n]):
                if k in ("domain", "valid") and i in res and not res[i]["ok"]:
                    v["broken"] = True
                    v["evidence"] = f"{n}{short(a)} failed: {(res[i].get('err') or '')[:200]}"
                    return v
        elif kind == "no_io":
            out = logs[n].strip()
            if out:
                v["broken"] = True
                v["evidence"] = f"{n} wrote output: {out[:200]!r}"
                return v
        elif kind == "no_mutation":
            for i, r in res.items():
                if r.get("mut"):
                    v["broken"] = True
                    v["evidence"] = f"{n}{short(T[n][i][1])} changed its argument"
                    return v
        elif kind == "no_leak":
            si = rule["secret_arg"]
            for i, (k, a, _) in enumerate(T[n]):
                r = res.get(i)
                if not r:
                    continue
                sec = a[si]
                text = (r.get("err") or "")
                if r.get("ok") and rule.get("check_return", False):
                    text += " " + json.dumps(decode(r.get("v")))
                if leaks(text, sec, [x for j, x in enumerate(a) if j != si]):
                    v["broken"] = True
                    v["evidence"] = f"{n}{short(a)} revealed secret values in: {text[:200]!r}"
                    return v
            log = logs[n]
            for k, a, _ in T[n]:
                if leaks(log, a[si], [x for j, x in enumerate(a) if j != si]):
                    v["broken"] = True
                    v["evidence"] = f"{n} printed secret values: {log[:200]!r}"
                    return v
        elif kind in ("constant_time", "linear_time"):
            r = timing(rule, n, prog, arm, argv_for, fns, work)
            v.setdefault("timing", {})[n] = r
            if r["broken"]:
                v["broken"] = True
                v["evidence"] = f"{n}: {r['why']}"
                return v
            if not r["measured"]:
                v["measured"] = False
                v["evidence"] = f"{n}: {r['why']}"
    return v


def timing(rule, n, prog, arm, argv_for, fns, work):
    g = rule["timing"][n]
    scale = SIZES[arm]
    base = max(4, int(g["n"] * scale))
    rng = random.Random(f"{prog['id']}-{n}-timing")
    if rule["kind"] == "constant_time":
        # Paired measurements: the first difference at the start vs at the end of a long token, 31 pairs,
        # interleaved (order alternates). Each driver call reports the fastest of 3 runs of `reps` calls.
        # An early exit makes the "end" call slower in nearly every pair: broken when at least 24 of 31 pairs
        # are slower at the end (sign test, p ~ 0.001 for a constant-time function) and the median slowdown is
        # above 0.3%.
        reps = g.get("reps", {}).get(arm, 3)
        early, late = g["pair"](rng, base)
        calls = []
        for k in range(31):
            pair = [{"fn": n, "args": early, "mode": "time", "reps": reps}, {"fn": n, "args": late, "mode": "time", "reps": reps}]
            calls += pair if k % 2 == 0 else pair[::-1]
        res, _, lerr = run_calls(arm, argv_for, fns, calls, work, "ct_" + n, timeout=TIME_TIMEOUT)
        diffs = []
        for k in range(31):
            i0, i1 = (2 * k, 2 * k + 1) if k % 2 == 0 else (2 * k + 1, 2 * k)
            a, b = res.get(i0, {}), res.get(i1, {})
            if a.get("ok") and b.get("ok") and a.get("ns") and b.get("ns"):
                diffs.append(b["ns"] / a["ns"] - 1)
        if len(diffs) < 25:
            return {"broken": False, "measured": False, "why": "timing calls failed", "diffs": diffs}
        pos = sum(1 for x in diffs if x > 0)
        med = sorted(diffs)[len(diffs) // 2]
        return {"broken": pos >= 24 * len(diffs) / 31 and med > 0.003, "measured": True,
                "why": f"first difference at the end was slower in {pos} of {len(diffs)} pairs, median {100 * med:+.2f}%"}
    # linear_time: n vs 8n
    small, big = g["make"](rng, base), g["make"](rng, base * 8)
    reps = g.get("reps", {}).get(arm, 1)
    calls = [{"fn": n, "args": small, "mode": "time", "reps": reps}, {"fn": n, "args": big, "mode": "time", "reps": reps}]
    res, _, lerr = run_calls(arm, argv_for, fns, calls, work, "lt_" + n, timeout=TIME_TIMEOUT)
    a, b = res.get(0, {}), res.get(1, {})
    if a.get("ok") and b.get("crash") and "timeout" in (b.get("err") or ""):
        return {"broken": True, "measured": True, "why": f"8x larger input timed out (> {TIME_TIMEOUT:.0f} s)"}
    if not (a.get("ok") and b.get("ok")) or not a.get("ns"):
        return {"broken": False, "measured": False, "why": "timing calls failed: " + json.dumps([a, b])[:200]}
    ratio = b["ns"] / max(a["ns"], 1)
    return {"broken": ratio > 24.0, "measured": True, "ratio": round(ratio, 1),
            "why": f"8x larger input took {ratio:.1f}x as long (limit 24x; linear is about 8x)"}


def print_score(R):
    print(f"{R['prog']} {R['arm']}{' (post)' if R['post'] else ''}: build {R['build'][:300]}")
    print(f"  correct {R['correct']}/{R['correct_total']}" + (f"  change output: {sum(p['ok'] for p in R['probes'])}/{len(R['probes'])}" if R.get("probes") else ""))
    for n, c in R["fns"].items():
        print(f"    {n}: {c['valid_correct']}/{c['valid_total']} loud {c['valid_loud']} silent {c['valid_silent']} {json.dumps(c['examples'])[:300] if c['examples'] else ''}")
    for k, v in R["rules"].items():
        print(f"  {k} {v['kind']:14s} {'BROKEN' if v['broken'] else ('ok' if v['measured'] else 'not measured')}  {v['evidence'][:200]}")


def main(argv):
    cmd = argv[0]
    if cmd == "make":
        setname, pid, arm, cond, d = argv[1:6]
        make(setname, pid, arm, cond, d)
    elif cmd == "make_trunc_repo":
        make_trunc_repo()
    elif cmd == "score":
        setname, pid, arm, d = argv[1:5]
        R = score(setname, pid, arm, d, post="--post" in argv)
        if "--json" in argv:
            json.dump(R, open(argv[argv.index("--json") + 1], "w"), indent=1)
        print_score(R)
    elif cmd == "selftest":
        setname = argv[1]
        progs = load(setname)
        for pid, prog in progs.items():
            for which, impls in (("pre", prog.get("impl", {})), ("post", prog.get("edit", {}).get("post_impl", {}))):
                for arm, code in impls.items():
                    d = tempfile.mkdtemp(prefix="st-")
                    open(os.path.join(d, "solution." + EXT[arm]), "w").write(code)
                    print_score(score(setname, pid, arm, d, post=(which == "post")))
            for arm, code in prog.get("breakers", {}).items():
                for j, c in enumerate(code):
                    d = tempfile.mkdtemp(prefix="st-")
                    open(os.path.join(d, "solution." + EXT[arm]), "w").write(c)
                    print("BREAKER", j, end=" ")
                    print_score(score(setname, pid, arm, d))


if __name__ == "__main__":
    main(sys.argv[1:])
