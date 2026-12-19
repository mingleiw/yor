"""`yor next`: the whole agent loop in one command.

It parses, checks (reusing cached evidence), and then either explains the
first problems or, when every verdict is clean, runs the `done` gate. The
answer is one JSON object whose `status` says what happened and whose `next`
says, in one sentence, what to edit now:

  ERROR     the file doesn't parse or type-check (error, line, hint)
  FIX       a verdict failed; `problems` holds the explained problems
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

BAD = ("FAILED", "UNKNOWN", "VACUOUS", "CONFLICT", "ASSUMPTION REFUTED")

# Parse and type errors agents hit, with the fact they were missing.
HINTS = [
    (r"unexpected 'int'|unexpected 'i64'|found 'as'",
     "yor has no casts between int and i64. In contracts you don't need one: requires, ensures, invariants, "
     "asserts and pure bodies read i64 arithmetic as mathematical integers (it never overflows there), and "
     "i64 values mix freely with int. Write `ensures result == x + y` directly."),
    (r"unexpected character '\?'",
     "yor has no `c ? a : b`. In code use an if statement; in a contract write `(c ==> r == a) && (!c ==> r == b)`."),
    (r"unexpected 'if'",
     "An if can't appear inside an expression here. In code use an if statement; in a contract write "
     "`(c ==> P) && (!c ==> Q)`."),
    (r"pure function '.*' is recursive",
     "pure functions are expanded inline, so they can't call themselves. Say the property with forall/exists "
     "over an index range instead."),
    (r"mixing int and i64",
     "In code, int and i64 don't mix. Integer literals and literal-only expressions (`-1`, "
     "`0 - 9223372036854775807 - 1`) adapt to i64; anything else needs both sides of the same type. "
     "(Contracts may mix them.)"),
    (r"contracts can only call pure functions",
     "Contracts may call only `pure fn` definitions (one expression, no loops). Move the property into a "
     "`pure fn`, or state it with forall/exists."),
    (r"shadows|already (defined|declared)",
     "yor has no shadowing: every `let` name and quantified name must be new in the function. Rename it."),
    (r"parameter.*read-only|assign to parameter|can't assign",
     "Parameters are read-only: copy one into a `let` and change the copy."),
    (r"is for contracts",
     "`==>`, `forall` and `exists` belong in requires, ensures, invariants and asserts, not in code."),
]


def _hint(msg: str, src_line: str) -> str | None:
    if "<==>" in src_line:
        return "yor has no `<==>`. For two booleans write `(P) == (Q)`, or two `==>` lines."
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
    if "separate checker can't close it" in b and "z3 says unsat" in b:
        return ("Z3 proved this step but cvc5 could not decide it (common with `%`, `/` or `*` of two "
                "unknowns). Move that arithmetic into a small loop-free lemma function whose ensures states "
                "the fact, then call it before the step. If that fails, `yor done --z3-only` accepts Z3's "
                "proof alone and records it as a weaker guarantee; say so in your report.")
    if "no broken version of the body ever failed its ensures" in b:
        return ("Your ensures was never seen to reject a wrong body. Make it say what the result must be "
                "(relate `result` to the inputs exactly), so a changed body would break it.")
    if "promises nothing" in b:
        return "Write an ensures that relates `result` to the inputs."
    if "is only tested" in b or "is a draft" in b:
        return "Claim `proved fn` (or run `done --allow-tested` if tests are what was asked)."
    return "Fix the blocking reason above, then run `yor next` again."


def run(args) -> int:
    path = args.file
    out = {"file": path}

    def emit(code):
        if getattr(args, "text", False):
            print(render(out))
        else:
            print(json.dumps(out, indent=2, default=str))
        return code

    if not os.path.exists(path):
        out.update(status="ERROR", error=f"no such file: {path}", next=f"Create {path} first.")
        return emit(2)
    with open(path) as fh:
        src = fh.read()
    try:
        prog = parse(src)
    except YorError as err:
        line = getattr(err, "line", 0) or 0
        text = src.splitlines()[line - 1] if 0 < line <= len(src.splitlines()) else ""
        out.update(status="ERROR", error=str(err), line=line, source_line=text.strip())
        h = _hint(str(err), text)
        if h:
            out["hint"] = h
        out["next"] = h or "Fix the syntax or type error on that line."
        return emit(2)

    from .cli import make_cache
    cache = None if args.no_cache else make_cache(args)
    try:
        report = gates.check(prog, path, timeout_ms=args.timeout_ms, cases=args.cases, mutants=True,
                             proofs=True, cache=cache, jobs=args.jobs)
    except Exception as ex:
        if type(ex).__name__ != "BrokenProcessPool":
            raise
        from .cli import POOL_DIED
        out.update(status="ERROR", error=POOL_DIED, next="Re-run with `--jobs 1` or a smaller --timeout-ms.")
        return emit(2)
    with open(_ledger_path(path), "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    out["verdicts"] = {n: e["verdict"] for n, e in report["functions"].items()}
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

    ok, lines, cert = gates.done(prog, path, report, jobs=args.jobs, z3_only=args.z3_only)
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
    return emit(1)


def render(o: dict) -> str:
    """The same answer for people."""
    w = [f"{o.get('status')}  {o.get('file')}"]
    if o.get("error"):
        w.append(f"  error: {o['error']}" + (f"\n  line {o['line']}: {o.get('source_line', '')}" if o.get("line") else ""))
    for n, v in (o.get("verdicts") or {}).items():
        w.append(f"  {n}: {v}")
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
    w.append(f"next: {o.get('next')}")
    return "\n".join(w)
