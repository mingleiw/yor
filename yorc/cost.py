"""What a `steps` bound counts besides loop iterations and calls: the work that hides in a line of code.

A `steps <= e` bound is a promise about running time, so it counts every piece of work that grows with the
input, not only loop passes and calls:

  - copying an array that already exists: `let b: [int] = balances;` copies len(balances) elements, and so
    does passing an array to a function that changes its parameter (the callee needs its own copy);
  - building one: `[0; n]` costs n;
  - a quantifier or a pure function evaluated by code (not by a contract): `if valid(b, s) { ... }` with a
    pure `valid` that checks `forall k in 0..len(b): ...` costs len(b) every time the line runs.

Contracts, invariants and asserts stay free: they are specifications, and production runs cap what checking
them may cost separately. The interpreter adds these costs to the steps counter at run time, and the prover
adds the same costs to the steps it proves a bound for (a pure function whose cost it can't bound, one with a
quantifier or recursion, makes a steps bound unprovable where code calls it).
"""
from .lang import Var, Index, Field, Quant, Call, Assign, AssignIndex, AssignPath, walk_expr, walk_stmts



def copies(e):
    """Does binding this expression's value copy data that already exists?"""
    return isinstance(e, (Var, Index, Field))


def costly_pure(prog, name, _seen=None):
    """A pure function whose evaluation takes time that grows with its input: it recurses, or uses a
    quantifier, or calls one that does."""
    fn = prog.fns[name]
    if getattr(fn, "_costly", None) is not None:
        return fn._costly
    seen = _seen or set()
    if name in seen:
        return True
    seen.add(name)
    out = bool(fn.rec_group)
    if not out and fn.pure_body is not None:
        for x in walk_expr(fn.pure_body):
            if isinstance(x, Quant):
                out = True
                break
            if isinstance(x, Call) and prog.fns.get(x.name) is not None and prog.fns[x.name].status == "pure" \
                    and costly_pure(prog, x.name, seen):
                out = True
                break
    if _seen is None or len(seen) == 1:
        fn._costly = out
    return out


def mutated_params(fn):
    """Array parameters the function changes in place (callers pay for the copy it gets)."""
    c = getattr(fn, "_mutated", None)
    if c is not None and c[0] is fn.body:
        return c[1]
    params = {p for p, _ in fn.params}
    out = set()
    for s in walk_stmts(fn.body or []):
        if isinstance(s, (AssignIndex, AssignPath)) and s.name in params:
            out.add(s.name)
    fn._mutated = (fn.body, out)
    return out


def size(v):
    return len(v) if isinstance(v, (list, dict)) else 0
