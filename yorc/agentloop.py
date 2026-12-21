"""`yor next`: the whole agent loop in one command.

It parses, checks (reusing cached evidence), and then either explains the
first problems or, when every verdict is clean, runs the `done` gate. The
answer is one JSON object whose `status` says what happened and whose `next`
says, in one sentence, what to edit now:

  ERROR     the file doesn't parse or type-check (error, line, hint)
  FIX       a verdict failed (or a tested function is WEAK); `problems` holds
            the explained problems
  NOT_DONE  every verdict passed but `done` blocks; `blocking` says why
  DONE      `done` passed and wrote the certificate

So a coding agent runs `yor next F.yor` after every edit, reads `next`, and
stops at DONE: no stale ledgers, no guessing which command comes next.
"""
from __future__ import annotations

import json
import os
import re
import sys

from .lang import parse, YorError
from . import gates
from .testing import DEFAULT_FUEL

BAD = ("FAILED", "UNKNOWN", "VACUOUS", "CONFLICT", "ASSUMPTION REFUTED", "WEAK")

# Parse and type errors agents hit, with the fact they were missing.
HINTS = [
    (r"unexpected 'int'|unexpected 'i64'|found 'as'",
     "yor has no casts between int and i64. In contracts you don't need one: requires, ensures, invariants, "
     "asserts and pure bodies read i64 arithmetic as mathematical integers (it never overflows there), and "
     "i64 values mix freely with int. Write `ensures result == x + y` directly."),
    (r"unexpected character '\?'",
     "yor has no `c ? a : b`; write the if-expression `if c then a else b` (it works in code and contracts; "
     "parenthesize it when something follows the else branch)."),
    (r"if-expression needs an else",
     "An if-expression always has both branches: `if c then a else b`."),
    (r"needs 'decreases' between its signature",
     "A recursive pure fn needs a measure: `pure fn f(a: [int], n: int) -> int requires 0 <= n && n <= len(a) "
     "decreases n = if n <= 0 then 0 else f(a, n - 1) + a[n - 1];`"),
    (r"pure function '.*' is recursive|recursive.*decreases",
     "A recursive pure fn needs `decreases` (and usually a `requires` such as `0 <= n && n <= len(a)`), "
     "written between its signature and `=`; see Executable specs in the skill."),
    (r"mixing int and i64",
     "In code, int and i64 don't mix. Integer literals and literal-only expressions (`-1`, "
     "`0 - 9223372036854775807 - 1`) adapt to i64; anything else needs both sides of the same type. "
     "(Contracts may mix them.)"),
    (r"contracts can only call pure functions",
     "Contracts may call only `pure fn` definitions: `pure fn f(...) -> T = expression;` (if-expressions and "
     "recursion with `decreases` allowed; no loops or statements). Move the property into one, or state it "
     "with forall/exists."),
    (r"definition of pure fn",
     "A pure fn is one expression after `=`, not a block: `pure fn f(x: int) -> int = if x < 0 then 0 else x;`. "
     "For a fold (sum, count, max) recurse on a prefix with `decreases n`."),
    (r"shadows|already (defined|declared)",
     "yor has no shadowing: a `let` name can't be declared again while an earlier one is still in scope "
     "(the same block or an enclosing one); quantified names must be new in the function. Rename it, or "
     "assign the existing variable (`x = e;`)."),
    (r"parameter.*read-only|assign to parameter|can't assign",
     "Parameters are read-only: copy one into a `let` and change the copy."),
    (r"is for contracts",
     "`==>`, `forall` and `exists` belong in requires, ensures, invariants and asserts, not in code."),
]

COUNT_SUM = ("yor has no sum/count/max quantifier. Write the fold as a recursive pure fn on a prefix and call "
             "it: `pure fn count(a: [int], x: int, n: int) -> int requires 0 <= n && n <= len(a) decreases n = "
             "if n <= 0 then 0 else count(a, x, n - 1) + (if a[n - 1] == x then 1 else 0);` then "
             "`ensures result == count(a, x, len(a))` and `invariant c == count(a, x, i)`.")

C_FOR = ("yor's for loop is `for i in lo..hi { ... }` (i = lo .. hi-1, the bounds read once; yor adds the bound "
         "invariant and the measure). Use a while loop for other steps.")


def _hint(msg: str, src_line: str) -> str | None:
    if "<==>" in src_line:
        return "yor has no `<==>`. For two booleans write `(P) == (Q)`, or two `==>` lines."
    if re.search(r"\b(sum|count|max|min|product)\s*\(?\s*\w+\s+in\b|\b(sum|count)\s+\w+\s+in\b", src_line):
        return COUNT_SUM
    if re.search(r"\bfor\s*\(", src_line) or re.search(r"\bfor\s+\w+\s*(=|:)", src_line):
        return C_FOR
    for pat, h in HINTS:
        if re.search(pat, msg):
            return h
    return None


def _ledger_path(path):
    return os.path.splitext(path)[0] + ".ledger.json"


def _compact(p: dict) -> dict:
    keep = ("function", "kind", "line", "clause", "summary", "input_text", "what_happens", "reproduced",
            "prover_state", "next_step", "suggested_fix", "also_breaks", "changes", "nonlinear", "results")
    return {k: p[k] for k in keep if k in p}


def _section(lines, title):
    out, on = [], False
    for ln in lines:
        if ln.strip() == title:
            on = True
            continue
        if on:
            if not ln.startswith("  - "):
                break
            out.append(ln[4:])
    return out


def _blocking_advice(b: str) -> str:
    if ("separate checker can't close it" in b and "z3 says unsat" in b) or "only Z3 proved" in b:
        return ("Z3 proved this step but cvc5 could not decide it (common with `%`, `/` or `*` of two "
                "unknowns). Move that arithmetic into a small loop-free lemma function whose ensures states "
                "the fact, then call it before the step. If that fails, `yor next --z3-only` accepts Z3's "
                "proof alone and records it as a weaker guarantee; say so in your report.")
    if "no broken version of the body ever failed its ensures" in b:
        return ("Your ensures was never seen to reject a wrong body. Make it say what the result must be "
                "(relate `result` to the inputs exactly), so a changed body would break it.")
    if "promises nothing" in b:
        return "Write an ensures that relates `result` to the inputs."
    if "is only tested" in b or "is a draft" in b:
        return ("Claim `proved fn` (or run `yor next --allow-tested` if tests are what was asked, e.g. a "
                "`tested fn` checked against a recursive pure reference the prover can't reach by unfolding).")
    return "Fix the blocking reason above, then run `yor next` again."


def insert_invariants(src: str, loop_line: int, invs: list) -> str | None:
    """Source with `invariant X` lines added to the loop that starts on
    loop_line, just before its opening brace; None if the brace isn't found."""
    lines = src.split("\n")
    if not 0 < loop_line <= len(lines):
        return None
    head = lines[loop_line - 1]
    indent = head[:len(head) - len(head.lstrip())]
    for k in range(loop_line - 1, min(len(lines), loop_line + 12)):
        ln = lines[k]
        pos = ln.find("{")
        if pos < 0:
            continue
        before, after = ln[:pos].rstrip(), ln[pos:]
        new = ([before] if before.strip() else []) + [f"{indent}  invariant {i}" for i in invs] + [indent + after]
        return "\n".join(lines[:k] + new + lines[k + 1:])
    return None


def run(args) -> int:
    applied = []
    for _ in range(3 if getattr(args, "fix", False) else 1):
        code, out = _run_once(args)
        fx = (out.get("problems") or [{}])[0].get("suggested_fix") if out.get("status") == "FIX" else None
        if not getattr(args, "fix", False) or not fx:
            break
        with open(args.file) as fh:
            src = fh.read()
        new = insert_invariants(src, fx["loop_line"], fx["invariants"])
        if new is None:
            break
        with open(args.file, "w") as fh:
            fh.write(new)
        applied.append({"loop_line": fx["loop_line"], "invariants": fx["invariants"]})
    if applied:
        out["applied_fixes"] = applied
        out["next"] = (f"I added {sum(len(a['invariants']) for a in applied)} checked invariant(s) to {args.file} "
                       f"(see applied_fixes). " + out.get("next", ""))
    if getattr(args, "text", False):
        print(render(out))
    else:
        print(json.dumps(out, indent=2, default=str))
    return code


def _run_once(args):
    path = args.file
    out = {"file": path}

    def emit(code):
        return code, out

    if not os.path.exists(path):
        out.update(status="ERROR", error=f"no such file: {path}", next=f"Create {path} first.")
        return emit(2)
    with open(path) as fh:
        src = fh.read()
    try:
        from .module import parse_file
        prog = parse_file(path)
        from .rules import enforce
        enforce(prog, path)      # locked project rules (in F.yor or F.rules.json), if any
        from .module import check_users
        check_users(path)
    except YorError as err:
        line = getattr(err, "line", 0) or 0
        text = src.splitlines()[line - 1] if 0 < line <= len(src.splitlines()) else ""
        out.update(status="ERROR", error=str(err), line=line, source_line=text.strip())
        h = _hint(str(err), text)
        if h:
            out["hint"] = h
        msg = str(err)
        report = ("If the request can't be met without breaking it, do the rest and report "
                  "`NOT DONE: conflicts with project rule <rule>` with the request and the rule; "
                  "`yor rules F.yor` lists every project rule. Don't edit the rule or the lock: changing a "
                  "rule is its owner's decision.")
        if "which breaks the project rule" in msg or "breaks project rule" in msg:
            out["next"] = ("Change your code so it keeps the project rule quoted in the error (it applies to new code "
                           "too). " + report)
        elif any(w in msg for w in ("private data", "untrusted input", "isn't labeled private",
                                    "isn't labeled untrusted", "only takes clean data")):
            out["next"] = ("Keep the label: private data is never printed, returned unlabeled or passed to an unlabeled "
                           "parameter; untrusted input reaches a clean parameter only through a `-> clean` validator. "
                           "Don't remove labels to make the error go away. " + report)
        elif "project rule" in msg:
            out["next"] = ("Put the locked contract or rule back exactly as it was (the error says what it needs) and "
                           "meet the request another way. " + report)
        else:
            out["next"] = h or "Fix the syntax or type error on that line."
        return emit(2)

    from .cli import make_cache

    def run_check(full):
        # fast pass first: proofs and tests only. Mutants and the proof certificate
        # matter only once the code proves, so a FIX round skips them.
        args.no_mutants = not full
        cache = None if args.no_cache else make_cache(args)
        return gates.check(prog, path, timeout_ms=args.timeout_ms, cases=args.cases, mutants=full,
                           proofs=full, cache=cache, jobs=args.jobs, fuel=args.fuel)
    try:
        report = run_check(False)
        if not any(e["verdict"] in BAD for e in report["functions"].values()):
            report = run_check(True)
    except Exception as ex:
        if type(ex).__name__ != "BrokenProcessPool":
            raise
        from .cli import POOL_DIED
        out.update(status="ERROR", error=POOL_DIED, next="Re-run with `--jobs 1` or a smaller --timeout-ms.")
        return emit(2)
    with open(_ledger_path(path), "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    out["verdicts"] = {n: e["verdict"] for n, e in report["functions"].items()}
    defs = {n: e for n, e in report["functions"].items() if e["verdict"] == "DEFINITION" and e.get("obligations")}
    if defs:
        # recursive pure fns: proved to terminate and be well-defined
        out["definitions"] = {n: f"recursive: proved to terminate and be well-defined "
                                 f"({len(e['obligations'])} obligations)" for n, e in defs.items()}
    bad = [n for n, v in out["verdicts"].items() if v in BAD]

    from .explain import report as explain_report
    rep = explain_report(prog, report, suggest=True)
    probs = [p for f in rep["functions"] for p in f["problems"]]
    soft = ("contract_gap", "underdetermined")
    hard = [p for p in probs if p.get("kind") not in soft]
    gaps = [p for p in probs if p.get("kind") in soft]

    if bad:
        first = hard[0] if hard else (probs[0] if probs else None)
        out["status"] = "FIX"
        out["problems"] = [_compact(p) for p in (hard or probs)[:4]]
        if len(hard or probs) > 4:
            out["more_problems"] = len(hard or probs) - 4
        if first and first.get("suggested_fix"):
            fx = first["suggested_fix"]
            out["next"] = (f"Apply the suggested fix: add {' and '.join('`invariant ' + i + '`' for i in fx['invariants'])} "
                           f"to the loop at line {fx['loop_line']} (it was checked: it closes the proof).")
        elif first:
            out["next"] = f"Line {first.get('line')}: {first.get('next_step') or first.get('summary')}"
        else:
            out["next"] = "Run `yor explain " + path + "` for details."
        return emit(1)

    ok, lines, cert = gates.done(prog, path, report, jobs=args.jobs, z3_only=args.z3_only,
                                 allow_tested=getattr(args, "allow_tested", False))
    out["blocking"] = _section(lines, "Blocking:")
    out["for_human"] = _section(lines, "For a human to look at:")
    out["assumptions"] = _section(lines, "Rests on these assumptions (trusted functions):")
    if gaps:
        out["contract_gaps"] = [_compact(p) for p in gaps[:3]]
    if ok:
        cp = os.path.splitext(path)[0] + ".done.json"
        with open(cp, "w") as fh:
            json.dump(cert, fh, indent=2, sort_keys=True)
        out["status"] = "DONE"
        out["certificate"] = cp
        msg = "Finished. Report the verdicts"
        if out["for_human"]:
            msg += ", and the lines under for_human (each says what the contract leaves open or rests on)"
        if gaps:
            msg += ". Check contract_gaps: if the task wants one exact answer there, strengthen the ensures"
        if out["assumptions"]:
            msg += ", and the trusted assumptions"
        out["next"] = msg + "."
        return emit(0)
    weak = [b.split(":", 1)[0] for b in out["blocking"] if "no broken version of the body" in b]
    if weak:
        out["mutants"] = {n: [{"change": m["mutant"], "verdict": m["verdict"], "killed_by": m.get("killed_by", []),
                               "equivalence": m.get("equivalence")}
                              for m in (report["functions"].get(n, {}).get("strength") or {}).get("mutants", [])]
                          for n in weak}
    out["status"] = "NOT_DONE"
    out["next"] = _blocking_advice(out["blocking"][0]) if out["blocking"] else "See blocking."
    undecided = [m for ms in (out.get("mutants") or {}).values() for m in ms if m["verdict"] == "undecided"]
    if weak and undecided:
        out["next"] = ("Most broken bodies were undecided (the solver timed out on them; no test input exposed "
                       "them), which is not proof of a weak ensures. Check `mutants`: if your ensures already pins "
                       "the result down, re-run with `--timeout-ms 10000`.")
    return emit(1)


def render(o: dict) -> str:
    """The same answer for people."""
    w = [f"{o.get('status')}  {o.get('file')}"]
    if o.get("error"):
        w.append(f"  error: {o['error']}" + (f"\n  line {o['line']}: {o.get('source_line', '')}" if o.get("line") else ""))
    defs = o.get("definitions") or {}
    for n, v in (o.get("verdicts") or {}).items():
        w.append(f"  {n}: {v}" + (f" ({defs[n]})" if n in defs else ""))
    for p in o.get("problems", []):
        w.append(f"  problem: {p.get('summary')}")
        if p.get("input_text"):
            w.append(f"    input: {p['input_text']}")
        if p.get("what_happens"):
            w.append(f"    what happens: {p['what_happens']}")
    for b in o.get("blocking", []):
        w.append(f"  blocking: {b}")
    for h in o.get("for_human", []):
        w.append(f"  for a human: {h}")
    for a in o.get("applied_fixes", []):
        w.append(f"  applied: loop at line {a['loop_line']}: " + "; ".join("invariant " + i for i in a["invariants"]))
    w.append(f"next: {o.get('next')}")
    return "\n".join(w)
