"""Property tests: random inputs that meet `requires`, run with every
contract checked at run time. This is yor's 'tested' level of evidence."""
from __future__ import annotations

import random

from .lang import Program, Fn, INT, I64, BOOL, ARR
from .interp import Interp, Violation, OutOfFuel, I64_MIN, I64_MAX

# runtime checks that stop the program: allowed where the effect row says panic
ABORTS = {"panic", "i64 overflow", "division by zero", "index out of bounds", "assertion",
          "negative array length"}


def allowed_stop(prog: Program, v: Violation) -> bool:
    f = prog.fns.get(v.fn)
    return v.kind in ABORTS and f is not None and bool(f.panic)


def gen_value(rng: random.Random, ty):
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
    while passed < cases and attempts < max_attempts:
        attempts += 1
        args = [gen_value(rng, t) for _, t in fn.params]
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
