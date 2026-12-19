"""Render contracts as plain English, so a reader who doesn't know the
spec language can still check what a function promises."""
from __future__ import annotations

from .lang import (Program, Fn, IntLit, BoolLit, Var, Result, Unary, Binary, Index, Len, Call, Quant,
                   ArrLit, ArrRepeat, show)

CMP_WORDS = {"==": "equals", "!=": "is not", "<": "is less than", "<=": "is at most",
             ">": "is greater than", ">=": "is at least"}


def noun(e) -> str:
    if isinstance(e, IntLit):
        return str(e.value)
    if isinstance(e, BoolLit):
        return "true" if e.value else "false"
    if isinstance(e, Var):
        return e.name
    if isinstance(e, Result):
        return "the result"
    if isinstance(e, Len):
        return f"the length of {noun(e.arr)}"
    if isinstance(e, Index):
        return f"{show(e.arr)}[{show(e.idx)}]"
    if isinstance(e, Call):
        return f"{e.name}({', '.join(noun(a) for a in e.args)})"
    if isinstance(e, Unary) and e.op == "-":
        return f"minus {noun(e.arg)}"
    if isinstance(e, Binary) and e.op in ("+", "-", "*", "/", "%"):
        return show(e).replace("result", "the result")
    return f"({sentence(e)})"


def sentence(e) -> str:
    if isinstance(e, Binary):
        if e.op in CMP_WORDS:
            return f"{noun(e.left)} {CMP_WORDS[e.op]} {noun(e.right)}"
        if e.op == "&&":
            return f"{sentence(e.left)}, and {sentence(e.right)}"
        if e.op == "||":
            return f"{sentence(e.left)}, or {sentence(e.right)}"
        if e.op == "==>":
            return f"if {sentence(e.left)}, then {sentence(e.right)}"
    if isinstance(e, Unary) and e.op == "!":
        return f"it is not the case that {sentence(e.arg)}"
    if isinstance(e, Quant):
        rng = f"{e.var} from {noun(e.lo)} up to but not including {noun(e.hi)}"
        if e.kind == "forall":
            return f"for every {rng}, {sentence(e.body)}"
        return f"for some {rng}, {sentence(e.body)}"
    if isinstance(e, Call):
        return f"{noun(e)} holds"
    if isinstance(e, BoolLit):
        return "always" if e.value else "never"
    return noun(e)


def conjuncts(e):
    if isinstance(e, Binary) and e.op == "&&":
        return conjuncts(e.left) + conjuncts(e.right)
    return [e]


def explain_fn(fn: Fn) -> str:
    lines = []
    params = ", ".join(f"{p}: {t}" for p, t in fn.params)
    if fn.status == "pure":
        lines.append(f"{fn.name}({params}) is a definition used by contracts: {fn.name} means {sentence(fn.pure_body)}.")
        return "\n".join(lines)
    claim = {"proved": "claims a machine-checked proof",
             "tested": "claims passing property tests",
             "trusted": f"is assumed correct, because: {fn.trust_reason}",
             "draft": "makes no claim yet (draft)"}[fn.status]
    lines.append(f"{fn.name}({params}) {claim}.")
    if fn.io:
        lines.append("  It may print (io).")
    reqs = [c for r in fn.requires for c in conjuncts(r.expr)]
    if reqs:
        lines.append("  Callers must make sure that:")
        lines += [f"    - {sentence(c)}" for c in reqs]
    else:
        lines.append("  Anyone may call it with any arguments.")
    ens = [c for r in fn.ensures for c in conjuncts(r.expr)]
    if ens:
        lines.append("  When it returns:")
        lines += [f"    - {sentence(c)}" for c in ens]
    else:
        tail = " beyond running safely and stopping" if fn.status == "proved" else ""
        lines.append(f"  It promises nothing about its result{tail}.")
    if fn.bound_steps is not None:
        lines.append(f"  It takes at most {noun(fn.bound_steps)} steps (loop iterations plus calls).")
    if fn.bound_depth is not None:
        lines.append(f"  Its calls nest at most {noun(fn.bound_depth)} frames deep.")
    if fn.secret:
        lines.append(f"  Its timing and memory accesses don't depend on: {', '.join(sorted(fn.secret))}.")
    if fn.decreases is not None:
        lines.append(f"  Its recursion stops because {noun(fn.decreases)} goes down on every call and never drops below 0.")
    return "\n".join(lines)


def explain(prog: Program) -> str:
    return "\n\n".join(explain_fn(f) for f in prog.fns.values())
