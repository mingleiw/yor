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
from .verify import (FnVerifier, requires_satisfiable, ensures_is_trivial, z3_version, cvc5_version,
                     pure_obligations)
from .testing import run_tests, replay, DEFAULT_FUEL
from .mutate import mutation_report
from .symexec import bounded_check
from .effects import summary as effects_summary
from .interp import jsonable as _jsonable

TRUSTED_BASE = [
    "yorcert/yorcert.py, the separate checker: it parses the source and derives every verification condition "
    "itself, so yorc's parser, type checker and verifier are not trusted for PROVED",
    "for conditions closed by a proof: the Carcara proof checker and the rewrite rules in yorcert/rules.rare",
    "for the other conditions: Z3 and cvc5, which must both answer unsat (or Z3 alone where cvc5 answers unknown, "
    "when yorc's own encodings agree; done lists each such condition for a human to look at)",
    "the Python runtime that runs the checker",
    "the checks the separate checker does not repeat: the io and leak effect rules, named effects, data labels "
    "and the source-level secret rule (yorc's lang.py, effects.py and flows.py), locked rules and policies "
    "(rules.py), and everything about tested, trusted and draft functions (it does repeat the panic and diverge "
    "rules)",
]

NOT_PROVED = [
    "machine code: that is `yor build`'s job (it checks every compiled function for loops of any length)",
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


def check(prog: Program, path: str, timeout_ms: int = 5000, cases: int = 200, mutants: bool = True,
          proofs: bool = True, cache=None, jobs: int = 1, executor=None, fuel: int = DEFAULT_FUEL) -> dict:
    """Collect evidence for every function. With `cache` (a cache.Cache),
    evidence whose inputs are unchanged is reused; with `jobs` > 1, the
    functions that need work are checked in parallel worker processes.
    Neither changes any verdict: each function's evidence depends only on
    the inputs its cache key hashes."""
    t0 = time.perf_counter()
    report = {
        "file": os.path.basename(path),
        "source_sha256": sha(prog.source),
        "tools": tool_versions(),
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "functions": {},
    }
    if fuel != DEFAULT_FUEL:
        report["options"] = {"fuel": fuel}
    opts = dict(timeout_ms=timeout_ms, cases=cases, mutants=mutants, fuel=fuel)
    halves = {}     # name -> (proof, tests) found in the cache
    todo = []
    for name, fn in prog.fns.items():
        if fn.status == "pure":
            continue
        proof = cache.get("proof", prog, name) if (cache and fn.status == "proved") else None
        tests = cache.get("tests", prog, name) if cache else None
        halves[name] = (proof, tests)
        if tests is None or (fn.status == "proved" and proof is None):
            todo.append(name)
    computed = {}
    if executor is not None and len(todo) > 1:
        _run_parallel(executor, prog, todo, opts, halves, computed)
    elif jobs > 1 and len(todo) >= PARALLEL_MIN:
        with worker_pool(min(jobs, len(todo))) as ex:
            _run_parallel(ex, prog, todo, opts, halves, computed)
    for name, fn in prog.fns.items():
        if fn.status == "pure":
            entry = {"claim": "pure", "line": fn.line, "hash": fn_hash(prog, name), "verdict": "DEFINITION"}
            if fn.rec_group:
                entry.update(definition_evidence(prog, name, timeout_ms, cache))
            report["functions"][name] = entry
            continue
        proof, tests = halves[name]
        if name in computed:
            proof, tests = computed[name]
        else:
            proof, tests = fn_evidence(prog, name, proof=proof, tests=tests, **opts)
        if cache:
            if fn.status == "proved" and halves[name][0] is None and \
                    not any(o["status"] == "unknown" for o in proof["obligations"]):
                cache.put("proof", prog, name, proof)
            if halves[name][1] is None:
                cache.put("tests", prog, name, tests)
        report["functions"][name] = assemble(prog, name, proof, tests, cases)
    if proofs:
        from .certify import make
        report["proof_certificate"] = make(prog.source, path, timeout_ms=max(timeout_ms, 10000), cache=cache, jobs=jobs)
    report["incremental"] = {
        "functions_checked": len(todo),
        "functions_reused": sum(1 for n in halves if n not in todo),
        "seconds": round(time.perf_counter() - t0, 3),
    }
    return report


def definition_evidence(prog: Program, name: str, timeout_ms: int, cache=None) -> dict:
    """A recursive pure function is a definition only if it terminates and is
    well-defined on every input that meets its requires: its measure goes
    down at every recursive call. Returns the obligations and the verdict."""
    hit = cache.get("proof", prog, name) if cache else None
    if hit is None:
        obs = [ob_dict(o) for o in pure_obligations(prog, prog.fns[name], timeout_ms, cross=True)]
        hit = {"obligations": obs}
        if cache and not any(o["status"] == "unknown" for o in obs):
            cache.put("proof", prog, name, hit)
    obs = hit["obligations"]
    statuses = {o["status"] for o in obs}
    v = "FAILED" if "failed" in statuses else "UNKNOWN" if "unknown" in statuses else \
        "CONFLICT" if any(o.get("cvc5") == "sat" for o in obs) else "DEFINITION"
    return {"obligations": [dict(o) for o in obs], "verdict": v}


def proof_evidence(prog: Program, fn, timeout_ms: int, mutants: bool) -> dict:
    """The modular half of a proved function's evidence (see cache.py)."""
    fv = FnVerifier(prog, fn, timeout_ms, cross=True)
    obs = fv.run()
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
    out = {"obligations": [ob_dict(o) for o in obs], "strength": strength}
    if fv.abort_points:
        out["abort_points"] = [ob_dict(o) for o in fv.abort_points]
    return out


def fn_evidence(prog: Program, name: str, timeout_ms=5000, cases=200, mutants=True, proof=None, tests=None,
                fuel=DEFAULT_FUEL):
    """(proof half or None, test half), computing whichever is not given."""
    fn = prog.fns[name]
    if fn.status == "proved" and proof is None:
        proof = proof_evidence(prog, fn, timeout_ms, mutants)
    # every function that has a body also gets property tests: for tested
    # functions they are the evidence, for proved ones an independent
    # second check, for trusted ones a spot check of the assumption
    if tests is None:
        tests = run_tests(prog, fn, cases=cases, fuel=fuel)
    return proof, tests


def assemble(prog: Program, name: str, proof, tests, cases) -> dict:
    fn = prog.fns[name]
    entry = {"claim": fn.status, "line": fn.line, "hash": fn_hash(prog, name),
             "assumptions": assumptions_of(prog, name)}
    if fn.secret and not fn.leak:
        entry["constant_time_source"] = "checked"   # parse() rejects any secret-dependent branch, index or division
    if fn.status == "trusted":
        entry["trust_reason"] = fn.trust_reason
    entry["effects"] = effects_summary(prog, fn)
    if fn.status == "proved":
        entry["obligations"] = [dict(o) for o in proof["obligations"]]
        if "abort_points" in proof:
            entry["abort_points"] = [dict(o) for o in proof["abort_points"]]
        for d in entry["obligations"]:
            if d["status"] == "failed":
                d["replay"] = replay(prog, fn, d["counterexample"])   # runs bodies: never cached
        entry["strength"] = proof["strength"]
    entry["tests"] = tests
    entry["verdict"] = verdict(fn.status, entry, cases)
    return entry


PARALLEL_MIN = 3     # below this, starting worker processes costs more than it saves


def worker_pool(n):
    import concurrent.futures as cf
    import multiprocessing as mp
    return cf.ProcessPoolExecutor(max_workers=n, mp_context=mp.get_context("spawn"))


def _run_parallel(ex, prog, todo, opts, halves, computed):
    import concurrent.futures as cf
    futs = {ex.submit(_worker, prog.source, name, opts, halves[name][0], halves[name][1]): name for name in todo}
    for fut in cf.as_completed(futs):
        computed[futs[fut]] = fut.result()


def _worker(source, name, opts, proof, tests):
    from .lang import parse
    return fn_evidence(parse(source), name, proof=proof, tests=tests, **opts)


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
            # a failing test is a real run that breaks the contract: a bug, not an open question
            return "FAILED" if t["failure"] is not None else "UNKNOWN"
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

def done(prog: Program, path: str, ledger: dict | None, allow_tested=False, pkg_root=None, require_proofs=False, jobs=1,
         z3_only=False):
    """Returns (ok, lines, certificate)."""
    lines, problems, warnings = [], [], []
    z3_alone = []           # VCs accepted on Z3's proof alone (--z3-only)
    src_sha = sha(prog.source)
    if ledger is None:
        return False, ["Not done: there is no evidence ledger. Run `yor check` first."], None
    if ledger.get("source_sha256") != src_sha:
        return False, ["Not done: the ledger is stale. The source changed after the last `yor check`."], None

    # 1. fresh verifier: a new process re-derives every verdict from source
    fresh = fresh_check(path, pkg_root, jobs, fuel=(ledger.get("options") or {}).get("fuel"))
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

    # 1b. the separate checker derives every verification condition again from the
    #     source and closes each one with a checked proof or with both solvers
    from .certify import independent_check
    indep = {}
    proved_now = [n for n, f in fresh["functions"].items() if f["verdict"] == "PROVED" or
                  (f["verdict"] == "DEFINITION" and f.get("obligations"))]
    if proved_now and "proof_certificate" not in ledger:
        problems.append("there is no proof certificate in the ledger; run `yor check` without --no-proofs (`yor watch` skips it)")
    elif proved_now:
        res = independent_check(path, ledger.get("proof_certificate"), require_proofs)
        if res is None:
            problems.append("the separate checker did not run to completion")
        else:
            problems += [f"separate checker: {p}" for p in res["problems"]]
            indep = res["functions"]
            for name in proved_now:
                r = indep.get(name)
                if r is None:
                    if not res["problems"]:
                        problems.append(f"{name}: the separate checker did not certify it")
                elif not r["ok"]:
                    problems += [f"{name}: the separate checker can't close it: {o}" for o in r["open"][:4]]
                elif r.get("z3_only"):
                    # Z3 proved it; cvc5 answered unknown (it found no counterexample). That is
                    # enough when yorc's own encoding agrees: the verdict above was re-derived, and a
                    # proved function's independent bounded re-check must hold too.
                    f = fresh["functions"][name]
                    second = f["verdict"] == "DEFINITION" or \
                        (f.get("strength") or {}).get("bounded_recheck") == "holds"
                    for o in r["z3_only"]:
                        if second:
                            warnings.append(f"{name}: cvc5 could not confirm {o}; Z3 proved it and the second "
                                            f"encoding agrees")
                        elif z3_only:
                            # --z3-only: accept Z3's proof alone, even without the bounded re-check
                            z3_alone.append(f"{name}: {o}")
                        else:
                            problems.append(f"{name}: only Z3 proved {o} (cvc5 could not confirm it) and the "
                                            f"independent bounded re-check did not hold; pass --z3-only to "
                                            f"accept Z3's proof alone")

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
            if eq == "different" and m["verdict"] == "undecided":
                warnings.append(f"{name}: a changed body ({m['mutant']}) behaves differently on "
                                f"{fmt(m['differs_on'])}, and the solver ran out of time deciding whether your "
                                f"contract rejects it. Usually it does; a re-run under less load may settle it.")
            elif eq == "different":
                warnings.append(f"{name}: the contract accepts a changed body that behaves differently "
                                f"({m['mutant']}; it differs on {fmt(m['differs_on'])}). The contract leaves this open.")
            else:
                warnings.append(f"{name}: a changed body still passes its contract ({m['mutant']}), and Z3 could "
                                f"not decide whether the change matters.")

    from .verify import ensures_underdetermined
    for name, f in fresh["functions"].items():
        if f["verdict"] != "PROVED" or any(m["verdict"] != "killed" and m.get("equivalence") == "different"
                                           for m in f["strength"].get("mutants", [])):
            continue
        u = ensures_underdetermined(prog, fns[name])
        if u:
            ins, r1, r2 = u
            warnings.append(f"{name}: its ensures allows more than one result on {fmt(ins)} "
                            f"(both {r1} and {r2} satisfy it). Fine if the task allows either; otherwise "
                            f"the ensures is too weak.")
    for z in z3_alone:
        warnings.append(f"{z}: accepted on Z3's proof alone (--z3-only); no second solver or checked "
                        f"proof confirms it")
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
            r = indep.get(name)
            if r:
                extra += (f"; separate checker: {r['vcs']} VCs, {r['proof']} by checked proof, "
                          f"{r['solvers']} by Z3 and cvc5")
        elif f["verdict"] in ("TESTED", "WEAK"):
            extra = f"{f['tests']['passed']} tests passed"
        elif f["verdict"] == "ASSUMED":
            extra = f"assumed: {fns[name].trust_reason}; {f['tests']['passed']} spot-check tests passed"
        elif f["verdict"] == "DEFINITION" and f.get("obligations"):
            extra = f"recursive: terminates and is well-defined ({len(f['obligations'])} obligations proved by Z3)"
            r = indep.get(name)
            if r:
                extra += (f"; separate checker: {r['vcs']} VCs, {r['proof']} by checked proof, "
                          f"{r['solvers']} by Z3 and cvc5")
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
            "fresh_ledger_sha256": sha(json.dumps(fresh, sort_keys=True, default=_jsonable)),
            "tools": tool_versions(),
            "verdicts": {n: f["verdict"] for n, f in fresh["functions"].items()},
            "assumptions": {a: fns[a].trust_reason for a in assumptions},
            "warnings": warnings,
            "z3_only": z3_alone,
            "does_not_prove": NOT_PROVED,
            "trusted_base": TRUSTED_BASE,
            "separate_checker": {n: {k: r[k] for k in ("vcs", "proof", "solvers")} for n, r in indep.items()},
            "issued_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
    return ok, lines, cert


def fresh_check(path, pkg_root=None, jobs=1, fuel=None):
    """Run `check` in a new Python process with no environment variables,
    no user site packages and no shared state, and read its ledger."""
    pkg_root = pkg_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "fresh.ledger.json")
        # the fresh verifier never reads or writes the incremental cache
        code = ("import sys; sys.path.insert(0, sys.argv[1]); from yorc.cli import main; "
                "sys.exit(main(['check', sys.argv[2], '--ledger-out', sys.argv[3], '--quiet', '--no-cache', '--no-proofs', "
                "'--jobs', sys.argv[4]] + sys.argv[5:]))")
        r = subprocess.run([sys.executable, "-E", "-s", "-c", code, pkg_root, os.path.abspath(path), out,
                            str(jobs)] + (["--fuel", str(fuel)] if fuel else []),
                           env={"PATH": os.environ.get("PATH", "/usr/bin:/bin")}, cwd=tmp,
                           capture_output=True, text=True, timeout=1800)
        if not os.path.exists(out):
            sys.stderr.write(r.stdout + r.stderr)
            return None
        with open(out) as fh:
            return json.load(fh)


def fmt(d):
    from .interp import render
    return ", ".join(f"{k} = {render(v)}" for k, v in d.items())
