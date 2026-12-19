"""yor interpreter. Contracts are executable: every requires, ensures,
invariant, decreases, assert, bound and overflow is checked at run time."""
from __future__ import annotations

from .lang import (Program, Fn, IntLit, BoolLit, Var, Result, Steps, Unary, Binary, Index, Len, Call,
                   Quant, ArrLit, ArrRepeat, Let, Assign, AssignIndex, If, While, Return, Assert,
                   Print, ExprStmt, Panic, I64, YorError)

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1


class Violation(Exception):
    """A contract or safety check failed while running."""

    def __init__(self, kind: str, fn: str, line: int, msg: str):
        super().__init__(f"{kind} in '{fn}' at line {line}: {msg}")
        self.kind, self.fn, self.line, self.msg = kind, fn, line, msg


class OutOfFuel(Exception):
    pass


class _Return(Exception):
    def __init__(self, value):
        self.value = value


def ediv(a, b):
    r = a % abs(b)
    return (a - r) // b


def emod(a, b):
    return a % abs(b)


class Interp:
    def __init__(self, prog: Program, fuel: int = 200_000, out=None, check_contracts: bool = True):
        self.prog = prog
        self.fuel = fuel
        self.out = out if out is not None else []
        self.check = check_contracts
        self.depth = 0
        self.steps = [0]      # per active frame: loop iterations + calls so far
        self.deep = [0]       # per active frame: deepest call chain below, in frames

    def tick(self):
        self.fuel -= 1
        if self.fuel <= 0:
            raise OutOfFuel("ran out of steps (possible non-termination)")

    def call(self, name: str, args: list):
        fn = self.prog.fns[name]
        args = [list(a) if isinstance(a, list) else a for a in args]
        env = {p: a for (p, _), a in zip(fn.params, args)}
        if fn.status == "pure":
            return self.ev(fn.pure_body, env, fn)
        if self.check:
            for c in fn.requires:
                if not self.ev(c.expr, env, fn):
                    raise Violation("precondition", fn.name, c.line, f"requires {c.text} is false for {self.fmt(env)}")
        self.depth += 1
        if self.depth > 150:
            raise OutOfFuel("recursion too deep")
        self.steps.append(0)
        self.deep.append(1)
        try:
            local = dict(env)
            try:
                self.block(fn.body, local, fn)
                value = None
            except _Return as r:
                value = r.value
            if self.check:
                renv = dict(env)
                renv["\0result"] = value
                for c in fn.ensures:
                    if not self.ev(c.expr, renv, fn):
                        raise Violation("postcondition", fn.name, c.line,
                                        f"ensures {c.text} is false for {self.fmt(env)}, result = {value}")
                if fn.bound_steps is not None and not self.steps[-1] <= self.ev(fn.bound_steps, env, fn):
                    raise Violation("steps bound", fn.name, fn.line,
                                    f"took {self.steps[-1]} steps, bound is {self.ev(fn.bound_steps, env, fn)}")
                if fn.bound_depth is not None and not self.deep[-1] <= self.ev(fn.bound_depth, env, fn):
                    raise Violation("depth bound", fn.name, fn.line,
                                    f"reached call depth {self.deep[-1]}, bound is {self.ev(fn.bound_depth, env, fn)}")
        finally:
            self.depth -= 1
            mine = self.steps.pop()
            deep = self.deep.pop()
            self.steps[-1] += 1 + mine
            self.deep[-1] = max(self.deep[-1], 1 + deep)
        return value

    # hooks for tracing (see explain.py); they do nothing here
    def on_branch(self, s, taken, env, fn):
        pass

    def on_loop_head(self, s, env, fn):
        pass

    @staticmethod
    def fmt(env):
        return ", ".join(f"{k} = {v}" for k, v in env.items() if not k.startswith("\0"))

    def block(self, stmts, env, fn):
        for s in stmts:
            self.stmt(s, env, fn)

    def stmt(self, s, env, fn):
        self.tick()
        if isinstance(s, (Let, Assign)):
            v = self.ev(s.value, env, fn)
            env[s.name] = list(v) if isinstance(v, list) else v
        elif isinstance(s, AssignIndex):
            arr = env[s.name]
            i = self.ev(s.idx, env, fn)
            v = self.ev(s.value, env, fn)
            if not 0 <= i < len(arr):
                raise Violation("index out of bounds", fn.name, s.line, f"{s.name}[{i}] with length {len(arr)}")
            arr[i] = v
        elif isinstance(s, If):
            c = self.ev(s.cond, env, fn)
            self.on_branch(s, c, env, fn)
            self.block(s.then if c else s.els, env, fn)
        elif isinstance(s, While):
            prev = None
            while True:
                self.tick()
                self.on_loop_head(s, env, fn)
                if self.check:
                    for inv in s.invariants:
                        if not self.ev(inv, env, fn):
                            raise Violation("loop invariant", fn.name, s.line, f"invariant fails with {self.fmt(env)}")
                if not self.ev(s.cond, env, fn):
                    break
                if self.check and s.decreases is not None:
                    m = self.ev(s.decreases, env, fn)
                    if m < 0:
                        raise Violation("termination", fn.name, s.line, f"decreases measure is negative ({m})")
                    if prev is not None and not m < prev:
                        raise Violation("termination", fn.name, s.line, f"decreases measure did not go down ({prev} -> {m})")
                    prev = m
                self.steps[-1] += 1
                self.block(s.body, env, fn)
        elif isinstance(s, Return):
            raise _Return(None if s.value is None else self.ev(s.value, env, fn))
        elif isinstance(s, Assert):
            if self.check and not self.ev(s.cond, env, fn):
                raise Violation("assertion", fn.name, s.line, f"assert fails with {self.fmt(env)}")
        elif isinstance(s, Print):
            v = self.ev(s.value, env, fn)
            self.out.append(self.render(v))
        elif isinstance(s, ExprStmt):
            self.ev(s.expr, env, fn)
        elif isinstance(s, Panic):
            raise Violation("panic", fn.name, s.line, s.message)

    @staticmethod
    def render(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, list):
            return "[" + ", ".join(str(x) for x in v) + "]"
        return str(v)

    def ev(self, e, env, fn):
        if isinstance(e, IntLit):
            return e.value
        if isinstance(e, BoolLit):
            return e.value
        if isinstance(e, Var):
            return env[e.name]
        if isinstance(e, Result):
            return env["\0result"]
        if isinstance(e, Steps):
            return self.steps[-1]
        if isinstance(e, Unary):
            v = self.ev(e.arg, env, fn)
            if e.op == "!":
                return not v
            return self.wrap(-v, e, fn)
        if isinstance(e, Binary):
            op = e.op
            if op == "&&":
                return bool(self.ev(e.left, env, fn)) and bool(self.ev(e.right, env, fn))
            if op == "||":
                return bool(self.ev(e.left, env, fn)) or bool(self.ev(e.right, env, fn))
            if op == "==>":
                return (not self.ev(e.left, env, fn)) or bool(self.ev(e.right, env, fn))
            a, b = self.ev(e.left, env, fn), self.ev(e.right, env, fn)
            if op == "==": return a == b
            if op == "!=": return a != b
            if op == "<": return a < b
            if op == "<=": return a <= b
            if op == ">": return a > b
            if op == ">=": return a >= b
            if op in ("/", "%"):
                if b == 0:
                    raise Violation("division by zero", fn.name, e.line, f"divisor is 0")
                return self.wrap(ediv(a, b) if op == "/" else emod(a, b), e, fn)
            if op == "+": return self.wrap(a + b, e, fn)
            if op == "-": return self.wrap(a - b, e, fn)
            if op == "*": return self.wrap(a * b, e, fn)
        if isinstance(e, Index):
            arr, i = self.ev(e.arr, env, fn), self.ev(e.idx, env, fn)
            if not 0 <= i < len(arr):
                raise Violation("index out of bounds", fn.name, e.line, f"index {i} with length {len(arr)}")
            return arr[i]
        if isinstance(e, Len):
            return len(self.ev(e.arr, env, fn))
        if isinstance(e, Quant):
            lo, hi = self.ev(e.lo, env, fn), self.ev(e.hi, env, fn)
            inner = dict(env)
            for k in range(lo, hi):
                self.tick()
                inner[e.var] = k
                v = bool(self.ev(e.body, inner, fn))
                if e.kind == "forall" and not v:
                    return False
                if e.kind == "exists" and v:
                    return True
            return e.kind == "forall"
        if isinstance(e, ArrLit):
            return [self.ev(x, env, fn) for x in e.elems]
        if isinstance(e, ArrRepeat):
            n = self.ev(e.count, env, fn)
            if n < 0:
                raise Violation("negative array length", fn.name, e.line, f"length {n}")
            return [self.ev(e.value, env, fn)] * n
        if isinstance(e, Call):
            return self.call(e.name, [self.ev(a, env, fn) for a in e.args])
        raise YorError(f"cannot evaluate {type(e).__name__}", e.line)

    def wrap(self, v, e, fn):
        if e.ty == I64 and not I64_MIN <= v <= I64_MAX:
            raise Violation("i64 overflow", fn.name, e.line, f"value {v} does not fit in i64")
        return v
