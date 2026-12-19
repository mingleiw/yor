"""Evidence gates. `check` collects evidence for every claim and writes an
evidence ledger. `done` re-derives all of it in a fresh process, compares,
and refuses to call the program done unless every claim is backed."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

from . import __version__
from .lang import Program, calls_of, code_calls_of
from .verify import FnVerifier, requires_satisfiable, ensures_is_trivial, z3_version, cvc5_version
from .testing import run_tests, replay
from .mutate import mutation_report
from .symexec import bounded_check
from .effects import summary as effects_summary

TRUSTED_BASE = [
    "the yor parser and type checker (source to AST is not verified)",
    "Z3 and cvc5, which must agree on every proved obligation",
    "the verifier in verify.py and the bounded re-check in symexec.py, which must agree",
    "the interpreter in interp.py, which runs tests and replays counterexamples",
    "the Python runtime that runs all of the above",
]

NOT_PROVED = [
    "machine code: that is `yor build`'s job, and it checks loops only up to a bound",
    "time in CPU cycles, caches or speculative execution: bounds are in steps and stack frames",
    "that the contracts say what you meant: read them, or run `yor explain`",
    "that trusted functions meet their contracts: those are assumptions",
    "anything about draft and tested functions beyond the inputs their tests ran",
]


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def tool_versions():
    return {"yorc": __version__, "z3": z3_version(), "cvc5": cvc5_version(),
            "python": ".".join(map(str, sys.version_info[:3]))}


def fn_hash(prog: Program, name: str) -> str:
    """Hash of what this function's evidence depends on: its own text, the
    interfaces (signature and contract) of everything it calls, the full text
    of pure definitions it uses, and the tool versions."""
    fns = prog.fns
    parts = [fns[name].source]
    seen, stack = {name}, [name]
    while stack:
        n = stack.pop()
        for c in sorted(calls_of(fns[n])):
            if c in seen:
                continue
            seen.add(c)
            f = fns[c]
            parts.append(f.source if f.status == "pure" else f.iface)
            if f.status == "pure":
                stack.append(c)
    parts.append(json.dumps(tool_versions(), sort_keys=True))
    return sha("\n\0".join(parts))


def assumptions_of(prog: Program, name: str) -> list:
    fns = prog.fns
    out, seen, stack = set(), {name}, [name]
    while stack:
        n = stack.pop()
        for c in code_calls_of(fns[n]):
            if fns[c].status == "trusted":
                out.add(c)
            if c not in seen:
                seen.add(c)
                stack.append(c)
    if fns[name].status == "trusted":
        out.add(name)
    return sorted(out)


def check(prog: Program, path: str, timeout_ms: int = 5000, cases: int = 200, mutants: bool = True) -> dict:
    report = {
        "file": os.path.basename(path),
        "source_sha256": sha(prog.source),
        "tools": tool_versions(),
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "functions": {},
    }
    for name, fn in prog.fns.items():
        entry = {"claim": fn.status, "line": fn.line, "hash": fn_hash(prog, name)}
        if fn.status == "pure":
            entry["verdict"] = "DEFINITION"
            report["functions"][name] = entry
            continue
        entry["assumptions"] = assumptions_of(prog, name)
        if fn.secret and not fn.leak:
            entry["constant_time_source"] = "checked"   # parse() rejects any secret-dependent branch, index or division
        if fn.status == "trusted":
            entry["trust_reason"] = fn.trust_reason
        entry["effects"] = effects_summary(prog, fn)
        if fn.status == "proved":
            fv = FnVerifier(prog, fn, timeout_ms, cross=True)
            obs = fv.run()
            entry["obligations"] = [ob_dict(o) for o in obs]
            if fv.abort_points:
                entry["abort_points"] = [ob_dict(o) for o in fv.abort_points]
            for o, d in zip(obs, entry["obligations"]):
                if o.status == "failed":
                    d["replay"] = replay(prog, fn, o.counterexample)
            strength = {
                "requires_satisfiable": requires_satisfiable(prog, fn, timeout_ms),
                "ensures_trivial": ensures_is_trivial(prog, fn, timeout_ms),
            }
            ok = all(o.status == "proved" for o in obs)
            bstat, bcex = bounded_check(prog, fn, K=4, timeout_ms=timeout_ms)
            strength["bounded_recheck"] = bstat
            if bcex is not None:
                strength["bounded_counterexample"] = bcex
            if ok and mutants and fn.ensures:
                strength["mutants"] = mutation_report(prog, fn, timeout_ms=min(timeout_ms, 3000))
            entry["strength"] = strength
        # every function that has a body also gets property tests: for tested
        # functions they are the evidence, for proved ones an independent
        # second check, for trusted ones a spot check of the assumption
        entry["tests"] = run_tests(prog, fn, cases=cases)
        entry["verdict"] = verdict(fn.status, entry, cases)
        report["functions"][name] = entry
    return report


def ob_dict(o):
    d = {"kind": o.kind, "line": o.line, "text": o.text, "status": o.status, "cvc5": o.cross}
    if o.counterexample is not None:
        d["counterexample"] = o.counterexample
        d["state"] = o.state
    return d


def verdict(claim, e, cases):
    t = e["tests"]
    if claim == "proved":
        statuses = {o["status"] for o in e["obligations"]}
        if "failed" in statuses:
            return "FAILED"
        if "unknown" in statuses:
            return "UNKNOWN"
        if any(o.get("cvc5") == "sat" for o in e["obligations"]):
            return "CONFLICT"   # Z3 says proved, cvc5 found a model: one of them is wrong
        if e["strength"].get("bounded_recheck") == "fails":
            return "CONFLICT"   # the independent bounded encoding found a counterexample
        if e["strength"]["requires_satisfiable"] == "no":
            return "VACUOUS"
        if t["failure"] is not None:
            return "CONFLICT"   # the proof and the tests disagree: suspect the tools
        return "PROVED"
    if claim == "tested":
        if t["failure"] is not None:
            return "FAILED"
        if t["passed"] < cases:
            return "WEAK"
        return "TESTED"
    if claim == "trusted":
        return "ASSUMPTION REFUTED" if t["failure"] is not None else "ASSUMED"
    return "DRAFT"


# ---------------------------------------------------------------- done

def done(prog: Program, path: str, ledger: dict | None, allow_tested=False, pkg_root=None):
    """Returns (ok, lines, certificate)."""
    lines, problems, warnings = [], [], []
    src_sha = sha(prog.source)
    if ledger is None:
        return False, ["Not done: there is no evidence ledger. Run `yor check` first."], None
    if ledger.get("source_sha256") != src_sha:
        return False, ["Not done: the ledger is stale. The source changed after the last `yor check`."], None

    # 1. fresh verifier: a new process re-derives every verdict from source
    fresh = fresh_check(path, pkg_root)
    if fresh is None:
        return False, ["Not done: the fresh verifier did not run to completion."], None
    for name, rec in ledger["functions"].items():
        f = fresh["functions"].get(name)
        if f is None:
            problems.append(f"{name}: in the ledger but not in the source")
        elif f["hash"] != rec["hash"]:
            problems.append(f"{name}: the ledger's evidence is for a different version of this function or its callees")
        elif f["verdict"] != rec["verdict"]:
            problems.append(f"{name}: the ledger says {rec['verdict']}, the fresh verifier says {f['verdict']}")
    for name in fresh["functions"]:
        if name not in ledger["functions"]:
            problems.append(f"{name}: in the source but missing from the ledger")

    # 2. every claim must be backed, and every function must carry a claim
    acceptable = {"PROVED", "ASSUMED", "DEFINITION"} | ({"TESTED"} if allow_tested else set())
    for name, f in fresh["functions"].items():
        v = f["verdict"]
        if v not in acceptable:
            why = {
                "DRAFT": "is a draft, with no evidence",
                "TESTED": "is only tested; done requires proved (or pass --allow-tested)",
                "WEAK": "is tested, but too few inputs met its requires",
                "FAILED": "has a claim that failed",
                "UNKNOWN": "has obligations the solver could not decide",
                "VACUOUS": "has a requires that no input can meet, so its proof means nothing",
                "CONFLICT": "was proved, but a test failed: the tools disagree and need a look",
                "ASSUMPTION REFUTED": "is trusted, but a test broke its contract",
            }.get(v, f"has verdict {v}")
            problems.append(f"{name} {why}")

    # 3. contract strength: each proved postcondition must have been seen to fail
    fns = prog.fns
    for name, f in fresh["functions"].items():
        if f["verdict"] != "PROVED":
            continue
        s = f["strength"]
        if s["ensures_trivial"] == "yes":
            problems.append(f"{name}: its ensures holds for any result, so it promises nothing")
        if not fns[name].ensures:
            warnings.append(f"{name} has no ensures: it is proved safe and terminating, nothing more")
            continue
        muts = s.get("mutants", [])
        by_contract = [m for m in muts if "ensures" in m["killed_by"]]
        meaningful = [m for m in muts if m["verdict"] != "killed" and m.get("equivalence") != "equivalent"]
        if not by_contract and (meaningful or not muts):
            problems.append(f"{name}: no broken version of the body ever failed its ensures, "
                            f"so the postcondition has not been shown to be able to fail")
        for m in muts:
            if m["verdict"] == "killed":
                continue
            eq = m.get("equivalence")
            if eq == "equivalent":
                continue    # proved harmless (for runs of up to 4 loop iterations)
            if eq == "different":
                warnings.append(f"{name}: the contract accepts a changed body that behaves differently "
                                f"({m['mutant']}; it differs on {fmt(m['differs_on'])}). The contract leaves this open.")
            else:
                warnings.append(f"{name}: a changed body still passes its contract ({m['mutant']}), and Z3 could "
                                f"not decide whether the change matters.")

    assumptions = sorted({a for f in fresh["functions"].values() for a in f.get("assumptions", [])})
    ok = not problems
    lines.append("DONE" if ok else "NOT DONE")
    lines.append("")
    if problems:
        lines.append("Blocking:")
        lines += [f"  - {p}" for p in problems]
        lines.append("")
    lines.append("Evidence (re-derived by a fresh process, not read from the ledger):")
    for name, f in fresh["functions"].items():
        extra = ""
        if f["verdict"] == "PROVED":
            n = len(f["obligations"])
            muts = f["strength"].get("mutants")
            if muts:
                k = sum(1 for m in muts if m["verdict"] == "killed")
                strength = f"{k}/{len(muts)} broken bodies rejected"
            else:
                strength = "no ensures to test for strength"
            extra = f"{n} obligations proved by Z3, {strength}, {f['tests']['passed']} tests passed"
        elif f["verdict"] in ("TESTED", "WEAK"):
            extra = f"{f['tests']['passed']} tests passed"
        elif f["verdict"] == "ASSUMED":
            extra = f"assumed: {fns[name].trust_reason}; {f['tests']['passed']} spot-check tests passed"
        lines.append(f"  {name:<18} {f['verdict']:<10} {extra}")
    lines.append("")
    if assumptions:
        lines.append("Rests on these assumptions (trusted functions):")
        lines += [f"  - {a}: {fns[a].trust_reason}" for a in assumptions]
        lines.append("")
    if warnings:
        lines.append("For a human to look at:")
        lines += [f"  - {w}" for w in warnings]
        lines.append("")
    lines.append("This does not prove:")
    lines += [f"  - {x}" for x in NOT_PROVED]
    lines.append("Trusted base:")
    lines += [f"  - {x}" for x in TRUSTED_BASE]
    cert = None
    if ok:
        cert = {
            "file": os.path.basename(path),
            "source_sha256": src_sha,
            "fresh_ledger_sha256": sha(json.dumps(fresh, sort_keys=True)),
            "tools": tool_versions(),
            "verdicts": {n: f["verdict"] for n, f in fresh["functions"].items()},
            "assumptions": {a: fns[a].trust_reason for a in assumptions},
            "warnings": warnings,
            "does_not_prove": NOT_PROVED,
            "trusted_base": TRUSTED_BASE,
            "issued_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    return ok, lines, cert


def fresh_check(path, pkg_root=None):
    """Run `check` in a new Python process with no environment variables,
    no user site packages and no shared state, and read its ledger."""
    pkg_root = pkg_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "fresh.ledger.json")
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from yorc.cli import main; "
                "sys.exit(main(['check', sys.argv[2], '--ledger-out', sys.argv[3], '--quiet']))")
        r = subprocess.run([sys.executable, "-E", "-s", "-c", code, pkg_root, os.path.abspath(path), out],
                           env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")}, cwd=tmp,
                           capture_output=True, text=True, timeout=1800)
        if not os.path.exists(out):
            sys.stderr.write(r.stdout + r.stderr)
            return None
        with open(out) as fh:
            return json.load(fh)


def fmt(d):
    return ", ".join(f"{k} = {v}" for k, v in d.items())
