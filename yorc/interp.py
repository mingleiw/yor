"""yor interpreter. Contracts are executable: every requires, ensures,
invariant, decreases, assert, bound and overflow is checked at run time."""
from __future__ import annotations

import sys

from .lang import (Program, Fn, IntLit, BoolLit, Var, Result, Steps, Unary, Binary, Index, Len, Call,
                   Quant, ArrLit, ArrRepeat, Let, Assign, AssignIndex, If, While, Return, Assert,
                   Print, ExprStmt, Panic, I64, YorError, Field, StructLit, AssignPath, show_path, Cond, Expr, Stmt, SetLit, MapLit, CollOp, is_map)

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1

# Recursive pure functions (executable specs such as sum(a, n)) recurse once
# per element. Each level is a handful of Python frames, so the limit is
# raised well past what PURE_DEPTH allows; deeper recursion is reported as
# "recursion too deep" (out of fuel), never as a Python crash.
PURE_DEPTH = 20_000
# Nested calls of code functions: deep enough for recursive-descent parsers
# and tree walks over every input a spec allows (each level is a few Python
# frames, well inside the raised recursion limit).
CALL_DEPTH = 10_000
if sys.getrecursionlimit() < 200_000:
    sys.setrecursionlimit(200_000)

# The most array elements one run may allocate with [v; n]. A run that asks
# for more stops with OutOfHeap, which tests count as "too large to run
# here" rather than letting a random n of 10^9 exhaust memory.
HEAP_LIMIT = 10_000_000


class YMap:
    """A yor map at run time (a record is a plain dict, so this is not one)."""
    __slots__ = ("d",)

    def __init__(self, items=()):
        self.d = dict(items)

    def __getitem__(self, k):
        return self.d[k]

    def __setitem__(self, k, v):
        self.d[k] = v

    def __contains__(self, k):
        return k in self.d

    def __len__(self):
        return len(self.d)

    def __iter__(self):
        return iter(self.d)

    def __eq__(self, other):
        return isinstance(other, YMap) and self.d == other.d

    def items(self):
        return self.d.items()

    def values(self):
        return self.d.values()

    def pop(self, k, default=None):
        return self.d.pop(k, default)

    def __repr__(self):
        return render(self)


class YSet(set):
    """A yor set at run time."""

    def __repr__(self):
        return render(self)


def from_json(d):
    """json.load's object_hook: tagged sets and maps back to run-time values."""
    if len(d) == 1 and "$set" in d:
        return YSet(d["$set"])
    if len(d) == 1 and "$map" in d:
        return YMap((k, v) for k, v in d["$map"])
    return d


def jsonable(o):
    """json.dump's default for run-time values: sets and maps as tagged lists."""
    if isinstance(o, YSet):
        return {"$set": sorted(o, key=_order)}
    if isinstance(o, YMap):
        return {"$map": [[k, o[k]] for k in sorted(o, key=_order)]}
    raise TypeError(f"Object of type {o.__class__.__name__} is not JSON serializable")


def vcopy(v):
    """A copy of a value: arrays and records are values in yor, so every
    binding, argument and store takes its own copy."""
    if isinstance(v, YMap):
        return YMap({k: vcopy(x) for k, x in v.items()})
    if isinstance(v, YSet):
        return YSet(v)
    if isinstance(v, list):
        if not v or not isinstance(v[0], (list, dict)):
            return list(v)
        return [vcopy(x) for x in v]
    if isinstance(v, dict):
        return {k: vcopy(x) for k, x in v.items()}
    return v




def cells(v):
    """Roughly how many slots a value takes."""
    if isinstance(v, YSet):
        return 1 + len(v)
    if isinstance(v, list):
        return 1 + (len(v) * cells(v[0]) if v else 0)
    if isinstance(v, YMap):
        return 1 + sum(1 + cells(x) for x in v.values())
    if isinstance(v, dict):
        return 1 + sum(cells(x) for x in v.values())
    return 1


def charge(it, n, v):
    """[v; n] builds n copies of v: count every slot of them against the same
    heap limit as `alloc` (which counts only n), so a grid [[0; m]; n] counts
    n * m."""
    used = getattr(it, "cells", 0) + n * cells(v)
    if used > HEAP_LIMIT:
        raise OutOfHeap(f"a run builds more than {HEAP_LIMIT:,} array slots (the interpreter's heap limit)")
    it.cells = used


def put_line(out, piece, join):
    """A printed value: a new line, or (join) the rest of the line that print(a, b, ...) started."""
    if join and out:
        out[-1] = out[-1] + " " + piece
    else:
        out.append(piece)


def text_of(codes):
    """print_text: character codes as text; a code that is no character prints as \\u{n}."""
    out = []
    for c in codes:
        out.append(chr(c) if 0 <= c <= 0x10FFFF and not 0xD800 <= c <= 0xDFFF else f"\\u{{{c}}}")
    return "".join(out)


def _order(k):
    return (k is True, k) if isinstance(k, bool) else (False, k)


def coll_op(op, c, k):
    if op == "push":
        out = vcopy(c)
        out.append(vcopy(k))
        return out
    if op == "add":
        out = YSet(c)
        out.add(k)
        return out
    if isinstance(c, YMap):
        out = vcopy(c)
        out.pop(k, None)
        return out
    out = YSet(c)
    out.discard(k)
    return out


_SECRET_CACHE = {}


def _secret_names(fn):
    if fn is None or not getattr(fn, "secret", None) or getattr(fn, "leak", False):
        return frozenset()
    hit = _SECRET_CACHE.get(id(fn))
    if hit is not None and hit[0] is fn:
        return hit[1]
    from .lang import secret_seed, _tainted, walk_stmts, Let, Assign, AssignIndex, AssignPath
    t = secret_seed(fn)
    stmts = list(walk_stmts(fn.body or []))
    changed = True
    while changed:
        changed = False
        for st in stmts:
            if isinstance(st, (Let, Assign, AssignIndex, AssignPath)) and st.name not in t:
                parts = [st.value] + ([st.idx] if isinstance(st, AssignIndex) else []) + (
                    [p for p in st.path if not isinstance(p, str)] if isinstance(st, AssignPath) else [])
                if any(_tainted(x, t, None) for x in parts):
                    t.add(st.name)
                    changed = True
    names = frozenset(t)
    _SECRET_CACHE[id(fn)] = (fn, names)
    return names


def render(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, YSet):
        return "{" + ", ".join(render(x) for x in sorted(v, key=_order)) + "}"
    if isinstance(v, YMap):
        return "{" + ", ".join(f"{render(k)}: {render(v[k])}" for k in sorted(v, key=_order)) + "}"
    if isinstance(v, list):
        return "[" + ", ".join(render(x) for x in v) + "]"
    if isinstance(v, dict):
        return "{ " + ", ".join(f"{k}: {render(x)}" for k, x in v.items()) + " }"
    return str(v)


def store_path(fn, line, name, root, path_vals, v):
    """Write v at root[path] in place (root is a local's own copy)."""
    cur = root
    for k, step in enumerate(path_vals):
        last = k == len(path_vals) - 1
        if isinstance(step, tuple):          # ("field", name)
            if last:
                cur[step[1]] = v
            else:
                cur = cur[step[1]]
        elif isinstance(cur, YMap):
            if last:
                cur[step] = v
            else:
                if step not in cur:
                    raise Violation("missing key", fn.name, line, f"key {render(step)} is not in {name}")
                cur = cur[step]
        else:
            if not 0 <= step < len(cur):
                raise Violation("index out of bounds", fn.name, line,
                                f"index {step} with length {len(cur)} in {name}")
            if last:
                cur[step] = v
            else:
                cur = cur[step]


class Violation(Exception):
    """A contract or safety check failed while running."""

    def __init__(self, kind: str, fn: str, line: int, msg: str):
        super().__init__(f"{kind} in '{fn}' at line {line}: {msg}")
        self.kind, self.fn, self.line, self.msg = kind, fn, line, msg


class OutOfFuel(Exception):
    pass


class OutOfHeap(OutOfFuel):
    """A run allocated more array elements than the interpreter's heap limit."""


class _Return(Exception):
    def __init__(self, value):
        self.value = value


def ediv(a, b):
    r = a % abs(b)
    return (a - r) // b


def emod(a, b):
    return a % abs(b)


def _mark_expr(e):
    """Flag every node of a contract expression: there i64 arithmetic is
    mathematical (never overflows), exactly as the prover reads it."""
    if isinstance(e, Expr):
        e._math = True
        for v in vars(e).values():
            if isinstance(v, Expr):
                _mark_expr(v)
            elif isinstance(v, list):
                for x in v:
                    _mark_expr(x)


def _mark_stmts(stmts):
    for s in stmts or ():
        if not isinstance(s, Stmt):
            continue
        if isinstance(s, Assert):
            _mark_expr(s.cond)
        for inv in getattr(s, "invariants", None) or ():
            _mark_expr(inv.expr if hasattr(inv, "expr") else inv)
        if hasattr(s, "decreases"):
            _mark_expr(s.decreases)
        for v in vars(s).values():          # bodies of if / while / for
            if isinstance(v, list) and v and isinstance(v[0], Stmt):
                _mark_stmts(v)


_UNMARKED = object()


def mark_spec(prog):
    """Contracts, invariants, asserts, measures and pure bodies are
    specifications: the prover reads their arithmetic as mathematical
    integers, so run-time checks of them must too (otherwise a correct
    proof meets a test that "overflows" in the ensures: a false CONFLICT)."""
    for fn in prog.fns.values():
        if getattr(fn, "_spec_marked", _UNMARKED) is fn.body:
            continue      # (a pure fn's body is None, so the default must not be None)
        for c in list(fn.requires) + list(fn.ensures):
            _mark_expr(c.expr)
        for x in (fn.decreases, fn.pure_body, fn.bound_steps, fn.bound_depth):
            _mark_expr(x)
        _mark_stmts(fn.body)
        fn._spec_marked = fn.body


class TreeInterp:
    no_invariants = False       # set to run with every contract but loop invariants checked
    # "all": check loop invariants before every iteration (test, done, next, mutation testing).
    # "sparse": check them before iterations 0, 1, 2, 4, 8, ... and when the loop exits (run, call): a
    # quantified invariant costs O(len) to check, so checking it every time would turn a linear loop into a
    # quadratic one in production; sparse checking costs O(len * log(iterations)).
    invariant_checks = "all"
    ct = 0          # > 0 while running a function with secret parameters (constant-time contract checks)
    unchecked = 0   # contract checks skipped in a production run because they cost too much (see contract_budget)

    """The reference interpreter: walks the AST directly. `Interp` below
    runs the same semantics from closures compiled once per node, and
    tests/test_speed.py checks the two agree, fuel counts included."""

    def __init__(self, prog: Program, fuel: int = 200_000, out=None, check_contracts: bool = True,
                 heap: int = HEAP_LIMIT):
        self.prog = prog
        self.fuel = fuel
        self.heap = heap      # array elements this run may still allocate
        self.pdepth = 0       # nesting of pure calls
        # results of recursive pure calls, keyed by the identity of array and
        # record arguments (kept alive in the entry) and the value of scalars;
        # cleared whenever a value is changed in place. Without it a loop
        # invariant such as `s == sum(a, i)` would cost O(n^2) to check.
        self.memo = {}
        self.out = out if out is not None else []
        self.check = check_contracts
        self.depth = 0
        self.steps = [0]      # per active frame: loop iterations + calls + hidden work (see cost.py) so far
        self.costing = 0      # inside a quantifier or pure call whose work is being added to steps
        self.frame_fuel = []  # per active frame: fuel when its body started
        self.cspent = []      # per active frame: fuel its capped contract checks have used (production runs)
        self.deep = [0]       # per active frame: deepest call chain below, in frames
        mark_spec(prog)

    def contract_budget(self):
        """In a production run ("sparse"), checking a function's ensures or a loop invariant may cost at most
        4 times the steps the function itself has taken so far (plus 2000): a contract written as an
        executable specification (a brute-force reference, nested quantifiers) must not turn linear code into
        quadratic code. Checks that would cost more are skipped, and counted in `unchecked`. requires are
        always checked in full (they are the caller-facing rules). Test runs ("all") check everything."""
        if self.invariant_checks != "sparse":
            return None
        start = self.frame_fuel[-1] if self.frame_fuel else self.fuel
        spent = self.cspent[-1] if self.cspent else 0
        # cumulative per frame: what earlier checks in this frame cost comes out of the same allowance
        own = max(0, start - self.fuel - spent)
        return max(0, 4 * own + 2000 - spent)

    def bounded(self, f, budget):
        """Run check f within budget[0] steps (None: no limit). Returns its truth value, or None when the
        budget ran out (the steps it used are still charged)."""
        if budget[0] is None:
            return bool(f())
        real = self.fuel
        lim = min(real, budget[0])
        self.fuel = lim
        try:
            return bool(f())
        except OutOfFuel:
            if lim < real:
                self.unchecked += 1
                return None
            raise
        finally:
            used = lim - self.fuel
            budget[0] -= used
            self.fuel = real - used
            if self.cspent:
                self.cspent[-1] += used

    def tick(self):
        self.fuel -= 1
        if self.fuel <= 0:
            raise OutOfFuel("ran out of steps (possible non-termination)")

    def alloc(self, n, fn, line):
        self.heap -= n
        if self.heap < 0:
            raise OutOfHeap(f"'{fn.name}' at line {line} allocates more than {HEAP_LIMIT:,} array elements in one "
                            f"run (the interpreter's heap limit)")

    def call(self, name: str, args: list):
        fn = self.prog.fns[name]
        host = getattr(fn, "host", None)
        if host:
            self.tick()
            if host == "clock":
                import time as _t
                return _t.perf_counter_ns()
            if host == "random":
                import random as _r
                if args[0] < 1:
                    raise Violation("precondition", "random", 0, f"requires n >= 1 is false for n = {args[0]}")
                return _r.randrange(args[0])
            return 200      # http_post: no connection is made here
        if fn.status == "pure":
            # a pure function can't change its arguments, so they are not copied
            if fn.rec_group:
                key = (name,) + tuple(id(a) if isinstance(a, (list, dict, set, YMap)) else a for a in args)
                hit = self.memo.get(key)
                if hit is not None:
                    self.tick()
                    return hit[0]
                v = self._pure(fn, name, args)
                if len(self.memo) > 200_000:
                    self.memo.clear()
                self.memo[key] = (v, args)
                return v
            return self._pure(fn, name, args)
        # Parameters are read-only (the checker refuses writes to them) and every binding, store and push takes
        # its own copy, so a call shares the caller's arrays instead of copying them.
        env = {p: a for (p, _), a in zip(fn.params, args)}
        # In a function with secret parameters, run-time checks of contracts must not reveal the secret
        # through timing: quantifiers then visit every index instead of stopping at the first false one.
        ct = bool(_secret_names(fn))
        self.ct += ct
        try:
            if self.check:
                # A call from outside (depth 0) always checks every requires: they are the caller-facing rules.
                # In a production run, a call made by yor code checks its callee's requires within the same
                # budget as an ensures (4x the caller's steps so far, plus 2000): the caller's own contract
                # and tests vouch for it, and a quantified requires checked on every pass of a loop would
                # otherwise turn a linear loop quadratic.
                budget = [self.contract_budget() if self.depth > 0 else None]
                for c in fn.requires:
                    ok = self.bounded(lambda: self.ev(c.expr, env, fn), budget)
                    if ok is None:
                        break
                    if not ok:
                        raise Violation("precondition", fn.name, c.line, f"requires {c.text} is false for {self.fmt(env, fn)}")
            return self._call_body(fn, env)
        finally:
            self.ct -= ct

    def _pure(self, fn, name, args):
        env = {p: a for (p, _), a in zip(fn.params, args)}
        if fn.rec_group:
            self.tick()         # only recursion can make a pure call run long
        if self.check:
            for c in fn.requires:
                if not self.ev(c.expr, env, fn):
                    raise Violation("precondition", fn.name, c.line,
                                    f"requires {c.text} is false for {self.fmt(env, fn)}")
        if self.pdepth >= PURE_DEPTH:
            raise OutOfFuel(f"recursion too deep in pure '{name}' (more than {PURE_DEPTH} nested calls)")
        self.pdepth += 1
        try:
            return self.ev(fn.pure_body, env, fn)
        finally:
            self.pdepth -= 1

    def _call_body(self, fn, env):
        self.depth += 1
        if self.depth > CALL_DEPTH:
            raise OutOfFuel(f"recursion too deep (more than {CALL_DEPTH:,} nested calls)")
        self.steps.append(0)
        self.deep.append(1)
        self.frame_fuel.append(self.fuel)
        self.cspent.append(0)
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
                budget = [self.contract_budget()]
                for c in fn.ensures:
                    ok = self.bounded(lambda: self.ev(c.expr, renv, fn), budget)
                    if ok is None:
                        break           # production run: this check would cost more than the code it checks
                    if not ok:
                        raise Violation("postcondition", fn.name, c.line,
                                        f"ensures {c.text} is false for {self.fmt(env, fn)}, result = {render(value)}")
                if fn.bound_steps is not None and not self.steps[-1] <= self.ev(fn.bound_steps, env, fn):
                    raise Violation("steps bound", fn.name, fn.line,
                                    f"took {self.steps[-1]} steps, bound is {self.ev(fn.bound_steps, env, fn)}")
                if fn.bound_depth is not None and not self.deep[-1] <= self.ev(fn.bound_depth, env, fn):
                    raise Violation("depth bound", fn.name, fn.line,
                                    f"reached call depth {self.deep[-1]}, bound is {self.ev(fn.bound_depth, env, fn)}")
        finally:
            self.depth -= 1
            self.frame_fuel.pop()
            self.cspent.pop()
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
    def fmt(env, fn=None):
        """Values for an error message. Secret parameters, and variables that
        hold data derived from them, are never shown (unless the function's
        effects allow `leak`): a failed check must not reveal a secret."""
        hidden = _secret_names(fn)
        return ", ".join(f"{k} = <secret>" if k in hidden else f"{k} = {render(v)}"
                         for k, v in env.items() if not k.startswith("\0"))

    def block(self, stmts, env, fn):
        for s in stmts:
            self.stmt(s, env, fn)

    def stmt(self, s, env, fn):
        self.tick()
        if isinstance(s, (Let, Assign)):
            v = self.ev(s.value, env, fn)
            if copies(s.value):
                self.steps[-1] += size(v)
            env[s.name] = vcopy(v)
        elif isinstance(s, AssignIndex) and isinstance(env[s.name], YMap):
            k = self.ev(s.idx, env, fn)
            env[s.name][k] = vcopy(self.ev(s.value, env, fn))
            if self.memo:
                self.memo.clear()
        elif isinstance(s, AssignIndex):
            arr = env[s.name]
            i = self.ev(s.idx, env, fn)
            v = self.ev(s.value, env, fn)
            if not 0 <= i < len(arr):
                raise Violation("index out of bounds", fn.name, s.line, f"{s.name}[{i}] with length {len(arr)}")
            arr[i] = vcopy(v)
            if self.memo:
                self.memo.clear()
        elif isinstance(s, AssignPath):
            steps = [("field", p) if isinstance(p, str) else self.ev(p, env, fn) for p in s.path]
            v = self.ev(s.value, env, fn)
            if self.memo:
                self.memo.clear()
            store_path(fn, s.line, show_path(s.name, s.path), env[s.name], steps, vcopy(v))
        elif isinstance(s, If):
            c = self.ev(s.cond, env, fn)
            self.on_branch(s, c, env, fn)
            self.block(s.then if c else s.els, env, fn)
        elif isinstance(s, While):
            prev = None
            k = 0
            sparse = self.invariant_checks == "sparse"
            while True:
                self.tick()
                self.on_loop_head(s, env, fn)
                go = self.ev(s.cond, env, fn) if sparse else None
                if self.check and not self.no_invariants and (not sparse or not go or k & (k - 1) == 0):
                    budget = [self.contract_budget()]
                    for inv in s.invariants:
                        ok = self.bounded(lambda: self.ev(inv, env, fn), budget)
                        if ok is None:
                            break
                        if not ok:
                            raise Violation("loop invariant", fn.name, s.line, f"invariant fails with {self.fmt(env, fn)}")
                k += 1
                if not (go if sparse else self.ev(s.cond, env, fn)):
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
                raise Violation("assertion", fn.name, s.line, f"assert fails with {self.fmt(env, fn)}")
        elif isinstance(s, Print):
            v = self.ev(s.value, env, fn)
            put_line(self.out, text_of(v) if s.text else self.render(v), s.join)
        elif isinstance(s, ExprStmt):
            self.ev(s.expr, env, fn)
        elif isinstance(s, Panic):
            raise Violation("panic", fn.name, s.line, s.message)

    @staticmethod
    def render(v):
        return render(v)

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
            if op == "in": return a in b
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
            if isinstance(arr, YMap):
                if i not in arr:
                    raise Violation("missing key", fn.name, e.line, f"key {render(i)} is not in the map")
                return arr[i]
            if not 0 <= i < len(arr):
                raise Violation("index out of bounds", fn.name, e.line, f"index {i} with length {len(arr)}")
            return arr[i]
        if isinstance(e, Len):
            return len(self.ev(e.arr, env, fn))
        if isinstance(e, Field):
            return self.ev(e.obj, env, fn)[e.name]
        if isinstance(e, SetLit):
            return (YMap() if is_map(e.ty) else YSet()) if not e.elems else YSet(self.ev(x, env, fn) for x in e.elems)
        if isinstance(e, MapLit):
            out = YMap()
            for k, x in zip(e.keys, e.values):
                out[self.ev(k, env, fn)] = vcopy(self.ev(x, env, fn))
            return out
        if isinstance(e, CollOp):
            c, k = self.ev(e.coll, env, fn), self.ev(e.key, env, fn)
            return coll_op(e.op, c, k)
        if isinstance(e, Cond):
            return self.ev(e.then if self.ev(e.cond, env, fn) else e.els, env, fn)
        if isinstance(e, StructLit):
            vals = {n: vcopy(self.ev(x, env, fn)) for n, x in zip(e.names, e.values)}
            return {f: vals[f] for f, _ in self.prog.structs[e.sname].fields}
        if isinstance(e, Quant):
            if getattr(e, "_math", False) or self.costing:
                return self._quant(e, env, fn)
            f0 = self.fuel
            self.costing += 1
            try:
                return self._quant(e, env, fn)
            finally:
                self.costing -= 1
                self.steps[-1] += f0 - self.fuel    # a quantifier run by code costs its iterations
        if isinstance(e, ArrLit):
            return [vcopy(self.ev(x, env, fn)) for x in e.elems]
        if isinstance(e, ArrRepeat):
            n = self.ev(e.count, env, fn)
            if n < 0:
                raise Violation("negative array length", fn.name, e.line, (f"length {n}" if not _secret_names(fn) else "negative length"))
            self.alloc(n, fn, e.line)
            if not getattr(e, "_math", False):
                self.steps[-1] += n
            v = self.ev(e.value, env, fn)
            charge(self, n, v)
            if isinstance(v, (list, dict)):
                return [vcopy(v) for _ in range(n)]
            return [v] * n
        if isinstance(e, Call):
            if not getattr(e, "_math", False) and not self.costing and self.prog.fns[e.name].status == "pure":
                f0 = self.fuel
                self.costing += 1
                try:
                    v = self.call(e.name, [self.ev(a, env, fn) for a in e.args])
                finally:
                    self.costing -= 1
                    self.steps[-1] += f0 - self.fuel   # code that evaluates a pure function pays its work
            else:
                v = self.call(e.name, [self.ev(a, env, fn) for a in e.args])
            # a pure body is mathematics; its i64 result must still fit where code uses it
            return self.wrap(v, e, fn) if getattr(e, "ty", None) == I64 else v
        raise YorError(f"cannot evaluate {type(e).__name__}", e.line)

    def _quant(self, e, env, fn):
        lo, hi = self.ev(e.lo, env, fn), self.ev(e.hi, env, fn)
        inner = dict(env)
        acc = e.kind == "forall"
        for k in range(lo, hi):
            self.tick()
            inner[e.var] = k
            v = bool(self.ev(e.body, inner, fn))
            if e.kind == "forall" and not v:
                if not self.ct:
                    return False
                acc = False
            if e.kind == "exists" and v:
                if not self.ct:
                    return True
                acc = True
        return acc

    def wrap(self, v, e, fn):
        if e.ty == I64 and not getattr(e, "_math", False) and not I64_MIN <= v <= I64_MAX:
            raise Violation("i64 overflow", fn.name, e.line, (f"value {v} does not fit in i64" if not _secret_names(fn) else "a value does not fit in i64"))
        return v


# ---------------------------------------------------------------- compiled

import weakref                                         # noqa: E402
from .cost import copies, size, mutated_params      # noqa: E402

_COMPILED = weakref.WeakKeyDictionary()    # AST node or Fn -> closure(s); copies of a node compile anew


def _fuel(it):
    it.fuel -= 1
    if it.fuel <= 0:
        raise OutOfFuel("ran out of steps (possible non-termination)")


def _cx(e):
    f = _COMPILED.get(e)
    if f is None:
        f = _COMPILED[e] = _compile_expr(e)
    return f


def _cs(s):
    f = _COMPILED.get(s)
    if f is None:
        f = _COMPILED[s] = _compile_stmt(s)
    return f


def _cblock(stmts):
    """Closures for a statement list, rebuilt if the list was changed."""
    fs = tuple(_cs(s) for s in stmts)

    def run(it, env, fn):
        for f in fs:
            f(it, env, fn)
    return run


def _ovf(e, v, fn):
    raise Violation("i64 overflow", fn.name, e.line, (f"value {v} does not fit in i64" if not _secret_names(fn) else "a value does not fit in i64"))


def _compile_expr(e):
    if isinstance(e, (IntLit, BoolLit)):
        v = e.value
        return lambda it, env, fn: v
    if isinstance(e, Var):
        n = e.name
        return lambda it, env, fn: env[n]
    if isinstance(e, Result):
        return lambda it, env, fn: env["\0result"]
    if isinstance(e, Steps):
        return lambda it, env, fn: it.steps[-1]
    i64 = getattr(e, "ty", None) == I64 and not getattr(e, "_math", False)
    if isinstance(e, Unary):
        a = _cx(e.arg)
        if e.op == "!":
            return lambda it, env, fn: not a(it, env, fn)
        if i64:
            def neg(it, env, fn):
                v = -a(it, env, fn)
                if not I64_MIN <= v <= I64_MAX:
                    _ovf(e, v, fn)
                return v
            return neg
        return lambda it, env, fn: -a(it, env, fn)
    if isinstance(e, Binary):
        op, l, r = e.op, _cx(e.left), _cx(e.right)
        if op == "&&":
            return lambda it, env, fn: bool(l(it, env, fn)) and bool(r(it, env, fn))
        if op == "||":
            return lambda it, env, fn: bool(l(it, env, fn)) or bool(r(it, env, fn))
        if op == "==>":
            return lambda it, env, fn: (not l(it, env, fn)) or bool(r(it, env, fn))
        if op == "in":
            return lambda it, env, fn: l(it, env, fn) in r(it, env, fn)
        cmp = {"==": lambda a, b: a == b, "!=": lambda a, b: a != b, "<": lambda a, b: a < b,
               "<=": lambda a, b: a <= b, ">": lambda a, b: a > b, ">=": lambda a, b: a >= b}
        if op in cmp:
            if op == "<":
                return lambda it, env, fn: l(it, env, fn) < r(it, env, fn)
            if op == "<=":
                return lambda it, env, fn: l(it, env, fn) <= r(it, env, fn)
            if op == "==":
                return lambda it, env, fn: l(it, env, fn) == r(it, env, fn)
            c = cmp[op]
            return lambda it, env, fn: c(l(it, env, fn), r(it, env, fn))
        arith = {"+": lambda a, b: a + b, "-": lambda a, b: a - b, "*": lambda a, b: a * b}
        if op in ("/", "%"):
            div = ediv if op == "/" else emod

            def dv(it, env, fn):
                a, b = l(it, env, fn), r(it, env, fn)
                if b == 0:
                    raise Violation("division by zero", fn.name, e.line, "divisor is 0")
                v = div(a, b)
                if i64 and not I64_MIN <= v <= I64_MAX:
                    _ovf(e, v, fn)
                return v
            return dv
        if op in arith:
            if not i64:
                if op == "+":
                    return lambda it, env, fn: l(it, env, fn) + r(it, env, fn)
                if op == "-":
                    return lambda it, env, fn: l(it, env, fn) - r(it, env, fn)
                return lambda it, env, fn: l(it, env, fn) * r(it, env, fn)
            f = arith[op]

            def ar(it, env, fn):
                v = f(l(it, env, fn), r(it, env, fn))
                if not I64_MIN <= v <= I64_MAX:
                    _ovf(e, v, fn)
                return v
            return ar

        def bad(it, env, fn):
            l(it, env, fn), r(it, env, fn)
            raise YorError(f"cannot evaluate {type(e).__name__}", e.line)
        return bad
    if isinstance(e, Index):
        ga, gi = _cx(e.arr), _cx(e.idx)

        def idx(it, env, fn):
            arr, i = ga(it, env, fn), gi(it, env, fn)
            if isinstance(arr, YMap):
                if i not in arr:
                    raise Violation("missing key", fn.name, e.line, f"key {render(i)} is not in the map")
                return arr[i]
            if not 0 <= i < len(arr):
                raise Violation("index out of bounds", fn.name, e.line, f"index {i} with length {len(arr)}")
            return arr[i]
        return idx
    if isinstance(e, Len):
        ga = _cx(e.arr)
        return lambda it, env, fn: len(ga(it, env, fn))
    if isinstance(e, Field):
        go, fname = _cx(e.obj), e.name
        return lambda it, env, fn: go(it, env, fn)[fname]
    if isinstance(e, (SetLit, MapLit, CollOp)):
        return lambda it, env, fn: TreeInterp.ev(it, e, env, fn)
    if isinstance(e, Cond):
        gc, ga, gb = _cx(e.cond), _cx(e.then), _cx(e.els)
        return lambda it, env, fn: ga(it, env, fn) if gc(it, env, fn) else gb(it, env, fn)
    if isinstance(e, StructLit):
        gs = {n: _cx(x) for n, x in zip(e.names, e.values)}
        sname = e.sname

        def mk(it, env, fn):
            vals = {n: vcopy(g(it, env, fn)) for n, g in gs.items()}
            return {f: vals[f] for f, _ in it.prog.structs[sname].fields}
        return mk
    if isinstance(e, Quant):
        glo, ghi, body, var, forall = _cx(e.lo), _cx(e.hi), _cx(e.body), e.var, e.kind == "forall"

        def q(it, env, fn):
            lo, hi = glo(it, env, fn), ghi(it, env, fn)
            inner = dict(env)
            acc = forall
            for k in range(lo, hi):
                _fuel(it)
                inner[var] = k
                v = bool(body(it, inner, fn))
                if forall and not v:
                    if not it.ct:
                        return False
                    acc = False
                if not forall and v:
                    if not it.ct:
                        return True
                    acc = True
            return acc
        if getattr(e, "_math", False):
            return q

        def qc(it, env, fn):
            if it.costing:
                return q(it, env, fn)
            f0 = it.fuel
            it.costing += 1
            try:
                return q(it, env, fn)
            finally:
                it.costing -= 1
                it.steps[-1] += f0 - it.fuel      # a quantifier run by code costs its iterations
        return qc
    if isinstance(e, ArrLit):
        gs = [_cx(x) for x in e.elems]
        return lambda it, env, fn: [vcopy(g(it, env, fn)) for g in gs]
    if isinstance(e, ArrRepeat):
        gc, gv = _cx(e.count), _cx(e.value)
        code = not getattr(e, "_math", False)

        def rep(it, env, fn):
            n = gc(it, env, fn)
            if n < 0:
                raise Violation("negative array length", fn.name, e.line, (f"length {n}" if not _secret_names(fn) else "negative length"))
            it.alloc(n, fn, e.line)
            if code:
                it.steps[-1] += n
            v = gv(it, env, fn)
            charge(it, n, v)
            if isinstance(v, (list, dict)):
                return [vcopy(v) for _ in range(n)]
            return [v] * n
        return rep
    if isinstance(e, Call):
        name, gs = e.name, [_cx(a) for a in e.args]
        if not getattr(e, "_math", False):
            def callc(it, env, fn):
                if it.costing or it.prog.fns[name].status != "pure":
                    v = it.call(name, [g(it, env, fn) for g in gs])
                else:
                    f0 = it.fuel
                    it.costing += 1
                    try:
                        v = it.call(name, [g(it, env, fn) for g in gs])
                    finally:
                        it.costing -= 1
                        it.steps[-1] += f0 - it.fuel   # code that evaluates a pure function pays its work
                if i64 and not I64_MIN <= v <= I64_MAX:
                    _ovf(e, v, fn)
                return v
            return callc
        if i64:
            # a pure body is mathematics; its i64 result must still fit where code uses it
            def call64(it, env, fn):
                v = it.call(name, [g(it, env, fn) for g in gs])
                if not I64_MIN <= v <= I64_MAX:
                    _ovf(e, v, fn)
                return v
            return call64
        return lambda it, env, fn: it.call(name, [g(it, env, fn) for g in gs])

    def unknown(it, env, fn):
        raise YorError(f"cannot evaluate {type(e).__name__}", e.line)
    return unknown


def _compile_stmt(s):
    if isinstance(s, Assign) and isinstance(s.value, CollOp) and s.value.op == "push" \
            and isinstance(s.value.coll, Var) and s.value.coll.name == s.name:
        # a = push(a, x): append in place (a is this variable's own copy)
        gk, name = _cx(s.value.key), s.name

        def push_self(it, env, fn):
            _fuel(it)
            x = gk(it, env, fn)
            env[name].append(vcopy(x))
            if it.memo:
                it.memo.clear()
        return push_self
    if isinstance(s, (Let, Assign)) and getattr(getattr(s.value, "ty", None), "name", None) in ("int", "i64", "bool"):
        gv, name = _cx(s.value), s.name

        def let_scalar(it, env, fn):
            _fuel(it)
            env[name] = gv(it, env, fn)
        return let_scalar
    if isinstance(s, (Let, Assign)):
        gv, name = _cx(s.value), s.name
        if copies(s.value):
            def letc(it, env, fn):
                _fuel(it)
                v = gv(it, env, fn)
                it.steps[-1] += size(v)          # copying an existing array costs its length (cost.py)
                env[name] = vcopy(v)
            return letc

        def let(it, env, fn):
            _fuel(it)
            env[name] = vcopy(gv(it, env, fn))
        return let
    if isinstance(s, AssignIndex):
        name, gi, gv = s.name, _cx(s.idx), _cx(s.value)

        def seti(it, env, fn):
            _fuel(it)
            arr = env[name]
            i = gi(it, env, fn)
            v = gv(it, env, fn)
            if isinstance(arr, YMap):
                arr[i] = vcopy(v)
                if it.memo:
                    it.memo.clear()
                return
            if not 0 <= i < len(arr):
                raise Violation("index out of bounds", fn.name, s.line, f"{name}[{i}] with length {len(arr)}")
            arr[i] = vcopy(v)
            if it.memo:
                it.memo.clear()
        return seti
    if isinstance(s, AssignPath):
        name, gv, text = s.name, _cx(s.value), show_path(s.name, s.path)
        gp = [("field", p) if isinstance(p, str) else _cx(p) for p in s.path]

        def setp(it, env, fn):
            _fuel(it)
            steps = [p if isinstance(p, tuple) else p(it, env, fn) for p in gp]
            if it.memo:
                it.memo.clear()
            store_path(fn, s.line, text, env[name], steps, vcopy(gv(it, env, fn)))
        return setp
    if isinstance(s, If):
        gc, then, els = _cx(s.cond), _cblock(s.then), _cblock(s.els)

        def iff(it, env, fn):
            _fuel(it)
            (then if gc(it, env, fn) else els)(it, env, fn)
        return iff
    if isinstance(s, While):
        gc, body = _cx(s.cond), _cblock(s.body)
        invs = [_cx(i) for i in s.invariants]
        gd = None if s.decreases is None else _cx(s.decreases)
        line = s.line

        def loop(it, env, fn):
            _fuel(it)
            prev = None
            k = 0
            sparse = it.invariant_checks == "sparse"
            while True:
                _fuel(it)
                go = gc(it, env, fn) if sparse else None
                if it.check and not it.no_invariants and (not sparse or not go or k & (k - 1) == 0):
                    budget = [it.contract_budget()]
                    for inv in invs:
                        ok = it.bounded(lambda: inv(it, env, fn), budget)
                        if ok is None:
                            break
                        if not ok:
                            raise Violation("loop invariant", fn.name, line, f"invariant fails with {it.fmt(env, fn)}")
                k += 1
                if not (go if sparse else gc(it, env, fn)):
                    break
                if it.check and gd is not None:
                    m = gd(it, env, fn)
                    if m < 0:
                        raise Violation("termination", fn.name, line, f"decreases measure is negative ({m})")
                    if prev is not None and not m < prev:
                        raise Violation("termination", fn.name, line,
                                        f"decreases measure did not go down ({prev} -> {m})")
                    prev = m
                it.steps[-1] += 1
                body(it, env, fn)
        return loop
    if isinstance(s, Return):
        gv = None if s.value is None else _cx(s.value)

        def ret(it, env, fn):
            _fuel(it)
            raise _Return(None if gv is None else gv(it, env, fn))
        return ret
    if isinstance(s, Assert):
        gc, line = _cx(s.cond), s.line

        def asr(it, env, fn):
            _fuel(it)
            if it.check and not gc(it, env, fn):
                raise Violation("assertion", fn.name, line, f"assert fails with {it.fmt(env, fn)}")
        return asr
    if isinstance(s, Print):
        gv, as_text, join = _cx(s.value), s.text, s.join

        def pr(it, env, fn):
            _fuel(it)
            v = gv(it, env, fn)
            put_line(it.out, text_of(v) if as_text else it.render(v), join)
        return pr
    if isinstance(s, ExprStmt):
        gv = _cx(s.expr)

        def ex(it, env, fn):
            _fuel(it)
            gv(it, env, fn)
        return ex
    if isinstance(s, Panic):
        line, msg = s.line, s.message

        def pn(it, env, fn):
            _fuel(it)
            raise Violation("panic", fn.name, line, msg)
        return pn
    return _fuel_only


def _fuel_only(it, env, fn):
    _fuel(it)


class Interp(TreeInterp):
    """The interpreter used everywhere: same semantics as TreeInterp, run
    from closures compiled once per AST node (several times faster)."""

    def ev(self, e, env, fn):
        return _cx(e)(self, env, fn)

    def stmt(self, s, env, fn):
        _cs(s)(self, env, fn)

    def block(self, stmts, env, fn):
        for s in stmts:
            _cs(s)(self, env, fn)
