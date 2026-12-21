"""Property tests: random inputs that meet `requires`, run with every
contract checked at run time. This is yor's 'tested' level of evidence."""
from __future__ import annotations

import random

from .lang import Program, Fn, INT, I64, BOOL, ARR, is_arr, is_struct, Binary, Var, Len, Index, Quant, IntLit, walk_expr, Result, Steps
from .interp import Interp, Violation, OutOfFuel, OutOfHeap, I64_MIN, I64_MAX

# Steps one test run may take. Each input first runs with QUICK_FUEL; one
# that runs out is run again with more, up to DEFAULT_FUEL, while the
# retries of this test run have spent less than RETRY_BUDGET times that
# much. Inputs that never finish (a random n of 10^9 driving a loop) then
# cost little, and inputs that need millions of steps still count.
DEFAULT_FUEL = 5_000_000
# `run` and `call` are runs a person or agent asked for, not random tests: they allow
# ten times as many steps, so a heavy but correct input finishes (about a minute of
# interpreter time) and only a loop that never ends is cut off.
RUN_FUEL = 50_000_000
QUICK_FUEL = 50_000
RETRY_BUDGET = 1
MAX_GEN_LEN = 64       # longest array the generator makes to meet a length bound in requires

# runtime checks that stop the program: allowed where the effect row says panic
ABORTS = {"panic", "i64 overflow", "division by zero", "index out of bounds", "assertion",
          "negative array length", "missing key"}


def allowed_stop(prog: Program, v: Violation) -> bool:
    f = prog.fns.get(v.fn)
    return v.kind in ABORTS and f is not None and bool(f.panic)


TEXT = "abcdefghijklmnopqrstuvwxyz" * 3 + "AEIOUXYZ" + "0123456789" + " " * 6 + ".,!?-'"


def uses_text(prog: Program) -> bool:
    """Does the program write char or string literals? Then its [int]
    inputs are often text, and tests try text-like ones too."""
    return any(t.kind in ("char", "string") for t in _toks(prog.source))


def _toks(src):
    from .lang import lex
    try:
        return [t for t in lex(src) if t.kind in ("char", "string")
                and not _is_message(src, t)]
    except Exception:
        return []


def _is_message(src, t):
    # panic("...") and trusted "..." reasons are not data
    before = src[:t.pos].rstrip()
    return before.endswith("panic(") or before.endswith("trusted")


def gen_value(rng: random.Random, ty, structs=None, text=False, length=None):
    if text and ty == ARR and rng.random() < 0.5:
        n = rng.randint(0, 9) if length is None else length
        return [ord(rng.choice(TEXT)) for _ in range(n)]
    if is_arr(ty) and ty != ARR:
        n = rng.randint(0, 6) if length is None else length
        return [gen_value(rng, ty.elem, structs, text) for _ in range(n)]
    if is_struct(ty):
        return {f: gen_value(rng, t, structs, text) for f, t in structs[ty.sname].fields}
    if ty is not None and ty.name in ("map", "set"):
        from .interp import YMap, YSet
        n = rng.randint(0, 5)
        keys = [rng.random() < 0.5 if ty.key == BOOL else rng.randint(-8, 8) for _ in range(n)]
        if ty.name == "set":
            return YSet(keys)
        return YMap({k: gen_value(rng, ty.elem, structs, text) for k in keys})
    if ty == BOOL:
        return rng.random() < 0.5
    if ty == INT:
        r = rng.random()
        if r < 0.7:
            return rng.randint(-10, 10)
        if r < 0.9:
            return rng.randint(-1000, 1000)
        return rng.randint(-10 ** 9, 10 ** 9)
    if ty == I64:
        r = rng.random()
        if r < 0.6:
            return rng.randint(-10, 10)
        if r < 0.8:
            return rng.randint(-10 ** 6, 10 ** 6)
        return rng.choice([I64_MIN, I64_MAX, I64_MIN + 1, I64_MAX - 1, 0, rng.randint(I64_MIN, I64_MAX)])
    if ty == ARR:
        n = rng.randint(0, 7) if length is None else length
        xs = [rng.randint(-10, 10) for _ in range(n)]
        if rng.random() < 0.4:
            xs.sort()
        return xs
    raise ValueError(ty)


# ---------------------------------------------------------------- inputs that meet requires

def _conjuncts(e):
    if isinstance(e, Binary) and e.op == "&&":
        return _conjuncts(e.left) + _conjuncts(e.right)
    return [e]


FLIP = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "=="}


def requires_bounds(fn: Fn) -> dict:
    """Simple bounds that `requires` puts on parameters, for sampling inputs
    that meet it: {("int", p) or ("len", a): [(op, expr), ...]}, read from
    top-level conjuncts such as `0 <= n`, `n < len(a)`, `len(a) == len(b)`."""
    ints = {p for p, t in fn.params if t in (INT, I64)}
    arrs = {p for p, t in fn.params if is_arr(t)}

    def subject(e):
        if isinstance(e, Var) and e.name in ints:
            return ("int", e.name)
        if isinstance(e, Len) and isinstance(e.arr, Var) and e.arr.name in arrs:
            return ("len", e.arr.name)
        return None

    out = {}
    for c in fn.requires:
        for x in _conjuncts(c.expr):
            _elem_bounds(x, arrs, out)
            if not (isinstance(x, Binary) and x.op in FLIP):
                continue
            for side, other, op in ((x.left, x.right, x.op), (x.right, x.left, FLIP[x.op])):
                key = subject(side)
                if key is None or any(isinstance(y, (Result, Steps)) for y in walk_expr(other)):
                    continue
                out.setdefault(key, []).append((op, other))
    return out


def _elem_bounds(q, arrs, out):
    """`forall k in 0..len(a): lo <= a[k] && a[k] <= hi` bounds every element of a: ("elem", a)."""
    if not (isinstance(q, Quant) and q.kind == "forall" and isinstance(q.lo, IntLit) and q.lo.value == 0
            and isinstance(q.hi, Len) and isinstance(q.hi.arr, Var) and q.hi.arr.name in arrs):
        return
    a, k = q.hi.arr.name, q.var
    for x in _conjuncts(q.body):
        if not (isinstance(x, Binary) and x.op in FLIP):
            continue
        for side, other, op in ((x.left, x.right, x.op), (x.right, x.left, FLIP[x.op])):
            if not (isinstance(side, Index) and isinstance(side.arr, Var) and side.arr.name == a
                    and isinstance(side.idx, Var) and side.idx.name == k):
                continue
            if any(isinstance(y, (Result, Steps)) or (isinstance(y, Var) and y.name in (k, a)) for y in walk_expr(other)):
                continue
            out.setdefault(("elem", a), []).append((op, other))


def _needs(expr):
    return {y.name for y in walk_expr(expr) if isinstance(y, Var)}


def _interval(bounds, env, prog, fn):
    """(lo, hi, exact) from the bounds whose expressions can be evaluated now."""
    lo = hi = exact = None
    for op, e in bounds:
        try:
            v = Interp(prog, fuel=10_000).ev(e, env, fn)
        except Exception:
            continue
        if isinstance(v, bool) or not isinstance(v, int):
            continue
        if op == "==":
            exact = v
        elif op in (">=", ">"):
            v = v if op == ">=" else v + 1
            lo = v if lo is None else max(lo, v)
        else:
            v = v if op == "<=" else v - 1
            hi = v if hi is None else min(hi, v)
    return lo, hi, exact


def _pick(rng, lo, hi, exact):
    if exact is not None:
        return exact
    if lo is not None and hi is not None:
        if hi < lo:
            return None
        if hi - lo <= 40:
            return rng.randint(lo, hi)
        r = rng.random()
        if r < 0.5:
            return rng.randint(lo, lo + 20)
        if r < 0.7:
            return rng.randint(hi - 20, hi)
        return rng.randint(lo, hi)
    if lo is not None:
        return lo + (rng.randint(0, 20) if rng.random() < 0.8 else rng.randint(0, 1000))
    if hi is not None:
        return hi - (rng.randint(0, 20) if rng.random() < 0.8 else rng.randint(0, 1000))
    return None


def gen_inputs(rng, prog: Program, fn: Fn, text: bool, bounds: dict):
    """Random arguments; where `requires` bounds an int parameter or an
    array's length, usually drawn inside those bounds."""
    if not bounds or rng.random() < 0.1:
        return [gen_value(rng, t, prog.structs, text) for _, t in fn.params]
    types = dict(fn.params)
    env, todo = {}, [p for p, _ in fn.params]
    while todo:
        ready = [p for p in todo
                 if all(_needs(e) <= set(env) for _, e in
                        bounds.get(("int", p), []) + bounds.get(("len", p), []) + bounds.get(("elem", p), []))]
        if not ready:
            # bounds refer to each other (len(a) == n, lo <= hi): draw arrays first, then the rest follows
            ready = [next((p for p in todo if is_arr(types[p])), todo[0])]
        p = ready[0]
        todo.remove(p)
        t = types[p]
        v = None
        if t in (INT, I64) and ("int", p) in bounds:
            v = _pick(rng, *_interval(bounds[("int", p)], env, prog, fn))
            if v is not None and t == I64 and not I64_MIN <= v <= I64_MAX:
                v = None
        elif is_arr(t) and (("len", p) in bounds or ("elem", p) in bounds):
            n = None
            if ("len", p) in bounds:
                lo, hi, exact = _interval(bounds[("len", p)], env, prog, fn)
                n = _pick(rng, max(lo or 0, 0), hi if hi is not None else (lo or 0) + 8, exact)
                if n is not None and not 0 <= n <= MAX_GEN_LEN:
                    n = None
            v = gen_value(rng, t, prog.structs, text, length=n) if n is not None or ("len", p) not in bounds else None
            if v is not None and ("elem", p) in bounds and (t == ARR or getattr(t, "elem", None) in (INT, I64)) \
                    and rng.random() < 0.9:
                # every element inside the bounds requires puts on it (sometimes left as drawn, to test the edge)
                iv = _interval(bounds[("elem", p)], env, prog, fn)
                xs = [_pick(rng, *iv) for _ in v]
                if all(x is not None for x in xs):
                    v = xs
        env[p] = v if v is not None else gen_value(rng, t, prog.structs, text)
    return [env[p] for p, _ in fn.params]


def _run(prog, fn, args, fuel, budget):
    """Run once, giving an input that runs out of quick fuel more steps while
    the retry budget (a one-element list, spent in place) lasts. Raises what
    the run raises."""
    first = min(QUICK_FUEL, fuel)
    try:
        Interp(prog, fuel=first).call(fn.name, args)
        return
    except OutOfHeap:
        raise
    except OutOfFuel:
        # a number larger than the whole step limit (a random n of 10^9) can't
        # be counted down within it: such an input is not worth a retry
        hopeless = any(isinstance(a, int) and not isinstance(a, bool) and abs(a) > fuel for a in args)
        if first >= fuel or budget[0] <= 0 or hopeless:
            raise
    for f in (min(fuel, first * 10), fuel):
        if f <= first:
            continue
        budget[0] -= f
        try:
            Interp(prog, fuel=f).call(fn.name, args)
            return
        except OutOfHeap:
            raise
        except OutOfFuel:
            if f >= fuel or budget[0] <= 0:
                raise
        first = f
    raise OutOfFuel("ran out of steps")


def run_tests(prog: Program, fn: Fn, cases: int = 200, max_attempts: int = 5000, seed: int = 1,
              fuel: int = DEFAULT_FUEL):
    """Returns dict(passed, attempts, failure) where failure is None or a dict
    with the input and the violation."""
    rng = random.Random(f"{seed}:{fn.name}")
    passed = attempts = gave_up = stopped = too_big = 0
    seeds = []
    text = uses_text(prog)
    bounds = requires_bounds(fn)
    budget = [RETRY_BUDGET * fuel]
    while passed < cases and attempts < max_attempts:
        attempts += 1
        args = gen_inputs(rng, prog, fn, text, bounds)
        it = Interp(prog, fuel=50_000)
        env = {p: a for (p, _), a in zip(fn.params, args)}
        try:
            if not all(it.ev(c.expr, env, fn) for c in fn.requires):
                continue
        except (Violation, OutOfFuel):
            continue
        try:
            _run(prog, fn, args, fuel, budget)
            passed += 1
            if fn.bound_steps is not None and any(isinstance(a, list) and a for a in args):
                seeds.append(args)
        except Violation as v:
            if allowed_stop(prog, v):
                # the effects allow this early stop: the run is correct, and counted as passing
                passed += 1
                stopped += 1
                continue
            return {"passed": passed, "attempts": attempts, "gave_up": gave_up, "stopped": stopped,
                    "failure": {"input": env, "kind": v.kind, "fn": v.fn, "line": v.line, "message": v.msg}}
        except OutOfHeap:
            # needs more memory than a test run gets: counted apart, never as a pass
            gave_up += 1
            too_big += 1
        except (OutOfFuel, RecursionError):
            # too slow to finish here: says nothing either way, so it is
            # counted apart and never as a pass
            gave_up += 1
    fail = scale_probe(prog, fn, seeds) if seeds else None
    if fail:
        return {"passed": passed, "attempts": attempts, "gave_up": gave_up, "stopped": stopped, "failure": fail}
    out = {"passed": passed, "attempts": attempts, "gave_up": gave_up, "stopped": stopped, "failure": None}
    if too_big:
        out["too_big"] = too_big
    return out


SCALE_FACTORS = (8, 32)
SCALE_MAX_CELLS = 40_000


def scale_probe(prog: Program, fn: Fn, seeds: list):
    """A steps bound is a promise about running time, and random inputs are small enough for a constant to
    hide quadratic work. So for a function with a steps bound, the largest passing inputs are run again with
    every array argument repeated 8 and 32 times (when the larger input still meets requires): work that
    grows faster than the bound shows up there as a failed steps bound."""
    seeds = sorted(seeds, key=lambda a: -sum(len(x) for x in a if isinstance(x, list)))[:6]
    for args in seeds:
        for k in SCALE_FACTORS:
            big = [x * k if isinstance(x, list) else x for x in args]
            if sum(len(x) for x in big if isinstance(x, list)) > SCALE_MAX_CELLS:
                continue
            env = {p: a for (p, _), a in zip(fn.params, big)}
            try:
                it = Interp(prog, fuel=2_000_000)
                if not all(it.ev(c.expr, env, fn) for c in fn.requires):
                    continue
            except (Violation, OutOfFuel):
                continue
            try:
                Interp(prog, fuel=50_000_000).call(fn.name, [list(x) if isinstance(x, list) else x for x in big])
            except Violation as v:
                if v.kind == "steps bound":
                    small = {p: a for (p, _), a in zip(fn.params, args)}
                    return {"input": env, "kind": "steps bound", "fn": v.fn, "line": v.line,
                            "message": (f"{v.msg} on an input {k}x larger than one that passed ({_short(small)}, every "
                                        f"array repeated {k} times): the work grows faster than the bound. A steps "
                                        f"bound counts loop passes and calls, and also arrays copied "
                                        f"(`let b = a;`, an argument the callee changes), arrays built with "
                                        f"[x; n], and quantifiers and pure functions that code evaluates")}
                if not allowed_stop(prog, v):
                    return {"input": env, "kind": v.kind, "fn": v.fn, "line": v.line, "message": v.msg}
            except (OutOfFuel, OutOfHeap, RecursionError):
                continue
    return None


def _short(env):
    s = ", ".join(f"{k} = {v}" for k, v in env.items())
    return s if len(s) <= 120 else s[:120] + "..."


def replay(prog: Program, fn: Fn, inputs: dict):
    """Run one input, as a check on a counterexample from the solver."""
    args = [inputs[p] for p, _ in fn.params]
    try:
        Interp(prog, fuel=1_000_000).call(fn.name, args)
        return {"reproduced": False}
    except Violation as v:
        if allowed_stop(prog, v):
            return {"reproduced": False, "stopped": True, "kind": v.kind, "fn": v.fn, "line": v.line,
                    "message": v.msg}
        return {"reproduced": True, "kind": v.kind, "fn": v.fn, "line": v.line, "message": v.msg}
    except OutOfHeap as o:
        return {"reproduced": False, "too_big": True, "message": str(o)}
    except (OutOfFuel, RecursionError) as o:
        return {"reproduced": True, "kind": "no termination", "fn": fn.name, "line": fn.line, "message": str(o)}
