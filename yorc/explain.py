"""`yor explain`: every contract, every effect and every failure in plain
English, so a reader who doesn't know the spec language can check what a
function promises, and a person or an agent can act on what went wrong.

Two outputs carry the same content: text for people, and `--json` for
agents (stable keys, every problem with the smallest input that shows it,
a trace, and a next step)."""
from __future__ import annotations

import copy
import dataclasses

from .lang import (Program, Fn, IntLit, BoolLit, Var, Result, Steps, Unary, Binary, Index, Len, Call, Quant,
                   ArrLit, ArrRepeat, show, Field, StructLit, Cond, SetLit, MapLit, CollOp)
from . import effects as fx

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1

CMP_WORDS = {"==": "equals", "!=": "is not", "<": "is less than", "<=": "is at most",
             ">": "is greater than", ">=": "is at least"}

CLAIM_WORDS = {"proved": "claims a machine-checked proof",
               "tested": "claims passing property tests",
               "draft": "makes no claim yet (draft)"}

EXPR_TYPES = (Var, Result, Steps, IntLit, BoolLit, Unary, Binary, Index, Len, Call, Quant, ArrLit, ArrRepeat,
              Field, StructLit, Cond, SetLit, MapLit, CollOp)


# ---------------------------------------------------------------- contracts in English

def _num(e):
    if isinstance(e, IntLit):
        return e.value
    if isinstance(e, Unary) and e.op == "-" and isinstance(e.arg, IntLit):
        return -e.arg.value
    return None


def noun(e) -> str:
    if isinstance(e, IntLit) and getattr(e, "char", None):
        return f"{e.char} (character code {e.value})"
    if isinstance(e, ArrLit) and e.text is not None:
        return f"the text {e.text}"
    if isinstance(e, Field):
        if isinstance(e.obj, Result):
            return f"the result's {e.name}"
        return show(e)
    if isinstance(e, (StructLit, ArrLit, ArrRepeat, SetLit, MapLit)):
        return show(e)
    if isinstance(e, CollOp):
        if e.op == "push":
            return f"{noun(e.coll)} with {noun(e.key)} appended"
        return (f"{noun(e.coll)} with {noun(e.key)} added" if e.op == "add"
                else f"{noun(e.coll)} without {noun(e.key)}")
    if isinstance(e, Cond):
        return f"({noun(e.then)} if {sentence(e.cond)}, otherwise {noun(e.els)})"
    n = _num(e)
    if n is not None:
        return str(n)
    if isinstance(e, BoolLit):
        return "true" if e.value else "false"
    if isinstance(e, Var):
        return e.name
    if isinstance(e, Result):
        return "the result"
    if isinstance(e, Steps):
        return "the steps taken so far"
    if isinstance(e, Len):
        return f"the length of {noun(e.arr)}"
    if isinstance(e, (Index, Call)):
        return show(e)
    if isinstance(e, Unary) and e.op == "-":
        return f"minus {noun(e.arg)}"
    if isinstance(e, Binary) and e.op == "*" and show(e.left) == show(e.right):
        return f"{noun(e.left)} squared"
    if isinstance(e, Binary) and e.op in ("+", "-", "*", "/", "%"):
        txt = show(e)
        return "the result" + txt[6:] if txt.startswith("result ") else txt
    if isinstance(e, (Binary, Unary, Quant)):
        return f"({sentence(e)})"
    return show(e)


def _range(e: Quant) -> str:
    word = "every" if e.kind == "forall" else "some"
    lo, hi = e.lo, e.hi
    if _num(lo) == 0 and isinstance(hi, Len):
        return f"{word} index {e.var} of {noun(hi.arr)}"
    if _num(hi) is not None:
        return f"{word} {e.var} from {noun(lo)} to {_num(hi) - 1}"
    return f"{word} {e.var} from {noun(lo)} up to (not including) {noun(hi)}"


def sentence(e) -> str:
    if isinstance(e, Binary):
        if e.op in ("==", "!=") and isinstance(e.right, (Binary, Unary, Quant)) and \
                (isinstance(e.right, Quant) or e.right.op in CMP_WORDS or e.right.op in ("&&", "||", "!", "==>")):
            how = "exactly when" if e.op == "==" else "exactly when it is not the case that"
            return f"{noun(e.left)} is true {how} {sentence(e.right)}"
        if e.op == "in":
            return f"{noun(e.left)} is in {noun(e.right)}"
        if e.op in CMP_WORDS:
            return f"{noun(e.left)} {CMP_WORDS[e.op]} {noun(e.right)}"
        if e.op == "&&":
            return f"{sentence(e.left)}, and {sentence(e.right)}"
        if e.op == "||":
            return f"{sentence(e.left)}, or {sentence(e.right)}"
        if e.op == "==>":
            return f"if {sentence(e.left)}, then {sentence(e.right)}"
    if isinstance(e, Unary) and e.op == "!":
        if isinstance(e.arg, (Call, Var)):
            return f"{noun(e.arg)} is false"
        return f"it is not the case that {sentence(e.arg)}"
    if isinstance(e, Quant):
        return f"for {_range(e)}, {sentence(e.body)}"
    if isinstance(e, Call):
        return f"{noun(e)} is true"
    if isinstance(e, BoolLit):
        return "always" if e.value else "never"
    if isinstance(e, Cond):
        return f"if {sentence(e.cond)}, then {sentence(e.then)}; otherwise {sentence(e.els)}"
    if isinstance(e, (Var, Field, Index)):
        return f"{noun(e)} is true"
    return noun(e)


def conjuncts(e):
    if isinstance(e, Binary) and e.op == "&&":
        return conjuncts(e.left) + conjuncts(e.right)
    return [e]


def subst(e, mapping):
    """Copy of e with parameter names replaced by argument expressions."""
    if isinstance(e, Var) and e.name in mapping:
        return copy.deepcopy(mapping[e.name])
    if isinstance(e, Quant):
        inner = {k: v for k, v in mapping.items() if k != e.var}
        return dataclasses.replace(e, lo=subst(e.lo, mapping), hi=subst(e.hi, mapping), body=subst(e.body, inner))
    changes = {}
    for f in dataclasses.fields(e):
        v = getattr(e, f.name)
        if isinstance(v, EXPR_TYPES):
            changes[f.name] = subst(v, mapping)
        elif isinstance(v, list) and v and all(isinstance(x, EXPR_TYPES) for x in v):
            changes[f.name] = [subst(x, mapping) for x in v]
    return dataclasses.replace(e, **changes) if changes else e


def _calls(e):
    if isinstance(e, Call):
        yield e
    for f in dataclasses.fields(e):
        v = getattr(e, f.name)
        if isinstance(v, EXPR_TYPES):
            yield from _calls(v)
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, EXPR_TYPES):
                    yield from _calls(x)


def definitions_used(prog: Program, exprs) -> list:
    """For each call to a pure function in these contract expressions:
    (call text, what it means with these arguments)."""
    out, seen = [], set()
    for root in exprs:
        for e in _calls(root):
            pf = prog.fns[e.name]
            key = show(e)
            if pf.status == "pure" and key not in seen:
                seen.add(key)
                body = subst(pf.pure_body, {p: a for (p, _), a in zip(pf.params, e.args)})
                out.append((key, sentence(body) if pf.ret.name == "bool" else f"the number {noun(body)}"))
    return out


def contract_json(prog: Program, fn: Fn) -> dict:
    d = {"name": fn.name, "line": fn.line, "claim": fn.status,
         "signature": f"{fn.name}(" + ", ".join(
             f"{p}: {'secret ' if p in fn.secret else ''}{fn.labels[p] + ' ' if p in fn.labels else ''}{t}"
             for p, t in fn.params) + ")"
         + (f" -> {fn.ret_label + ' ' if fn.ret_label else ''}{fn.ret}" if fn.ret.name != "void" else "")}
    if fn.status == "pure":
        d["means"] = sentence(fn.pure_body) if fn.ret.name == "bool" else noun(fn.pure_body)
        d["returns_bool"] = fn.ret.name == "bool"
        if fn.requires:
            d["requires"] = [{"line": c.line, "text": show(x), "english": sentence(x)}
                             for c in fn.requires for x in conjuncts(c.expr)]
        if fn.rec_group:
            d["recursive"] = True
            d["terminates_because"] = (f"{noun(fn.decreases)} goes down on every recursive call and never "
                                       f"drops below 0")
        return d
    if fn.status == "trusted":
        d["trust_reason"] = fn.trust_reason
    d["requires"] = [{"line": c.line, "text": show(x), "english": sentence(x)}
                     for c in fn.requires for x in conjuncts(c.expr)]
    d["ensures"] = [{"line": c.line, "text": show(x), "english": sentence(x)}
                    for c in fn.ensures for x in conjuncts(c.expr)]
    d["definitions"] = [{"call": k, "means": v} for k, v in
                        definitions_used(prog, [c.expr for c in fn.requires + fn.ensures])]
    d["effects"] = fx.summary(prog, fn)
    d["effects_english"] = fx.english(prog, fn)
    if fn.decreases is not None:
        d["terminates_because"] = f"{noun(fn.decreases)} goes down on every recursive call and never drops below 0"
    return d


def explain_fn(prog: Program, fn: Fn) -> str:
    return _render_contract(contract_json(prog, fn))


def explain(prog: Program) -> str:
    """Contracts and effects only (no checking)."""
    return "\n\n".join(explain_fn(prog, f) for f in prog.fns.values())


# ---------------------------------------------------------------- failures in English

def fmt_value(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        if v == I64_MIN:
            return f"{v} (the smallest i64)"
        if v == I64_MAX:
            return f"{v} (the largest i64)"
        return str(v)
    if isinstance(v, list):
        return "[" + ", ".join(str(x) for x in v) + "]"
    return str(v)


def fmt_inputs(d):
    return ", ".join(f"{k} = {fmt_value(v)}" for k, v in d.items()) or "(no inputs)"


def _call_text(fn, inputs):
    return f"{fn.name}(" + ", ".join(fmt_value(inputs[p]).split(" (")[0] for p, _ in fn.params) + ")"


def what_failed(ob: dict) -> tuple:
    """(machine id, one-sentence summary) for an obligation that did not prove."""
    k, t, ln = ob["kind"], ob["text"], ob["line"]
    if ":" in k and "well-defined" in k:
        what, why = k.split(":", 1)
        part = what.replace(" is well-defined", "")
        return "contract_undefined", (f"the {part} itself can be undefined on line {ln}: `{t}` "
                                      f"(it needs {why.strip()})")
    table = {
        "ensures": ("ensures", f"the promise `{t}` (line {ln}) is not proved"),
        "loop invariant holds on entry": ("invariant_entry", f"the loop invariant `{t}` (loop on line {ln}) "
                                                             f"can be false when the loop starts"),
        "loop invariant is preserved": ("invariant_preserved", f"one pass through the loop on line {ln} can break "
                                                               f"its invariant `{t}`"),
        "loop measure is non-negative": ("measure_negative", f"the loop measure `{t}` (line {ln}) can drop below 0, "
                                                             f"so termination isn't proved"),
        "loop measure goes down": ("measure_not_decreasing", f"one pass through the loop on line {ln} may not "
                                                             f"make `{t}` smaller, so termination isn't proved"),
        "recursion terminates": ("recursion_unmeasured", t),
        "recursion measure goes down": ("recursion_not_decreasing", f"the recursive call on line {ln} may not make "
                                                                    f"the measure smaller ({t})"),
        "no i64 overflow": ("overflow", f"`{t}` on line {ln} can overflow i64"),
        "no division by zero": ("division_by_zero", f"the divisor `{t}` on line {ln} can be 0"),
        "index in bounds": ("index_out_of_bounds", f"`{t}` on line {ln} can be outside the array"),
        "array length is non-negative": ("negative_length", f"the array length `{t}` on line {ln} can be negative"),
        "assert": ("assert", f"`assert {t}` on line {ln} can fail"),
        "panic is unreachable": ("panic_reachable", f"`{t}` on line {ln} can be reached, and the effects "
                                                    f"don't include panic"),
        "steps bound": ("steps_bound", f"the steps bound ({t}) is not proved"),
        "depth bound": ("depth_bound", f"the depth bound is not proved ({t})"),
        "depth bound covers this frame": ("depth_bound", f"the depth bound `{t}` must be at least 1"),
        "every path returns": ("missing_return", t),
    }
    if k.startswith("precondition of"):
        callee = k.split("'")[1]
        return "callee_precondition", f"the call to '{callee}' on line {ln} may break its requirement `{t}`"
    return table.get(k, (k.replace(" ", "_"), f"{k} (line {ln}): {t}"))


NEXT_REAL = {
    "ensures": "The code really breaks this promise on that input: fix the body, or, if the promise is wrong, "
               "change the ensures.",
    "overflow": "Rule this input out with a requires, check it before the operation, or use int (unbounded) "
                "instead of i64.",
    "division_by_zero": "Add a requires that the divisor isn't 0, or handle 0 before dividing.",
    "index_out_of_bounds": "Add a requires or a check that keeps the index between 0 and len - 1.",
    "callee_precondition": "Make the arguments meet the callee's requires before the call (add a requires or "
                           "a check here), or loosen the callee's requires.",
    "assert": "The assert is false on this input: fix the code before it, or the assert.",
    "panic_reachable": "Rule this input out with a requires, or add panic to the effects if stopping is intended.",
    "steps_bound": "The function takes more steps than its bound on this input: raise the bound or make the "
                   "code cheaper.",
    "depth_bound": "The calls nest deeper than the bound: raise the bound.",
    "missing_return": "Add a return on every path.",
    "negative_length": "Make sure the length is at least 0.",
    "contract_undefined": "Guard the contract, e.g. write `len(a) > 0 ==> a[0] == x` instead of `a[0] == x`.",
}

NEXT_PROOF = {
    "ensures": "The code is right on this input; the proof is missing a fact. The prover only knows what the "
               "loop invariants and callee ensures say, and they allow the state shown. Strengthen a loop "
               "invariant (or a callee's ensures) to rule it out.",
    "invariant_preserved": "Real runs never break it, so the invariant is too weak to carry itself through one "
                           "pass: add a second invariant that rules out the state shown.",
    "invariant_entry": "Make the invariant true before the loop: fix the initial values, or weaken the invariant.",
    "measure_negative": "Add an invariant that keeps the measure at 0 or more, or pick a different measure.",
    "measure_not_decreasing": "Pick a measure that every pass makes smaller (often `n - i` or `hi - lo`), and an "
                              "invariant that supports it.",
    "callee_precondition": "The call is fine on this input; the prover needs a fact (an invariant, or the "
                           "ensures of an earlier call) showing the argument meets the callee's requires.",
    "overflow": "Running it doesn't overflow; the prover needs a bound on the values, from an invariant or "
                "a requires.",
    "index_out_of_bounds": "Running it stays in bounds; add an invariant that bounds the index, "
                           "e.g. `0 <= i && i <= len(a)`.",
}


def _clause_holds(prog, fn, ob, inputs, value):
    """Does the ensures clause `ob` hold for this result?"""
    from .interp import Interp
    for c in fn.ensures:
        if c.line == ob["line"] and c.text == ob["text"]:
            env = dict(inputs)
            env["\0result"] = value
            try:
                return bool(Interp(prog, fuel=50_000).ev(c.expr, env, fn))
            except Exception:
                return None
    return None


NEXT_DEFINITION = {
    "index_out_of_bounds": "Give the pure function a requires that keeps every index in bounds on every recursive "
                           "call, e.g. `requires 0 <= n && n <= len(a)` between its signature and `=`.",
    "callee_precondition": "A recursive call may break the function's own requires: make the requires hold for "
                           "the smaller arguments too, or guard the call with the base case (if n <= 0 then ...).",
    "recursion_not_decreasing": "Pick a decreases measure that every recursive call makes smaller and that stays "
                                "at 0 or more where the call happens (add a requires or a base case such as "
                                "`if n <= 0 then ...`).",
    "division_by_zero": "Give the pure function a requires that the divisor isn't 0, or guard the division with "
                        "an if expression.",
}


def diagnose_definition(prog: Program, fn: Fn, ob: dict) -> dict:
    """A recursive pure definition whose termination or well-definedness is not proved."""
    mid, summary = what_failed(ob)
    p = {"function": fn.name, "kind": mid, "line": ob["line"], "clause": ob["text"],
         "summary": f"{fn.name} (a recursive definition): {summary}."}
    if ob["status"] == "unknown":
        p["kind"] = "undecided"
        p["next_step"] = "The solver ran out of time; simplify the definition or its requires."
        return p
    if ob.get("counterexample") is not None:
        p["input"] = ob["counterexample"]
        p["input_text"] = fmt_inputs(ob["counterexample"])
    if mid == "contract_undefined":
        why = ob["kind"].split(":", 1)[1].strip()
        mid = ("index_out_of_bounds" if why == "index in bounds" else "division_by_zero"
               if why == "no division by zero" else "callee_precondition" if why.startswith("precondition") else mid)
    p["next_step"] = NEXT_DEFINITION.get(mid, "Add a requires to the pure function that rules this input out, "
                                              "or change the definition.")
    return p


def nonlinear_terms(fn: Fn) -> list:
    """(text, line) of every product, division or remainder of two non-constant
    operands in the function's code and contracts: the usual cause of UNKNOWN."""
    from .lang import Binary, IntLit, Unary, show, Expr, Stmt
    out, seen = [], set()

    def const(e):
        return isinstance(e, IntLit) or (isinstance(e, Unary) and isinstance(e.arg, IntLit))

    def walk(x, line):
        if isinstance(x, list):
            for y in x:
                walk(y, line)
            return
        if isinstance(x, Stmt):
            for v in vars(x).values():
                walk(v, x.line)
            return
        if not isinstance(x, Expr):
            return
        ln = x.line or line
        if isinstance(x, Binary) and x.op in ("*", "/", "%") and not (
                const(x.right) or (x.op == "*" and const(x.left))):
            t = show(x)
            if t not in seen:
                seen.add(t)
                out.append((t, ln))
        for v in vars(x).values():
            if isinstance(v, (Expr, list)):
                walk(v, ln)

    for c in list(fn.requires) + list(fn.ensures):
        walk(c.expr, c.line)
    walk(fn.body or [], fn.line)
    return out


def diagnose_obligation(prog: Program, fn: Fn, ob: dict, suggest=True) -> dict:
    from . import diagnose as dg
    if fn.status == "pure":
        return diagnose_definition(prog, fn, ob)
    mid, summary = what_failed(ob)
    p = {"function": fn.name, "kind": mid, "line": ob["line"], "clause": ob["text"],
         "summary": f"{fn.name}: {summary}."}
    if ob["status"] == "unknown":
        p["kind"] = "undecided"
        p["summary"] = (f"{fn.name}: the solver could not decide `{ob['text']}` ({ob['kind']}, line {ob['line']}) "
                        f"within its time limit.")
        nl = nonlinear_terms(fn)
        if "exists" in ob["text"] and ("invariant" in ob["kind"] or ob["kind"] == "ensures"):
            p["next_step"] = ("Solvers rarely find the witness of an `exists` by themselves. Keep a ghost "
                              "witness instead: variables that record where it is (e.g. `cl`, the start of the "
                              "current slice), with a plain equality invariant such as `rs(a, cl, i) == cur`; "
                              "set them where the value is set. Then the ensures' `exists` follows from the "
                              "witness at the end.")
            return p
        if suggest and fn.body is not None:
            # an undecided function is slow to re-check, so the search gets a short budget
            sug = dg.suggest_invariants(prog, fn, ob, None, None, max_checks=6, budget_s=20.0, check_ms=1500)
            if sug:
                s0 = sug[0]
                p["suggested_fix"] = {"kind": "add_invariant", "loop_line": s0["loop_line"],
                                      "invariants": s0["add"], "checked": True}
                p["next_step"] = ("Add the suggested invariant: with it every obligation proves (checked).")
                return p
        if nl:
            p["nonlinear"] = nl[:4]
            terms = ", ".join(f"`{t}` (line {ln})" for t, ln in nl[:3])
            p["next_step"] = (
                f"This function multiplies or divides two unknowns ({terms}). Solvers have no complete method "
                f"for that, so inside a loop or next to quantifiers they usually give up. Move each nonlinear "
                f"step into a small loop-free helper whose ensures states the fact (a lemma), and call it just "
                f"before line {ob['line']}: its ensures then becomes a plain fact the solver can use. "
                f"Example: `proved fn divmod_fact(x: int, d: int) -> int requires d > 0 ensures result == x "
                f"ensures x == d * (x / d) + x % d && 0 <= x % d && x % d < d {{ return x; }}`. If it is close, "
                f"`check --timeout-ms 20000` gives the solvers more time.")
        else:
            p["next_step"] = ("Help the solver: add an `assert` of the exact fact it needs just before line "
                              f"{ob['line']} (for a quantified invariant, the instance at the index this step "
                              f"touches, e.g. `assert a[i] != x;`), strengthen a loop invariant, or split the "
                              f"function. `check --timeout-ms 20000` gives the solvers more time.")
        return p
    original = ob.get("counterexample")
    found = dg.smallest_counterexample(prog, fn, ob)
    inputs, state = (found if found else (original, ob.get("state")))
    if inputs is None:
        p["next_step"] = NEXT_PROOF.get(mid, NEXT_REAL.get(mid, ""))
        return p
    outcome = dg.run_once(prog, fn, inputs)
    real = outcome[0] == "violation"
    if not real and original is not None and original != inputs:
        o2 = dg.run_once(prog, fn, original)
        if o2[0] == "violation":                      # the small model is spurious; shrink the real one
            v = o2[1]
            inputs = dg.shrink(prog, fn, original,
                               lambda o: o[0] == "violation" and (o[1].kind, o[1].line) == (v.kind, v.line))
            outcome, state, real = dg.run_once(prog, fn, inputs), ob.get("state"), True
    elif real:
        v = outcome[1]
        smaller = dg.shrink(prog, fn, inputs,
                            lambda o: o[0] == "violation" and (o[1].kind, o[1].line) == (v.kind, v.line), budget=120)
        if smaller != inputs:
            inputs, outcome = smaller, dg.run_once(prog, fn, smaller)
    p["input"] = inputs
    p["input_text"] = fmt_inputs(inputs)
    p["reproduced"] = real
    call = _call_text(fn, inputs)
    kind, val = outcome
    if kind == "returned":
        p["what_happens"] = f"{call} returns {fmt_value(val)}" if fn.ret.name != "void" else f"{call} returns"
        if mid == "ensures" and _clause_holds(prog, fn, ob, inputs, val) is True:
            p["what_happens"] += ", which keeps the promise"
    elif kind in ("violation", "stopped"):
        where = f"line {val.line}" + (f" in '{val.fn}'" if val.fn != fn.name else "")
        p["what_happens"] = f"{call} stops at {where}: {val.kind}: {val.msg}"
        if kind == "stopped":
            p["what_happens"] += " (its effects allow stopping early)"
    else:
        p["what_happens"] = f"{call} did not finish within the step budget"
    if real:
        p["trace"] = dg.trace(prog, fn, inputs)
        p["next_step"] = NEXT_REAL.get(mid, "Fix the code for this input, or rule the input out with a requires.")
    else:
        if state:
            p["prover_state"] = state
            p["prover_state_text"] = fmt_inputs(state)
        p["next_step"] = NEXT_PROOF.get(mid, "The code runs fine on this input; the proof needs a stronger "
                                             "invariant or callee contract.")
        if suggest and fn.body is not None:
            sug = dg.suggest_invariants(prog, fn, ob, state, inputs)
            if sug:
                s = sug[0]
                p["suggested_fix"] = {"kind": "add_invariant", "loop_line": s["loop_line"],
                                      "invariants": s["add"], "checked": True}
    return p


def diagnose_test_failure(prog: Program, fn: Fn, failure: dict, verdict: str) -> dict:
    from . import diagnose as dg
    kind, line = failure["kind"], failure["line"]
    inputs = dg.shrink(prog, fn, failure["input"],
                       lambda o: o[0] == "violation" and (o[1].kind, o[1].line) == (kind, line))
    outcome = dg.run_once(prog, fn, inputs)
    where = f"line {line}" + (f" in '{failure['fn']}'" if failure["fn"] != fn.name else "")
    if verdict == "CONFLICT":
        summary = (f"{fn.name}: it was proved, yet a test broke it ({kind} at {where}); "
                   f"the tools disagree, which needs a look")
    elif verdict == "ASSUMPTION REFUTED":
        summary = f"{fn.name}: it is trusted, but a test broke its contract ({kind} at {where})"
    elif kind == "postcondition":
        summary = f"{fn.name}: a test input breaks its promise on line {line}"
    else:
        summary = f"{fn.name}: a test failed ({kind} at {where})"
    p = {"function": fn.name, "kind": "test_failure", "line": line, "summary": summary + ".",
         "input": inputs, "input_text": fmt_inputs(inputs), "reproduced": True}
    if outcome[0] == "violation":
        p["what_happens"] = f"{_call_text(fn, inputs)} stops at {where}: {outcome[1].kind}: {outcome[1].msg}"
    p["trace"] = dg.trace(prog, fn, inputs)
    p["next_step"] = ("Fix the body for this input, or change the contract if it asks for the wrong thing."
                      if verdict != "CONFLICT" else
                      "Re-run `yor check`; if it repeats, report it: a proof and a test should never disagree.")
    return p


def weak_problem(prog: Program, fn: Fn, t: dict) -> dict:
    """A tested function whose random inputs rarely met its requires."""
    passed, tried = t.get("passed", 0), t.get("attempts", 0)
    gave_up = t.get("gave_up", 0)
    p = {"function": fn.name, "kind": "weak_tests", "line": fn.line,
         "summary": f"{fn.name}: only {passed} test runs passed ({tried} random inputs tried"
                    + (f", {gave_up} too slow or too large to finish" if gave_up else "") + "), fewer than asked, "
                    f"so the verdict is WEAK."}
    if gave_up and gave_up >= passed:
        p["next_step"] = ("Most inputs did not finish: raise the step limit with `--fuel N`, or bound the sizes "
                          "in the requires (e.g. `requires 0 <= n && n <= 1000`).")
    else:
        p["next_step"] = ("Random inputs rarely meet the requires. Write it so the tester can sample from it: "
                          "plain bounds on int parameters (`requires 0 <= n && n <= 100`, `lo <= x && x < hi`), "
                          "and array sizes as `len(a) == len(b)` or `len(a) == n`; the tester draws inputs inside "
                          "such bounds directly. Otherwise loosen the requires, or test a wider function that "
                          "calls this one.")
    return p


def strength_problems(prog: Program, fn: Fn, entry: dict) -> list:
    from . import diagnose as dg
    out = []
    s = entry.get("strength") or {}
    if s.get("requires_satisfiable") == "no":
        out.append({"function": fn.name, "kind": "vacuous", "line": fn.line,
                    "summary": f"{fn.name}: no input can meet its requires, so its proof says nothing.",
                    "next_step": "Loosen the requires: its clauses contradict each other."})
        return out
    if s.get("ensures_trivial") == "yes" and fn.ensures:
        out.append({"function": fn.name, "kind": "promises_nothing", "line": fn.ensures[0].line,
                    "summary": f"{fn.name}: its ensures holds for any result, so it says nothing about what "
                               f"{fn.name} returns.",
                    "next_step": "Write an ensures that relates the result to the inputs."})
        return out
    gaps = [m for m in s.get("mutants") or [] if m["verdict"] == "survived" and m.get("equivalence") == "different"]
    if gaps:
        changes = []
        for m in gaps:
            ins = m.get("differs_on") or {}
            was = ""
            if ins:
                kind, val = dg.run_once(prog, fn, ins)
                if kind == "returned" and fn.ret.name != "void":
                    was = f"; your code returns {fmt_value(val)} there"
            changes.append({"change": m["mutant"].split(": ", 1)[-1], "input": ins,
                            "text": f"{m['mutant'].split(': ', 1)[-1]} behaves differently on {fmt_inputs(ins)}{was}"})
        n = len(changes)
        out.append({"function": fn.name, "kind": "contract_gap", "line": fn.line, "changes": changes,
                    "summary": f"{fn.name}: its contract doesn't pin down what it does: {n} changed "
                               f"bod{'ies' if n > 1 else 'y'} pass{'' if n > 1 else 'es'} every check, yet "
                               f"behave{'' if n > 1 else 's'} differently from yours.",
                    "next_step": "Each line below is a changed program your contract accepts. If the task really "
                                 "allows either answer on that input (e.g. 'return some index'), leave it: done "
                                 "lists it for a human but doesn't block. Otherwise strengthen the ensures so it "
                                 "says what the result must be on inputs like these."})
    if entry.get("verdict") == "PROVED" and not gaps:
        from .verify import ensures_underdetermined
        u = ensures_underdetermined(prog, fn)
        if u:
            ins, r1, r2 = u
            out.append({"function": fn.name, "kind": "underdetermined", "line": fn.ensures[0].line,
                        "input": ins, "input_text": fmt_inputs(ins), "results": [r1, r2],
                        "summary": f"{fn.name}: its ensures allows more than one result for {fmt_inputs(ins)}: "
                                   f"both {fmt_value(r1)} and {fmt_value(r2)} satisfy it.",
                        "next_step": "If the task asks for one exact answer, the ensures is too weak: a wrong "
                                     "program returning the other value would pass too. Strengthen it until "
                                     "only the right result fits. If the task allows any of them (e.g. "
                                     "'some index'), this is fine; done doesn't block on it."})
    return out


# ---------------------------------------------------------------- whole report

def light_check(prog: Program, timeout_ms=4000, cases=100) -> dict:
    """Enough evidence to explain failures when there is no current ledger:
    proofs without the cross-checks, strength checks, tests."""
    from .verify import FnVerifier, requires_satisfiable, ensures_is_trivial
    from .testing import run_tests
    from .gates import ob_dict
    out = {}
    for name, fn in prog.fns.items():
        e = {"claim": fn.status}
        if fn.status == "pure":
            e["verdict"] = "DEFINITION"
            if fn.rec_group:
                from .gates import definition_evidence
                e.update(definition_evidence(prog, name, timeout_ms))
            out[name] = e
            continue
        if fn.status == "proved":
            v = FnVerifier(prog, fn, timeout_ms)
            e["obligations"] = [ob_dict(o) for o in v.run()]
            e["abort_points"] = [ob_dict(o) for o in v.abort_points]
            e["strength"] = {"requires_satisfiable": requires_satisfiable(prog, fn, timeout_ms),
                             "ensures_trivial": ensures_is_trivial(prog, fn, timeout_ms)}
        e["tests"] = run_tests(prog, fn, cases=cases)
        sts = {o["status"] for o in e.get("obligations", [])}
        if "failed" in sts:
            e["verdict"] = "FAILED"
        elif "unknown" in sts:
            e["verdict"] = "UNKNOWN"
        elif fn.status == "proved" and e["strength"]["requires_satisfiable"] == "no":
            e["verdict"] = "VACUOUS"
        elif e["tests"]["failure"] is not None:
            e["verdict"] = {"proved": "CONFLICT", "trusted": "ASSUMPTION REFUTED"}.get(fn.status, "FAILED")
        else:
            e["verdict"] = {"proved": "PROVED", "tested": "TESTED", "trusted": "ASSUMED"}.get(fn.status, "DRAFT")
        out[name] = e
    return {"functions": out, "light": True}


def report(prog: Program, evidence: dict | None = None, only: str | None = None, suggest=True) -> dict:
    """Everything `yor explain` says, as data. `evidence` is a ledger from
    `yor check` (current for this source) or None for a light check."""
    if evidence is None:
        evidence = light_check(prog)
    fns_out = []
    searches = [0]
    for name, fn in prog.fns.items():
        if only and name != only:
            continue
        d = contract_json(prog, fn)
        e = evidence["functions"].get(name, {})
        d["verdict"] = e.get("verdict")
        problems, seen, causes = [], set(), {}
        for ob in e.get("obligations", []):
            key = (ob["kind"], ob["line"], ob["text"])
            if ob["status"] == "proved" or key in seen:
                continue
            seen.add(key)
            p = diagnose_obligation(prog, fn, ob, suggest=suggest and searches[0] < 2)
            searches[0] += 1        # invariant searches are slow; two per report is plenty
            cause = p.get("what_happens") if p.get("reproduced") else None
            if cause and cause in causes:
                # same input, same crash: one root cause, reported once
                causes[cause].setdefault("also_breaks", []).append(p["summary"].split(": ", 1)[1].rstrip("."))
                continue
            if cause:
                causes[cause] = p
            problems.append(p)
        t = e.get("tests") or {}
        if t.get("failure") and not any(p.get("reproduced") for p in problems):
            problems.append(diagnose_test_failure(prog, fn, t["failure"], e.get("verdict")))
        problems += strength_problems(prog, fn, e)
        if e.get("verdict") == "WEAK":
            problems.append(weak_problem(prog, fn, t))
        stops = [o for o in e.get("abort_points", []) if o["status"] == "failed"]
        if stops:
            d["can_stop_at"] = [{"line": o["line"], "what": f"{o['kind']}: {o['text']}",
                                 "input": o.get("counterexample")} for o in stops]
        d["problems"] = problems
        fns_out.append(d)
    return {"light_check": bool(evidence.get("light")), "functions": fns_out,
            "problems": sum(len(f["problems"]) for f in fns_out)}


def render(rep: dict) -> str:
    parts = [_render_contract(f) for f in rep["functions"]]
    probs = [p for f in rep["functions"] for p in f["problems"]]
    light = "  (light check: run `yor check` for full evidence)" if rep["light_check"] else ""
    if not probs:
        parts.append("No problems found." + light)
    else:
        parts.append(f"PROBLEMS ({len(probs)}){light}")
        fixes = {}
        for i, p in enumerate(probs, 1):
            fx_ = p.get("suggested_fix")
            if fx_:
                key = (p["function"], fx_["loop_line"], tuple(fx_["invariants"]))
                if key in fixes:
                    p = dict(p, same_fix_as=fixes[key])
                    p.pop("suggested_fix")
                else:
                    fixes[key] = i
            parts.append(_render_problem(i, p))
    return "\n\n".join(parts)


def _render_contract(f: dict) -> str:
    if f["claim"] == "pure":
        how = "it is true when" if f.get("returns_bool", True) else "it equals"
        kind = "a recursive definition" if f.get("recursive") else "a definition"
        v = f" Verdict: {f['verdict']}." if f.get("verdict") not in (None, "DEFINITION") else ""
        out = f"{f['signature']} is {kind} used by contracts: {how} {f['means']}.{v}"
        if f.get("requires"):
            out += "\n  It may be used only where: " + "; ".join(
                f"{r['english']} [line {r['line']}: {r['text']}]" for r in f["requires"])
        if f.get("terminates_because"):
            out += f"\n  Its recursion stops because {f['terminates_because']}."
        return out
    claim = CLAIM_WORDS.get(f["claim"]) or f"is assumed correct, because: {f.get('trust_reason')}"
    v = f" Verdict: {f['verdict']}." if f.get("verdict") else ""
    lines = [f"{f['signature']} {claim}.{v}"]
    if f["requires"]:
        lines.append("  Callers must make sure that:")
        lines += [f"    - {r['english']}   [line {r['line']}: {r['text']}]" for r in f["requires"]]
    else:
        lines.append("  Anyone may call it with any arguments.")
    if f["ensures"]:
        lines.append("  When it returns:")
        lines += [f"    - {r['english']}   [line {r['line']}: {r['text']}]" for r in f["ensures"]]
    else:
        lines.append("  It promises nothing about its result.")
    for d in f["definitions"]:
        lines.append(f"  where {d['call']} means: {d['means']}.")
    lines.append("  Effects: " + " ".join(f["effects_english"]))
    for s in f.get("can_stop_at", []):
        ins = f" (e.g. {fmt_inputs(s['input'])})" if s.get("input") else ""
        lines.append(f"    can stop at line {s['line']}: {s['what']}{ins}")
    if f.get("terminates_because"):
        lines.append(f"  Its recursion stops because {f['terminates_because']}.")
    return "\n".join(lines)


def _render_problem(i: int, p: dict) -> str:
    lines = [f"{i}. {p['summary']}"]
    if p.get("input_text"):
        lines.append(f"   Smallest input found: {p['input_text']}")
    if p.get("what_happens"):
        lines.append(f"   Running it: {p['what_happens']}.")
    if p.get("prover_state_text"):
        lines.append(f"   The prover's state at that point: {p['prover_state_text']}. "
                     f"No real run reaches it; the annotations just don't rule it out.")
    if p.get("trace"):
        lines.append("   Trace:")
        for t in p["trace"]:
            if t["line"] == 0:
                lines.append(f"     {t['note']}")
            else:
                code = t["code"] if len(t["code"]) <= 38 else t["code"][:35] + "..."
                lines.append(f"     line {t['line']:<4} {code:<40} {t['note']}")
    for x in p.get("also_breaks", []):
        lines.append(f"   The same failing run also explains why {x}.")
    if p.get("next_step"):
        lines.append(f"   Next step: {p['next_step']}")
    for c in p.get("changes", []):
        lines.append(f"     - {c['text']}")
    if p.get("same_fix_as"):
        lines.append(f"   The fix for problem {p['same_fix_as']} closes this one too (checked).")
    fix = p.get("suggested_fix")
    if fix:
        inv = " and ".join(f"`invariant {x}`" for x in fix["invariants"])
        lines.append(f"   Fix that works (checked by re-running the proof): add {inv} to the loop on "
                     f"line {fix['loop_line']}.")
    return "\n".join(lines)
