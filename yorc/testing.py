"""Property tests: random inputs that meet `requires`, run with every
contract checked at run time. This is yor's 'tested' level of evidence."""
from __future__ import annotations

import random

from .lang import Program, Fn, INT, I64, BOOL, ARR, is_arr, is_struct
from .interp import Interp, Violation, OutOfFuel, I64_MIN, I64_MAX

# runtime checks that stop the program: allowed where the effect row says panic
ABORTS = {"panic", "i64 overflow", "division by zero", "index out of bounds", "assertion",
          "negative array length"}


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


def gen_value(rng: random.Random, ty, structs=None, text=False):
    if text and ty == ARR and rng.random() < 0.5:
        n = rng.randint(0, 9)
        return [ord(rng.choice(TEXT)) for _ in range(n)]
    if is_arr(ty) and ty != ARR:
        n = rng.randint(0, 6)
        return [gen_value(rng, ty.elem, structs, text) for _ in range(n)]
    if is_struct(ty):
        return {f: gen_value(rng, t, structs, text) for f, t in structs[ty.sname].fields}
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
        n = rng.randint(0, 7)
        xs = [rng.randint(-10, 10) for _ in range(n)]
        if rng.random() < 0.4:
            xs.sort()
        return xs
    raise ValueError(ty)


def run_tests(prog: Program, fn: Fn, cases: int = 200, max_attempts: int = 5000, seed: int = 1):
    """Returns dict(passed, attempts, failure) where failure is None or a dict
    with the input and the violation."""
    rng = random.Random(f"{seed}:{fn.name}")
    passed = attempts = gave_up = stopped = 0
    text = uses_text(prog)
    while passed < cases and attempts < max_attempts:
        attempts += 1
        args = [gen_value(rng, t, prog.structs, text) for _, t in fn.params]
        it = Interp(prog, fuel=50_000)
        env = {p: a for (p, _), a in zip(fn.params, args)}
        try:
            if not all(it.ev(c.expr, env, fn) for c in fn.requires):
                continue
        except Violation:
            continue
        try:
            Interp(prog, fuel=50_000).call(fn.name, args)
            passed += 1
        except Violation as v:
            if allowed_stop(prog, v):
                # the effects allow this early stop: the run is correct, and counted as passing
                passed += 1
                stopped += 1
                continue
            return {"passed": passed, "attempts": attempts, "gave_up": gave_up, "stopped": stopped,
                    "failure": {"input": env, "kind": v.kind, "fn": v.fn, "line": v.line, "message": v.msg}}
        except (OutOfFuel, RecursionError):
            # too slow to finish here: says nothing either way, so it is
            # counted apart and never as a pass
            gave_up += 1
    return {"passed": passed, "attempts": attempts, "gave_up": gave_up, "stopped": stopped, "failure": None}


def replay(prog: Program, fn: Fn, inputs: dict):
    """Run one input, as a check on a counterexample from the solver."""
    args = [inputs[p] for p, _ in fn.params]
    try:
        Interp(prog, fuel=200_000).call(fn.name, args)
        return {"reproduced": False}
    except Violation as v:
        if allowed_stop(prog, v):
            return {"reproduced": False, "stopped": True, "kind": v.kind, "fn": v.fn, "line": v.line,
                    "message": v.msg}
        return {"reproduced": True, "kind": v.kind, "fn": v.fn, "line": v.line, "message": v.msg}
    except (OutOfFuel, RecursionError) as o:
        return {"reproduced": True, "kind": "no termination", "fn": fn.name, "line": fn.line, "message": str(o)}
