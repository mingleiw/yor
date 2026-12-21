"""yor command line: check, run, test, explain, done."""
from __future__ import annotations

import argparse
import json
import os
import sys

from .lang import parse, YorError
from .interp import Interp, Violation, OutOfFuel
from .testing import run_tests, DEFAULT_FUEL, RUN_FUEL
from .explain import explain, report as explain_report, render as explain_render
from . import gates
from .interp import jsonable as _jsonable


POOL_DIED = ("a checking process died before it finished, most likely out of memory (long solver timeouts on "
             "hard obligations use a lot). Re-run with `--jobs 1`, or with a smaller --timeout-ms.")


def load(path):
    from .module import parse_file
    prog = parse_file(path)      # the file and every file it `use`s
    from .rules import enforce
    enforce(prog, path)          # locked project rules (in F.yor or F.rules.json), if any
    from .module import check_users
    check_users(path)            # a used file checked alone still answers to its module's rules
    return prog


def ledger_path(path):
    return os.path.splitext(path)[0] + ".ledger.json"


def default_jobs():
    return max(1, min(4, os.cpu_count() or 1))


def make_cache(args):
    from .cache import Cache
    root = args.cache_dir or Cache.default_dir(args.file)
    opts = {"timeout_ms": args.timeout_ms, "cases": args.cases, "mutants": not args.no_mutants}
    if args.fuel != DEFAULT_FUEL:
        opts["fuel"] = args.fuel
    return Cache(root, opts, gates.tool_versions())


def fmt_inputs(d):
    from .interp import render
    return ", ".join(f"{k} = {render(v)}" for k, v in d.items()) or "(no inputs)"


def print_check(report, out, where=None):
    w = out.write
    W = where or (lambda l: f"line {l}")
    w(f"yor check {report['file']}  (z3 {report['tools']['z3']})\n\n")
    for name, e in report["functions"].items():
        claim, v = e["claim"], e["verdict"]
        w(f"{name}  [{claim}] -> {v}\n")
        if claim == "pure":
            for o in e.get("obligations", []):
                if o["status"] != "proved":
                    w(f"   {o['status'].upper()}: {o['kind']} ({W(o['line'])}): {o['text']}\n")
                    if o.get("counterexample") is not None:
                        w(f"      counterexample: {fmt_inputs(o['counterexample'])}\n")
            if e.get("obligations"):
                n = len(e["obligations"])
                k = sum(o["status"] == "proved" for o in e["obligations"])
                w(f"   recursive definition: {k}/{n} obligations proved (terminates, well-defined)\n")
            continue
        for o in e.get("obligations", []):
            if o["status"] != "proved":
                w(f"   {o['status'].upper()}: {o['kind']} ({W(o['line'])}): {o['text']}\n")
                if o.get("counterexample") is not None:
                    w(f"      counterexample: {fmt_inputs(o['counterexample'])}\n")
                    if o.get("state"):
                        w(f"      at that point:  {fmt_inputs(o['state'])}\n")
                    rp = o.get("replay", {})
                    if rp.get("reproduced"):
                        w(f"      confirmed by running it: {rp['kind']} in '{rp['fn']}' at line {rp['line']}\n")
                    else:
                        w("      not reproduced by running it: the inputs run fine, so a loop invariant or a "
                          "callee's contract is probably too weak to prove this\n")
        if "obligations" in e:
            n = len(e["obligations"])
            k = sum(o["status"] == "proved" for o in e["obligations"])
            both = sum(o.get("cvc5") == "unsat" for o in e["obligations"])
            w(f"   obligations: {k}/{n} proved by Z3, {both} of those also by cvc5\n")
            for o in e["obligations"]:
                if o["status"] == "proved" and o.get("cvc5") not in ("unsat", None):
                    note = ("" if o["cvc5"] != "unknown" else
                            "  [done accepts Z3's proof when the bounded re-check agrees and lists it for a human]")
                    w(f"      cvc5 says {o['cvc5']}: {o['kind']} ({W(o['line'])}): {o['text']}{note}\n")
        s = e.get("strength")
        if s:
            if s["requires_satisfiable"] == "no":
                w("   requires can never be met: every ensures holds vacuously\n")
            if s["ensures_trivial"] == "yes":
                w("   ensures holds for every possible result: it promises nothing\n")
            if s.get("bounded_recheck"):
                w(f"   independent bounded re-check (loops unrolled 4 times): {s['bounded_recheck']}\n")
            muts = s.get("mutants")
            if muts is not None:
                k = sum(m["verdict"] == "killed" for m in muts)
                kc = sum("ensures" in m["killed_by"] for m in muts)
                w(f"   contract strength: {k}/{len(muts)} broken bodies rejected ({kc} by the ensures itself)\n")
                for m in muts:
                    if m["verdict"] != "killed":
                        eq = m.get("equivalence")
                        if eq == "equivalent":
                            note = "harmless: same behavior on every input" + (
                                " (runs of up to 4 loop iterations)" if m.get("equivalence_bounded") else "")
                        elif eq == "different" and m["verdict"] == "undecided":
                            note = ("behaves differently on " + fmt_inputs(m["differs_on"]) +
                                    "; the solver timed out deciding whether the contract rejects it")
                        elif eq == "different":
                            note = "contract gap: behaves differently on " + fmt_inputs(m["differs_on"])
                        else:
                            note = "undecided whether the change matters"
                        w(f"      {m['verdict']}: {m['mutant']}  [{note}]\n")
        t = e.get("tests")
        if t:
            if t["failure"]:
                f = t["failure"]
                w(f"   test failed: {f['kind']} in '{f['fn']}' at {W(f['line'])} with {fmt_inputs(f['input'])}\n")
                w(f"      {f['message']}\n")
            else:
                extra = f", {t['gave_up']} too slow to finish, not counted" if t.get("gave_up") else ""
                if t.get("too_big"):
                    extra += f" ({t['too_big']} of them over the interpreter's heap limit)"
                if t.get("stopped"):
                    extra += f", {t['stopped']} stopped early as its effects allow"
                w(f"   tests: {t['passed']} passed ({t['attempts']} inputs tried{extra})\n")
        fx = e.get("effects")
        if fx and fx.get("row") is not None:
            body = ", ".join(fx["row"])
            w(f"   effects: {{{' ' + body + ' ' if body else ' '}}}" + ("" if fx.get("declared") else "  (from its claim)") + "\n")
        stops = [o for o in e.get("abort_points", []) if o["status"] == "failed"]
        if stops:
            w(f"   may stop early at line{'s' if len({o['line'] for o in stops}) > 1 else ''} "
              f"{', '.join(str(x) for x in sorted({o['line'] for o in stops}))}, as its effects allow\n")
        if e.get("constant_time_source"):
            w("   secrets: no branch, index, division or print depends on a secret parameter (source level)\n")
        if e.get("assumptions"):
            w(f"   rests on trusted: {', '.join(e['assumptions'])}\n")
        w("\n")


def _where(prog):
    from .module import locate
    origins = getattr(prog, "origins", None)
    if not origins or len(origins) < 2:
        return None
    def W(l):
        f, k = locate(origins, l)
        return f"line {l}" if f == origins[0][1] else f"{os.path.basename(f)} line {k}"
    return W


def main(argv=None):
    ap = argparse.ArgumentParser(prog="yor", description="yor: a contract-checked language with evidence gates")
    sub = ap.add_subparsers(dest="cmd", required=True)
    lk = sub.add_parser("lock", help="lock the module's contracts as project rules (written into F.yor, or into "
                                     "F.rules.json when the module has one; keeps the lock's policies)")
    lk.add_argument("file")
    lk.add_argument("--json", action="store_true", help="write the lock to F.rules.json beside the file instead")
    lk.add_argument("--owner", action="store_true",
                    help="the rules' owner changes the rules: write the lock even if it is weaker than the one there")
    ru = sub.add_parser("rules", help="project rules: `yor rules F.yor` lists every rule (rule blocks, named "
                                      "effects, labels, policies, locked contracts); `yor rules check F.yor` lists "
                                      "every place the code breaks one; `yor rules import RULES.md F.yor` reads an "
                                      "md rules file into locked policies")
    ru.add_argument("paths", nargs="+", metavar="[import|show|check] FILE",
                    help="F.yor (list the rules); show F.yor (the same); check F.yor; import RULES.md F.yor")
    ru.add_argument("--write", action="store_true", help="import: write the policies and the lock (into F.yor, or F.rules.json "
                                                          "when the module has one)")
    ru.add_argument("--only", help="import: keep only these policy ids (e.g. R1,R3), after reviewing the report")
    ru.add_argument("--json", action="store_true", help="print JSON")
    c = sub.add_parser("check", help="collect evidence for every claim and write the ledger")
    c.add_argument("file")
    c.add_argument("--ledger-out")
    c.add_argument("--quiet", action="store_true")
    c.add_argument("--timeout-ms", type=int, default=5000)
    c.add_argument("--cases", type=int, default=200)
    c.add_argument("--no-mutants", action="store_true")
    c.add_argument("--no-proofs", action="store_true", help="skip the proof certificate")
    c.add_argument("--no-cache", action="store_true", help="re-check every function; don't read or write the cache")
    c.add_argument("--cache-dir", help="where reusable evidence is kept (default: .yor-cache next to the file)")
    c.add_argument("--jobs", type=int, default=default_jobs(), help="check functions in this many processes")
    c.add_argument("--fuel", type=int, default=DEFAULT_FUEL,
                   help=f"most steps one test run may take (default {DEFAULT_FUEL:,})")
    wt = sub.add_parser("watch", help="re-check on every save, reusing unchanged evidence")
    wt.add_argument("file")
    wt.add_argument("--timeout-ms", type=int, default=5000)
    wt.add_argument("--cases", type=int, default=200)
    wt.add_argument("--no-mutants", action="store_true")
    wt.add_argument("--cache-dir")
    wt.add_argument("--jobs", type=int, default=default_jobs())
    wt.add_argument("--fuel", type=int, default=DEFAULT_FUEL)
    wt.add_argument("--interval", type=float, default=0.05, help=argparse.SUPPRESS)
    wt.add_argument("--max-runs", type=int, default=0, help=argparse.SUPPRESS)
    r = sub.add_parser("run", help="run main() with every contract checked")
    r.add_argument("file")
    r.add_argument("--fuel", type=int, default=RUN_FUEL, help=f"most steps the run may take (default {RUN_FUEL:,})")
    cl = sub.add_parser("call", help="call one function on given inputs with every contract checked; one JSON "
                                     "line per input (for checking your code against a reference)")
    cl.add_argument("file")
    cl.add_argument("fn")
    cl.add_argument("args", nargs="*", help="each a JSON array of arguments, e.g. '[[1, 2, 3], 5]'")
    cl.add_argument("--cases", help="a file (or - for stdin) with one input per line: a JSON array of arguments, "
                                    "or {\"args\": [...], \"expect\": value}")
    cl.add_argument("--fuel", type=int, default=RUN_FUEL, help=f"most steps per input (default {RUN_FUEL:,})")
    cl.add_argument("--failures-only", action="store_true", help="print only inputs that stopped or mismatched")
    t = sub.add_parser("test", help="property-test one function")
    t.add_argument("file")
    t.add_argument("fn")
    t.add_argument("--cases", type=int, default=200)
    t.add_argument("--fuel", type=int, default=DEFAULT_FUEL,
                   help=f"most steps one test run may take (default {DEFAULT_FUEL:,})")
    e = sub.add_parser("explain", help="every contract, effect and failure in plain English")
    e.add_argument("file")
    e.add_argument("--json", action="store_true", help="the same, as JSON for agents")
    e.add_argument("--fn", help="only this function")
    e.add_argument("--contracts", action="store_true", help="contracts and effects only; don't look for failures")
    e.add_argument("--no-suggest", action="store_true", help="don't search for loop invariants that close a proof")
    b = sub.add_parser("build", help="compile to x86-64, check the machine code against the source, and run it")
    b.add_argument("file")
    b.add_argument("--force", action="store_true", help="build without a current done certificate")
    d = sub.add_parser("done", help="re-derive all evidence in a fresh process and gate on it")
    d.add_argument("file")
    d.add_argument("--allow-tested", action="store_true")
    d.add_argument("--require-proofs", action="store_true",
                   help="refuse unless every verification condition has a proof the proof checker accepts")
    d.add_argument("--jobs", type=int, default=default_jobs(), help="processes for the (always cold) fresh verifier")
    d.add_argument("--z3-only", action="store_true",
                   help="accept obligations Z3 proved and cvc5 could not decide (never refuted) even when the "
                        "bounded re-check does not confirm them (by default they are accepted when it does); "
                        "each is listed under 'For a human to look at' and in the certificate")
    nx = sub.add_parser("next", help="the agent loop in one command: check, then explain or done; prints JSON "
                                     "with status ERROR / FIX / NOT_DONE / DONE and the next edit")
    nx.add_argument("file")
    nx.add_argument("--text", action="store_true", help="print for people instead of JSON")
    nx.add_argument("--fix", action="store_true",
                    help="insert checked invariant fixes into the file and run again (up to 3 times)")
    nx.add_argument("--timeout-ms", type=int, default=5000)
    nx.add_argument("--cases", type=int, default=200)
    nx.add_argument("--no-cache", action="store_true")
    nx.add_argument("--cache-dir")
    nx.add_argument("--jobs", type=int, default=default_jobs())
    nx.add_argument("--fuel", type=int, default=DEFAULT_FUEL,
                    help=f"most steps one test run may take (default {DEFAULT_FUEL:,})")
    nx.add_argument("--z3-only", action="store_true", help="as for done")
    nx.add_argument("--allow-tested", action="store_true", help="as for done: accept TESTED verdicts")
    args = ap.parse_args(argv)

    if args.cmd == "next":
        from .agentloop import run as run_next
        args.no_mutants = False
        return run_next(args)

    if args.cmd == "watch":
        from .watch import watch
        return watch(args)

    if args.cmd == "lock":
        from .rules import lock_of_source, lock_path, problems, read_lock, write_lock
        from .module import read_source, parse_file
        try:
            old, where, storage = read_lock(args.file)
        except YorError as err:
            if not args.owner:
                print(f"{args.file}: not locked: {err}", file=sys.stderr)
                return 2
            old, where, storage = None, None, "inline"   # the owner re-locks a damaged lock from the code
        try:
            lk = lock_of_source(read_source(args.file)[0], (old or {}).get("policies"))
        except YorError as err:
            print(f"{args.file}: {err}", file=sys.stderr)
            return 2
        if old is not None and not args.owner:
            try:
                weaker = problems(parse_file(args.file), old)
            except YorError as err:
                print(f"{args.file}: {err}", file=sys.stderr)
                return 2
            if weaker:
                print(f"not locked: the new lock would be weaker than the one there ({where}): "
                      + "; ".join(m for _, _, m in weaker[:5])
                      + ". Relaxing a project rule is its owner's decision: they run `yor lock --owner`. "
                        "If a request conflicts with a rule, keep the rule and report the conflict.", file=sys.stderr)
                return 2
        to = write_lock(args.file, lk, "json" if args.json or storage == "json" else "inline")
        kept = f", kept {len(lk['policies'])} policies" if lk.get("policies") else ""
        if to == args.file:
            print(f"locked {len(lk['functions'])} functions' contracts in {args.file} (rules at its top, lock on "
                  f"its last line){kept}")
        else:
            print(f"locked {len(lk['functions'])} functions' contracts in {to}{kept}")
        return 0

    if args.cmd == "rules":
        from .rulescli import run_rules
        return run_rules(args)
    try:
        prog = load(args.file)
    except YorError as err:
        print(f"{args.file}: {err}", file=sys.stderr)
        from .agentloop import _hint
        try:
            with open(args.file) as fh:
                src_lines = fh.read().splitlines()
            text = src_lines[err.line - 1] if 0 < (getattr(err, "line", 0) or 0) <= len(src_lines) else ""
        except OSError:
            text = ""
        h = _hint(str(err), text)
        if h:
            print(f"hint: {h}", file=sys.stderr)
        return 2
    except OSError as err:
        print(f"{args.file}: can't read it ({err.strerror})", file=sys.stderr)
        return 2

    if args.cmd == "check":
        cache = None if args.no_cache else make_cache(args)
        try:
            report = gates.check(prog, args.file, timeout_ms=args.timeout_ms, cases=args.cases,
                                 mutants=not args.no_mutants, proofs=not args.no_proofs, cache=cache,
                                 jobs=args.jobs, fuel=args.fuel)
        except Exception as ex:
            if type(ex).__name__ != "BrokenProcessPool":
                raise
            print(POOL_DIED, file=sys.stderr)
            return 2
        out = args.ledger_out or ledger_path(args.file)
        with open(out, "w") as fh:
            json.dump(report, fh, indent=2, sort_keys=True, default=_jsonable)
        if not args.quiet:
            print_check(report, sys.stdout, where=_where(prog))
            inc = report["incremental"]
            print(f"{inc['functions_checked']} functions checked, {inc['functions_reused']} reused unchanged "
                  f"evidence, in {inc['seconds']:.2f} s")
            if "proof_certificate" in report:
                from .certify import summary
                print(f"proof certificate: {summary(report['proof_certificate'])}")
            print(f"ledger written to {out}")
        bad = [n for n, e in report["functions"].items()
               if e["verdict"] in ("FAILED", "UNKNOWN", "VACUOUS", "CONFLICT", "ASSUMPTION REFUTED")]
        if bad and not args.quiet:
            print(f"next: `yor explain {args.file}` gives the smallest failing inputs, traces and checked fixes")
        return 1 if bad else 0

    if args.cmd == "run":
        if "main" not in prog.fns:
            print("no main() to run", file=sys.stderr)
            return 2
        it = Interp(prog, fuel=args.fuel)
        it.invariant_checks = "sparse"      # production run: loops stay linear (see interp.TreeInterp)
        try:
            it.call("main", [])
            print("\n".join(it.out))
            return 0
        except (Violation, OutOfFuel) as v:
            print("\n".join(it.out))
            print(f"stopped: {v}", file=sys.stderr)
            return 1

    if args.cmd == "call":
        return run_call(prog, args)

    if args.cmd == "test":
        fn = prog.fns.get(args.fn)
        if fn is None or fn.status == "pure":
            print(f"no testable function '{args.fn}'", file=sys.stderr)
            return 2
        res = run_tests(prog, fn, cases=args.cases, fuel=args.fuel)
        if res["failure"]:
            f = res["failure"]
            print(f"FAILED after {res['passed']} passing cases: {f['kind']} in '{f['fn']}' at line {f['line']} "
                  f"with {fmt_inputs(f['input'])}\n  {f['message']}")
            return 1
        extra = f", {res['gave_up']} did not finish within --fuel {args.fuel:,} steps or the heap limit" \
            if res.get("gave_up") else ""
        print(f"{res['passed']} cases passed ({res['attempts']} inputs tried{extra})")
        return 0

    if args.cmd == "explain":
        if args.contracts and not args.json:
            print(explain(prog))
            return 0
        evidence = None
        lp = ledger_path(args.file)
        if os.path.exists(lp):
            with open(lp) as fh:
                led = json.load(fh)
            if led.get("source_sha256") == gates.sha(prog.source):
                evidence = led          # current evidence from `yor check`
        if args.contracts:
            evidence = {"functions": {}, "light": False}
        rep = explain_report(prog, evidence, only=args.fn, suggest=not args.no_suggest)
        if args.json:
            print(json.dumps(rep, indent=2, default=str))
        else:
            print(explain_render(rep))
        return 1 if rep["problems"] else 0

    if args.cmd == "build":
        from .build import build
        from .compile import Unsupported
        try:
            ok, lines, _ = build(prog, args.file, force=args.force)
        except Unsupported as err:
            print(f"not built: {err}", file=sys.stderr)
            return 2
        print("\n".join(lines))
        return 0 if ok else 1

    if args.cmd == "done":
        lp = ledger_path(args.file)
        ledger = None
        if os.path.exists(lp):
            with open(lp) as fh:
                ledger = json.load(fh)
        ok, lines, cert = gates.done(prog, args.file, ledger, allow_tested=args.allow_tested,
                                     require_proofs=args.require_proofs, jobs=args.jobs)
        print("\n".join(lines))
        if ok:
            cp = os.path.splitext(args.file)[0] + ".done.json"
            with open(cp, "w") as fh:
                json.dump(cert, fh, indent=2, sort_keys=True, default=_jsonable)
            print(f"\ncertificate written to {cp}")
            return 0
        return 1
    return 2


if __name__ == "__main__":
    sys.exit(main())


def run_call(prog, args) -> int:
    """`yor call F.yor NAME [ARGS...] [--cases FILE]`: run NAME on each input with
    every contract checked and print one JSON object per input:
      {"case": k, "ok": true, "result": v}                       it returned v
    A run that printed also has "printed": [lines], and an input may say "expect_printed": [lines].
      {"case": k, "ok": false, "stopped": "precondition", ...}   a check failed (loudly)
    With "expect" in an input, also "match": true/false. Exit 1 if any input
    mismatched its expect; stopped runs count as mismatches only when an expect
    is given (write "expect": "stop" for an input that must be refused)."""
    fn = prog.fns.get(args.fn)
    if fn is None:
        print(json.dumps({"error": f"no function named '{args.fn}'"}))
        return 2
    cases = []
    for a in args.args:
        cases.append({"args": json.loads(a)})
    if args.cases:
        fh = sys.stdin if args.cases == "-" else open(args.cases)
        for line in fh:
            line = line.strip()
            if not line:
                continue
            c = json.loads(line)
            cases.append(c if isinstance(c, dict) else {"args": c})
    def text_to_codes(v):
        """A JSON string is yor text: the [int] of its character codes (so `'["ab c"]'` works for a str)."""
        if isinstance(v, str):
            return [ord(ch) for ch in v]
        if isinstance(v, list):
            return [text_to_codes(x) for x in v]
        if isinstance(v, dict):
            return {k: text_to_codes(x) for k, x in v.items()}
        return v
    n_ret = n_stop = n_bad = 0
    for k, c in enumerate(cases):
        a = text_to_codes(c["args"])
        if not isinstance(a, list) or len(a) != len(fn.params):
            out = {"case": k, "ok": False, "stopped": "bad input",
                   "message": f"{args.fn} takes {len(fn.params)} arguments; give them as a JSON array"}
            print(json.dumps(out))
            n_bad += 1
            continue
        out = {"case": k}
        ci = None
        try:
            ci = Interp(prog, fuel=args.fuel)
            ci.invariant_checks = "sparse"   # as `run`: invariants at loop entry, exit and iterations 1, 2, 4, ...
            v = ci.call(args.fn, a)
            out.update(ok=True, result=v)
            n_ret += 1
        except Violation as e:
            out.update(ok=False, stopped=e.kind, line=e.line, message=str(e))
            n_stop += 1
        except OutOfFuel as e:
            out.update(ok=False, stopped="out of fuel", message=str(e) or f"more than {args.fuel:,} steps")
            n_stop += 1
        except RecursionError:
            out.update(ok=False, stopped="too deep", message="calls nested too deeply for the interpreter")
            n_stop += 1
        if ci is not None and getattr(ci, "out", None):
            out["printed"] = list(ci.out)[:200]
        if "expect" in c or "expect_printed" in c:
            good = True
            if "expect" in c:
                exp = c["expect"]
                good = (not out["ok"]) if exp == "stop" else (out["ok"] and out["result"] == exp
                                                             and type(out["result"]) is type(exp))
                if not good:
                    out["expect"] = exp
            if "expect_printed" in c and out.get("printed", []) != c["expect_printed"]:
                good = False
                out["expect_printed"] = c["expect_printed"]
            out["match"] = good
            if not good:
                out["args"] = a
                n_bad += 1
        if not args.failures_only or not out["ok"] or out.get("match") is False:
            if "args" not in out and len(json.dumps(a)) <= 300:
                out["args"] = a
            print(json.dumps(out, default=_jsonable))
    if fn.params and not fn.requires and fn.name != "main":
        print(f"note: '{fn.name}' has no requires, so it accepts every input and returns some answer even when "
              f"a caller breaks the spec. If its spec limits the inputs (ranges, lengths, sortedness, relations "
              f"between arguments), state each limit as a requires: a call that breaks one then stops with a "
              f"precondition error naming the rule, instead of returning a wrong answer.", file=sys.stderr)
    print(f"{len(cases)} inputs: {n_ret} returned, {n_stop} stopped by a check"
          + (f", {n_bad} did not match their expect" if any("expect" in c or "expect_printed" in c for c in cases) else ""), file=sys.stderr)
    return 1 if n_bad else 0
