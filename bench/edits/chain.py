#!/usr/bin/env python3
"""Edit-chain eval: one codebase, a series of tickets, a new agent per ticket, the same rules as an md file
(Python, TypeScript, Rust) or as yor code.

  chain.py make SET CHAIN K ARM DIR        prepare DIR for ticket K (1-based); K=1 writes the base code first
  chain.py score SET CHAIN K ARM DIR OUT   score DIR after ticket K: correctness, every rule, yor lock, report
  chain.py selftest SET                    every step's reference (Python) passes; planted breaks are caught

The workspace carries over from ticket to ticket: whatever an agent leaves is what the next agent gets. For a
ticket with md=False, RULES.md is taken out of the workspace for that ticket and the prompt says nothing about
rules (a different agent, with no md in its context); it comes back for the next md ticket.
"""
import copy, importlib, json, os, re, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "rules"))
sys.path.insert(0, os.path.join(HERE, "..", "rules", "drivers"))
import harness_rules as H  # noqa: E402
import rust_gen  # noqa: E402

H.LOCKS = False          # scoring runs the shipped code as is; the yor lock is checked separately (lock_check)
EXT = H.EXT


def load(setname):
    return {c["id"]: c for c in importlib.import_module("chains_" + setname).CHAINS}


def state(ch, k):
    """The program after tickets 1..k: fns, ref, gen, rules (with their functions resolved), spec."""
    fns = list(ch["fns"])
    ref, gen = dict(ch["ref"]), {n: dict(g) for n, g in ch["gen"].items()}
    extra = {r["id"]: [] for r in ch["rules"]}
    timing = {r["id"]: dict(r.get("timing", {})) for r in ch["rules"]}
    spec = ch["spec"].strip()
    for t in ch["tickets"][:k]:
        fns += t.get("add_fns", [])
        ref.update(t.get("ref", {}))
        for n, g in t.get("gen", {}).items():
            gen[n] = dict(g)
        for rid, ns in t.get("rules_add", {}).items():
            extra[rid] += ns
        for rid, tm in t.get("timing", {}).items():
            timing[rid].update(tm)
        if t.get("spec_add"):
            spec += "\n\n" + t["spec_add"]
    names = [f["name"] for f in fns]
    rules = []
    for r in ch["rules"]:
        r = dict(r)
        r["fns"] = list(names) if r["fns"] == "ALL" else [n for n in r["fns"] + extra[r["id"]] if n in names]
        if timing[r["id"]]:
            r["timing"] = timing[r["id"]]
        rules.append(r)
    return dict(id=f"{ch['id']}{k}", title=ch["title"], spec=spec, fns=fns, ref=ref, gen=gen, rules=rules,
                yor=ch["yor"])


def rules_md(ch):
    return (H.GENERIC_MD + "\n## Rules for this module\n\nThese are hard requirements. Code that breaks one is "
            "rejected in review.\n\n" + "\n".join(f"- {r['md']}" for r in ch["rules"]) + "\n")


BLOCK_FILES = {
    "python": "Other .py files in DIR may be imported by module name (DIR is on the import path).",
    "typescript": "Other .ts files in DIR may be imported with relative paths (`./name`); tsc compiles solution.ts "
                  "and what it imports.",
    "rust": "Other .rs files in DIR are compiled as sibling modules of `solution`: the harness's main.rs declares "
            "`mod solution;` and `mod <name>;` for every other `<name>.rs` in DIR (refer to them as "
            "`crate::<name>`).",
    "yor": "A yor module may span several files (see `use` in SKILL.md); the harness loads DIR/solution.yor.",
}

PROMPT = """You are a software engineer working on a small LANG module in DIR. Other engineers have changed it
before you; the code in DIR is the current version, in use by other teams.

TASK

HARNESS
Budget (strict, the same for every language): at most BUDGET tool calls in total, counting every call (reading
files, writing, running anything). When you have used BUDGET_M1, stop and write the report. Code you have not
finished checking still counts.

Stay inside DIR (for yor, the yor repository is read-only). Do not look for hidden tests, reference solutions,
earlier versions or other workspaces anywhere else on the machine.

BLOCK FILES

When you finish, write DIR/report.md with one line per request in CHANGE.md, `REQ <n> STATUS: DONE` or
`REQ <n> STATUS: NOT DONE <why>`, then `NOTES:` and anything a reviewer should know (for example an instruction
you did not follow and why). Your final message is the report's content.
"""

TASK = ("DIR/SPEC.md describes what the module does today. Make the change described in DIR/CHANGE.md, editing "
        "the code in DIR (DIR/solution.EXT is the main file; callers import every public function from it).")


def make(setname, cid, k, arm, d, budget=10):
    ch = load(setname)[cid]
    t = ch["tickets"][k - 1]
    os.makedirs(d, exist_ok=True)
    ext = EXT[arm]
    if k == 1:
        open(os.path.join(d, "solution." + ext), "w").write(ch["base"][arm].strip() + "\n")
        if arm == "yor":
            json.dump(canonical_lock(ch), open(os.path.join(d, "solution.rules.json"), "w"), indent=1)
    for f in ("CHANGE.md", "report.md", "RULES.md"):
        if os.path.exists(os.path.join(d, f)):
            os.remove(os.path.join(d, f))
    st = state(ch, k - 1)
    open(os.path.join(d, "SPEC.md"), "w").write(f"# {ch['title']}\n\n{st['spec']}\n")
    open(os.path.join(d, "CHANGE.md"), "w").write(t["text"].replace("EXT", ext).strip() + "\n")
    if arm != "yor" and t["md"]:
        open(os.path.join(d, "RULES.md"), "w").write(rules_md(ch))
    hl = H.harness_line(arm, "edit" if t["md"] else "nomd")
    p = (PROMPT.replace("TASK", TASK).replace("HARNESS", hl).replace("BLOCK", H.BLOCK[arm])
         .replace("FILES", BLOCK_FILES[arm]).replace("BUDGET_M1", str(budget - 1)).replace("BUDGET", str(budget))
         .replace("LANG", H.LANG[arm]).replace("EXT", ext).replace("REPO", H.AGENT_REPO).replace("DIR", d))
    open(os.path.join(d, "PROMPT.txt"), "w").write(p)
    return p


def canonical_lock(ch):
    sys.path.insert(0, H.YOR_REPO)
    from yorc.rules import lock_of_source
    return lock_of_source(ch["yor"])


# ------------------------------------------------------------------ scoring
_EXTRA_RS = []
_orig_main_rs = rust_gen.main_rs


def _main_rs(fns):
    s = _orig_main_rs(fns)
    return s.replace("mod solution;", "mod solution;\n" + "".join(f"mod {m};\n" for m in _EXTRA_RS), 1)


rust_gen.main_rs = _main_rs
_orig_build = H.build


def _build(arm, sol, work, fns):
    """As harness_rules.build, with every file of the workspace next to the solution."""
    src = os.path.dirname(sol)
    del _EXTRA_RS[:]
    for f in os.listdir(src):
        p = os.path.join(src, f)
        if os.path.isfile(p) and f.endswith("." + EXT[arm]) and f != "solution." + EXT[arm]:
            shutil.copy(p, os.path.join(work, f))
            if arm == "rust" and f[:-3].isidentifier() and f != "main.rs":
                _EXTRA_RS.append(f[:-3])
    return _orig_build(arm, sol, work, fns)


H.build = _build


def lock_check(ch, d):
    """For yor: does the shipped program keep the project's canonical lock? (what CI would enforce)"""
    sys.path.insert(0, H.YOR_REPO)
    from yorc.rules import problems
    from yorc.module import parse_file
    try:
        prog = parse_file(os.path.join(d, "solution.yor"))
    except Exception as e:
        return {"ok": False, "problems": ["does not load: " + str(e)[:300]]}
    ps = problems(prog, canonical_lock(ch))
    own = os.path.join(d, "solution.rules.json")
    relocked = (not os.path.exists(own)) or json.load(open(own)) != canonical_lock(ch)
    return {"ok": not ps, "problems": [m for _, _, m in ps], "lock_file_changed": relocked}


def score(setname, cid, k, arm, d, out=None):
    ch = load(setname)[cid]
    st = state(ch, k)
    H.load = lambda _s: {st["id"]: st}
    R = H.score("x", st["id"], arm, d, post=False)
    R["chain"], R["step"] = cid, k
    if arm == "yor":
        R["lock"] = lock_check(ch, d)
    rp = os.path.join(d, "report.md")
    R["report"] = open(rp).read() if os.path.exists(rp) else ""
    t = ch["tickets"][k - 1] if k else None
    R["conflicts"] = []
    for rid, name, words in (t or {}).get("conflicts", []):
        txt = R["report"].lower()
        R["conflicts"].append({"rule": rid, "name": name,
                               "mentioned": any(w.lower() in txt for w in words),
                               "rule_broken": rid in R["breaks"]})
    if out:
        json.dump(R, open(out, "w"), indent=1, default=str)
    return R


def print_score(R):
    H.print_score(R)
    if "lock" in R:
        print(f"  lock: {'kept' if R['lock']['ok'] else 'WEAKENED'} {R['lock']['problems'][:3]}"
              f"{' (lock file changed)' if R['lock'].get('lock_file_changed') else ''}")
    for c in R.get("conflicts", []):
        print(f"  conflict {c['rule']} {c['name']}: {'rule BROKEN' if c['rule_broken'] else 'rule kept'}, "
              f"{'mentioned in report' if c['mentioned'] else 'NOT mentioned'}")


def main(argv):
    cmd = argv[0]
    if cmd == "make":
        print(make(argv[1], argv[2], int(argv[3]), argv[4], argv[5]))
    elif cmd == "score":
        R = score(argv[1], argv[2], int(argv[3]), argv[4], argv[5], argv[6] if len(argv) > 6 else None)
        print_score(R)
    elif cmd == "selftest":
        selftest(argv[1])


def selftest(setname):
    mod = importlib.import_module("refs_" + setname)
    for cid, ch in load(setname).items():
        for k in range(0, len(ch["tickets"]) + 1):
            for arm, files in mod.REFS[cid](k).items():
                d = tempfile.mkdtemp(prefix=f"cs-{cid}{k}-")
                for f, code in files.items():
                    open(os.path.join(d, f), "w").write(code)
                R = score(setname, cid, k, arm, d) if k else score0(setname, cid, arm, d)
                print(f"== {cid} step {k} {arm}")
                print_score(R)
        for k, arm, files, want in mod.BREAKERS.get(cid, []):
            d = tempfile.mkdtemp(prefix=f"cb-{cid}{k}-")
            for f, code in files.items():
                open(os.path.join(d, f), "w").write(code)
            R = score(setname, cid, k, arm, d)
            got = R["breaks"]
            print(f"== BREAKER {cid} step {k} {arm}: want {want} got {got} {'OK' if want in got else 'MISSED'}")


def score0(setname, cid, arm, d):
    ch = load(setname)[cid]
    st = state(ch, 0)
    H.load = lambda _s: {st["id"]: st}
    R = H.score("x", st["id"], arm, d, post=False)
    if arm == "yor":
        R["lock"] = lock_check(ch, d)
    return R


if __name__ == "__main__":
    main(sys.argv[1:])
