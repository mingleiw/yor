"""yor static verifier: symbolic execution of each function body into SMT
obligations, discharged by Z3 and cross-checked by cvc5. Calls are checked
against callee contracts (modular), loops against their invariants,
recursion (direct or mutual) against `decreases`, resource use against
`bound steps` and `bound depth`, and every contract against division by
zero and out-of-bounds reads (well-definedness)."""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Optional

import z3

from .lang import (Program, Fn, IntLit, BoolLit, Var, Result, Steps, Unary, Binary, Index, Len, Call,
                   Quant, ArrLit, ArrRepeat, Let, Assign, AssignIndex, If, While, Return, Assert,
                   Print, ExprStmt, Panic, Stmt, INT, I64, BOOL, ARR, VOID, modified_vars, show, YorError,
                   code_calls_of, same_scc, Checker, walk_stmts, Field, StructLit, AssignPath, is_arr,
                   is_struct, show_path, Cond)
from .values import Values

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1

# evaluation modes
CODE = "code"   # running code: safety and overflow obligations
WD = "wd"       # a contract being checked: safety obligations (well-definedness)
PURE = "pure"   # a contract being assumed: no obligations


@dataclass
class Obligation:
    kind: str
    line: int
    text: str
    status: str = "pending"   # proved / failed / unknown
    counterexample: Optional[dict] = None
    state: Optional[dict] = None
    cross: Optional[str] = None   # cvc5's answer on the same query: unsat / sat / unknown / error


@dataclass
class LoopEnd(Stmt):
    loop: While = None
    m0: object = None


class St:
    def __init__(self, env=None, pc=None, guards=None, binders=None):
        self.env = env or {}
        self.pc = pc if pc is not None else []
        self.guards = guards or []
        self.binders = binders or []

    def copy(self):
        return St(dict(self.env), list(self.pc), list(self.guards), list(self.binders))

    def assume(self, f):
        if self.guards:
            f = z3.Implies(z3.And(*self.guards), f)
        if self.binders:
            raise YorError("internal: assumption inside a quantifier")
        self.pc.append(f)


_ids = itertools.count()


def fresh_name(base):
    return f"{base}!{next(_ids)}"


def domain(ty, v, structs=None):
    return Values(structs).domain(ty, v)


def fresh(ty, base, structs=None):
    return Values(structs).fresh(ty, base)


def cvc5_check(smt2: str, timeout_ms: int) -> str:
    """Ask cvc5 the same question, from the SMT-LIB text Z3 was given."""
    try:
        import cvc5
    except ImportError:
        return "missing"
    try:
        tm = cvc5.TermManager()
        slv = cvc5.Solver(tm)
        slv.setOption("tlimit-per", str(timeout_ms))
        if "as const" in smt2 or "lambda" in smt2:
            # constant arrays (array literals, [v; n]) need cvc5's extended
            # array theory; without it cvc5 answers with an error
            slv.setOption("arrays-exp", "true")
        slv.setLogic("ALL")
        sm = cvc5.SymbolManager(tm)
        ip = cvc5.InputParser(slv, sm)
        ip.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt2, "obligation")
        answer = "unknown"
        while True:
            cmd = ip.nextCommand()
            if cmd.isNull():
                break
            out = cmd.invoke(slv, sm).strip()
            if out in ("sat", "unsat", "unknown"):
                answer = out
            elif out.startswith("(error"):
                return "error"
        return answer
    except Exception:
        return "error"


def static_depth(prog: Program, name: str, seen=()) -> Optional[int]:
    """Frames on the deepest call chain from `name`, if no recursion is reachable."""
    if name in seen:
        return None
    f = prog.fns[name]
    best = 0
    for c in code_calls_of(f):
        if prog.fns[c].status == "pure":
            continue
        d = static_depth(prog, c, seen + (name,))
        if d is None:
            return None
        best = max(best, d)
    return 1 + best


class FnVerifier:
    def __init__(self, prog: Program, fn: Fn, timeout_ms: int = 5000, body=None, cross: bool = False):
        self.prog = prog
        self.fn = fn
        self.body = fn.body if body is None else body
        self.timeout = timeout_ms
        self.cross = cross
        self.vals = Values(prog.structs)
        self.obligations: list[Obligation] = []
        self.params = {}
        self.dec0 = None
        self.bound_depth0 = None
        # with `panic` in the effect row, runtime checks may fail and stop the
        # program: they are not obligations, but each is still asked of the
        # solver and kept here, so reports can say where the function can stop
        self.abort_points: list[Obligation] = []

    # ---- entry
    def run(self) -> list[Obligation]:
        st = St()
        for p, t in self.fn.params:
            v = self.vals.fresh(t, p)
            self.params[p] = (t, v)
            st.env[p] = v
            for d in self.vals.domain(t, v):
                st.assume(d)
        st.env["\0steps"] = z3.IntVal(0)
        for c in self.fn.requires:
            st.assume(self.wd(c.expr, st, "requires is well-defined", c.line))
        if self.fn.decreases is not None:
            self.dec0 = self.wd(self.fn.decreases, st, "decreases is well-defined", self.fn.line)
        if self.fn.bound_depth is not None:
            self.bound_depth0 = self.wd(self.fn.bound_depth, st, "bound is well-defined", self.fn.line)
            self.oblige(st, self.bound_depth0 >= 1, "depth bound covers this frame", self.fn.line,
                        show(self.fn.bound_depth))
        self.exec(list(self.body), st)
        return self.obligations

    # ---- obligations
    def oblige(self, st: St, f, kind: str, line: int, text: str):
        ob = Obligation(kind, line, text)
        if st.binders:
            hyp = z3.And(*st.guards) if st.guards else z3.BoolVal(True)
            f = z3.ForAll(st.binders, z3.Implies(hyp, f))
            guards = []
        else:
            guards = st.guards
        s = z3.Solver()
        s.set("timeout", self.timeout)
        s.add(*st.pc)
        if guards:
            s.add(*guards)
        s.add(z3.Not(f))
        r = s.check()
        if r == z3.unsat:
            ob.status = "proved"
            if self.cross:
                ob.cross = cvc5_check(s.to_smt2(), self.timeout)
        elif r == z3.sat:
            ob.status = "failed"
            m = s.model()
            ob.counterexample = {p: self.value(m, t, v) for p, (t, v) in self.params.items()}
            ob.state = {}
            for k, v in st.env.items():
                if k.startswith("\0") or k in self.params:
                    continue
                try:
                    t = self.var_types().get(k)
                    if t is not None and (is_arr(t) or is_struct(t)):
                        ob.state[k] = self.value(m, t, v)
                    elif isinstance(v, tuple):
                        ob.state[k] = self.value(m, ARR, v)
                    elif isinstance(v, (z3.ArithRef, z3.BoolRef)):
                        ob.state[k] = self.value(m, BOOL if z3.is_bool(v) else INT, v)
                except Exception:
                    pass
        else:
            ob.status = "unknown"
        self.obligations.append(ob)
        return ob

    def value(self, m, ty, v):
        return self.vals.value(m, ty, v)

    # ---- statements
    def exec(self, stmts, st: St):
        i = 0
        while i < len(stmts):
            s = stmts[i]
            rest = stmts[i + 1:]
            if isinstance(s, If):
                c = self.code(s.cond, st)
                a, b = st.copy(), st.copy()
                a.assume(c)
                b.assume(z3.Not(c))
                self.exec(list(s.then) + rest, a)
                self.exec(list(s.els) + rest, b)
                return
            if isinstance(s, While):
                self.loop(s, rest, st)
                return
            if isinstance(s, LoopEnd):
                for inv in s.loop.invariants:
                    f = self.wd(inv, st, "invariant is well-defined", s.loop.line)
                    self.oblige(st, f, "loop invariant is preserved", s.loop.line, show(inv))
                if s.loop.decreases is not None:
                    m1 = self.wd(s.loop.decreases, st, "measure is well-defined", s.loop.line)
                    self.oblige(st, m1 < s.m0, "loop measure goes down", s.loop.line, show(s.loop.decreases))
                return
            if isinstance(s, Return):
                v = None if s.value is None else self.code(s.value, st)
                self.check_ensures(st, v, s.line)
                return
            if isinstance(s, Panic):
                self.simple(s, st)
                return                          # the run ends here: nothing after it is checked
            self.simple(s, st)
            i += 1
        if self.fn.ret == VOID:
            self.check_ensures(st, None, self.fn.line)
        else:
            self.oblige(st, z3.BoolVal(False), "every path returns", self.fn.line,
                        f"'{self.fn.name}' can reach its end without returning")

    def check_ensures(self, st, v, line):
        rs = st.copy()
        for p, (_, sym) in self.params.items():
            rs.env[p] = sym
        rs.env["\0result"] = v
        for c in self.fn.ensures:
            f = self.wd(c.expr, rs, "ensures is well-defined", c.line)
            self.oblige(rs, f, "ensures", c.line, c.text)
        if self.fn.bound_steps is not None:
            b = self.wd(self.fn.bound_steps, rs, "bound is well-defined", self.fn.line)
            self.oblige(rs, rs.env["\0steps"] <= b, "steps bound", self.fn.line, show(self.fn.bound_steps))

    def loop(self, s: While, rest, st: St):
        for inv in s.invariants:
            f = self.wd(inv, st, "invariant is well-defined", s.line)
            self.oblige(st, f, "loop invariant holds on entry", s.line, show(inv))
        h = st.copy()
        whole = {x.name for x in walk_stmts(s.body) if isinstance(x, (Assign, Let))}
        for name in modified_vars(s.body):
            if name not in h.env:
                continue
            ty = self.type_of(name, h.env[name])
            if is_arr(ty) and name not in whole:
                # written element by element: the length stays
                arr = self.vals.fresh(ty, name)
                h.env[name] = (arr[0], h.env[name][1])
                for d in self.vals.domain(ty, h.env[name])[1:]:
                    h.assume(d)
            elif is_struct(ty) and name not in whole:
                # written through fields: the fields never written keep their values
                written = {x.path[0] for x in walk_stmts(s.body) if isinstance(x, AssignPath) and x.name == name}
                rec = dict(h.env[name])
                for f, ft in self.vals.fields(ty):
                    if f in written:
                        rec[f] = self.vals.fresh(ft, f"{name}.{f}")
                        for d in self.vals.domain(ft, rec[f]):
                            h.assume(d)
                h.env[name] = rec
            else:
                v = self.vals.fresh(ty, name)
                h.env[name] = v
                for d in self.vals.domain(ty, v):
                    h.assume(d)
        steps_in = st.env["\0steps"]
        h.env["\0steps"] = z3.Int(fresh_name("steps"))
        h.assume(h.env["\0steps"] >= steps_in)      # steps only ever go up
        for inv in s.invariants:
            h.assume(self.spec(inv, h.env))
        c = self.code(s.cond, h)
        body = h.copy()
        body.assume(c)
        m0 = None
        if s.decreases is not None:
            m0 = self.wd(s.decreases, body, "measure is well-defined", s.line)
            self.oblige(body, m0 >= 0, "loop measure is non-negative", s.line, show(s.decreases))
        body.env["\0steps"] = body.env["\0steps"] + 1
        self.exec(list(s.body) + [LoopEnd(loop=s, m0=m0, line=s.line)], body)
        out = h.copy()
        out.assume(z3.Not(c))
        self.exec(rest, out)

    def type_of(self, name, v):
        t = self.var_types().get(name)
        if t is not None:
            return t
        if isinstance(v, tuple):
            return ARR
        if z3.is_bool(v):
            return BOOL
        return INT

    def var_types(self):
        if not hasattr(self, "_vt"):
            vt = {p: t for p, t in self.fn.params}
            for s in walk_stmts(self.body):
                if isinstance(s, Let):
                    vt[s.name] = s.ty or s.value.ty
            self._vt = vt
        return self._vt

    def simple(self, s, st: St):
        if isinstance(s, (Let, Assign)):
            st.env[s.name] = self.code(s.value, st)
        elif isinstance(s, AssignIndex):
            arr, n = st.env[s.name]
            i = self.code(s.idx, st)
            self.oblige(st, z3.And(i >= 0, i < n), "index in bounds", s.line, f"{s.name}[{show(s.idx)}]")
            v = self.code(s.value, st)
            elem = self.var_types()[s.name].elem
            st.env[s.name] = (z3.Store(arr, i, self.vals.pack(elem, v)), n)
        elif isinstance(s, AssignPath):
            v = self.code(s.value, st)
            st.env[s.name] = self.update(self.var_types()[s.name], st.env[s.name], s.path, v, st, s, 0)
        elif isinstance(s, Assert):
            f = self.wd(s.cond, st, "assert is well-defined", s.line)
            self.may_abort(st, f, "assert", s.line, show(s.cond))
            st.assume(f)
        elif isinstance(s, Panic):
            self.may_abort(st, z3.BoolVal(False), "panic is unreachable", s.line, f'panic("{s.message}")')
            st.assume(z3.BoolVal(False))       # nothing after a panic runs
        elif isinstance(s, Print):
            self.code(s.value, st)
        elif isinstance(s, ExprStmt):
            self.code(s.expr, st)
        else:
            raise YorError(f"cannot verify statement {type(s).__name__}", s.line)

    def update(self, ty, cur, path, v, st, s, k):
        """The value `cur` with the part at path[k:] replaced by v."""
        if k == len(path):
            return v
        step = path[k]
        if isinstance(step, str):
            ft = dict(self.vals.fields(ty))[step]
            out = dict(cur)
            out[step] = self.update(ft, cur[step], path, v, st, s, k + 1)
            return out
        arr, n = cur
        i = self.code(step, st)
        self.oblige(st, z3.And(i >= 0, i < n), "index in bounds", s.line, show_path(s.name, path[:k + 1]))
        old = self.vals.unpack(ty.elem, z3.Select(arr, i))
        new = self.update(ty.elem, old, path, v, st, s, k + 1)
        return (z3.Store(arr, i, self.vals.pack(ty.elem, new)), n)

    # ---- expressions
    def spec(self, e, env):
        """A contract being assumed."""
        return self.ev(e, St(env), PURE)

    def wd(self, e, st, kind, line):
        """A contract being checked: it must not divide by zero or read
        out of bounds, wherever it is evaluated."""
        tmp = St(st.env, st.pc, list(st.guards), list(st.binders))
        self._wd_kind = (kind, line)
        return self.ev(e, tmp, WD)

    def code(self, e, st):
        return self.ev(e, st, CODE)

    def may_abort(self, st, f, kind, line, text):
        """A runtime check: an obligation, unless the effect row allows panic."""
        if self.fn.panic:
            ob = self.oblige(st, f, kind, line, text)
            self.obligations.pop()
            self.abort_points.append(ob)
            if not st.binders:
                st.assume(f)                    # runs that get past the check satisfy it
        else:
            self.oblige(st, f, kind, line, text)

    def safety(self, st, mode, f, kind, line, text):
        if mode == CODE:
            self.may_abort(st, f, kind, line, text)
        elif mode == WD:
            k, ln = getattr(self, "_wd_kind", ("contract is well-defined", line))
            self.oblige(st, f, f"{k}: {kind}", line, text)

    def ev(self, e, st: St, mode: str):
        sub = lambda x: self.ev(x, st, mode)
        if isinstance(e, IntLit):
            return z3.IntVal(e.value)
        if isinstance(e, BoolLit):
            return z3.BoolVal(e.value)
        if isinstance(e, Var):
            return st.env[e.name]
        if isinstance(e, Result):
            return st.env["\0result"]
        if isinstance(e, Steps):
            return st.env["\0steps"]
        if isinstance(e, Unary):
            v = sub(e.arg)
            if e.op == "!":
                return z3.Not(v)
            return self.ranged(-v, e, st, mode)
        if isinstance(e, Binary):
            op = e.op
            if op in ("&&", "||", "==>"):
                a = sub(e.left)
                g = a if op in ("&&", "==>") else z3.Not(a)
                st.guards.append(g)
                try:
                    b = sub(e.right)
                finally:
                    st.guards.pop()
                return {"&&": z3.And, "||": z3.Or, "==>": z3.Implies}[op](a, b)
            a, b = sub(e.left), sub(e.right)
            if op in ("==", "!=") and is_struct(e.left.ty):
                same = self.vals.eq(e.left.ty, a, b)
                return same if op == "==" else z3.Not(same)
            if op == "==": return a == b
            if op == "!=": return a != b
            if op == "<": return a < b
            if op == "<=": return a <= b
            if op == ">": return a > b
            if op == ">=": return a >= b
            if op in ("/", "%"):
                self.safety(st, mode, b != 0, "no division by zero", e.line, show(e.right))
                return self.ranged(a / b if op == "/" else a % b, e, st, mode)
            if op == "+": return self.ranged(a + b, e, st, mode)
            if op == "-": return self.ranged(a - b, e, st, mode)
            if op == "*": return self.ranged(a * b, e, st, mode)
        if isinstance(e, Index):
            arr, n = sub(e.arr)
            i = sub(e.idx)
            self.safety(st, mode, z3.And(i >= 0, i < n), "index in bounds", e.line, show(e))
            return self.vals.unpack(e.ty, z3.Select(arr, i))
        if isinstance(e, Len):
            return sub(e.arr)[1]
        if isinstance(e, Field):
            return sub(e.obj)[e.name]
        if isinstance(e, Cond):
            c = sub(e.cond)
            st.guards.append(c)
            try:
                a = sub(e.then)
            finally:
                st.guards.pop()
            st.guards.append(z3.Not(c))
            try:
                b = sub(e.els)
            finally:
                st.guards.pop()
            return self.vals.ite(c, a, b)
        if isinstance(e, StructLit):
            vals = {n: sub(x) for n, x in zip(e.names, e.values)}
            return {f: vals[f] for f, _ in self.vals.fields(e.ty)}
        if isinstance(e, Quant):
            # forall i: forall j: P is asked as one quantifier over (i, j):
            # the same formula, and cvc5 instantiates it far more reliably
            ks, rngs, cur, inner = [], [], e, st
            mode2 = mode if mode != CODE else WD
            while True:
                k = z3.Int(fresh_name(cur.var))
                lo, hi = self.ev(cur.lo, inner, mode2 if ks else mode), self.ev(cur.hi, inner, mode2 if ks else mode)
                rng = z3.And(lo <= k, k < hi)
                inner = St(dict(inner.env), st.pc, list(inner.guards) + [rng], list(inner.binders) + [k])
                inner.env[cur.var] = k
                ks.append(k)
                rngs.append(rng)
                if not (isinstance(cur.body, Quant) and cur.body.kind == e.kind):
                    break
                cur = cur.body
            body = self.ev(cur.body, inner, mode2)
            if e.kind == "forall":
                return z3.ForAll(ks, z3.Implies(z3.And(*rngs) if len(rngs) > 1 else rngs[0], body))
            return z3.Exists(ks, z3.And(*rngs, body))
        if isinstance(e, ArrLit):
            elem = e.ty.elem
            arr = self.vals.default(e.ty)[0]
            for idx, x in enumerate(e.elems):
                arr = z3.Store(arr, idx, self.vals.pack(elem, sub(x)))
            return (arr, z3.IntVal(len(e.elems)))
        if isinstance(e, ArrRepeat):
            v, n = sub(e.value), sub(e.count)
            self.safety(st, mode, n >= 0, "array length is non-negative", e.line, show(e.count))
            pv = self.vals.pack(e.ty.elem, v)
            if not st.binders and not z3.is_int_value(pv) and not z3.is_true(pv) \
                    and not z3.is_false(pv) and mode != PURE:
                # cvc5 takes constant arrays of constants only: name the array instead
                data = z3.Const(fresh_name("rep"), z3.ArraySort(z3.IntSort(), pv.sort()))
                k = z3.Int(fresh_name("k"))
                st.assume(z3.ForAll([k], z3.Select(data, k) == pv))
                return (data, n)
            return (z3.K(z3.IntSort(), pv), n)
        if isinstance(e, Call):
            return self.call(e, st, mode)
        raise YorError(f"cannot verify expression {type(e).__name__}", e.line)

    def ranged(self, v, e, st, mode):
        if isinstance(e, Unary) and isinstance(e.arg, IntLit) and I64_MIN <= -e.arg.value <= I64_MAX:
            return v        # a negative literal: nothing is computed
        if mode == CODE and e.ty == I64:
            self.may_abort(st, z3.And(v >= I64_MIN, v <= I64_MAX), "no i64 overflow", e.line, show(e))
        return v

    def call(self, e: Call, st: St, mode: str):
        callee = self.prog.fns[e.name]
        args = [self.ev(a, st, mode) for a in e.args]
        cenv = {p: a for (p, _), a in zip(callee.params, args)}
        if callee.status == "pure":
            # a pure body runs wherever it is used, so it is checked there
            inner = St(dict(cenv), st.pc, st.guards, st.binders)
            return self.ev(callee.pure_body, inner, WD if mode == CODE else mode)
        for c in callee.requires:
            self.oblige(st, self.spec(c.expr, cenv), f"precondition of '{e.name}'", e.line, c.text)
        if same_scc(self.prog, self.fn.name, callee.name) and not self.fn.diverge:
            if self.dec0 is None or callee.decreases is None:
                self.oblige(st, z3.BoolVal(False), "recursion terminates", e.line,
                            f"'{self.fn.name}' and '{e.name}' recurse, and both need a decreases clause")
            else:
                m = self.spec(callee.decreases, cenv)
                self.oblige(st, z3.And(m >= 0, m < self.dec0), "recursion measure goes down", e.line,
                            f"{e.name}: {show(callee.decreases)}")
        # resources
        c_steps = z3.Int(fresh_name(f"{e.name}_steps"))
        st.assume(c_steps >= 0)
        if callee.bound_steps is not None:
            st.assume(c_steps <= self.spec(callee.bound_steps, cenv))
        elif self.fn.bound_steps is not None:
            self.oblige(st, z3.BoolVal(False), "steps bound", e.line,
                        f"'{e.name}' has no 'bound steps', so this call's cost is unbounded")
        st.env["\0steps"] = st.env["\0steps"] + 1 + c_steps
        if self.fn.bound_depth is not None:
            if callee.bound_depth is not None:
                d = self.spec(callee.bound_depth, cenv)
            else:
                sd = static_depth(self.prog, callee.name)
                d = None if sd is None else z3.IntVal(sd)
            if d is None:
                self.oblige(st, z3.BoolVal(False), "depth bound", e.line,
                            f"'{e.name}' can recurse and has no 'bound depth'")
            else:
                self.oblige(st, 1 + d <= self.bound_depth0, "depth bound", e.line, show(self.fn.bound_depth))
        if callee.ret == VOID:
            return None
        r = self.vals.fresh(callee.ret, f"{e.name}_result")
        for d in self.vals.domain(callee.ret, r):
            st.assume(d)
        renv = dict(cenv)
        renv["\0result"] = r
        for c in callee.ensures:
            st.assume(self.spec(c.expr, renv))
        return r


# ---------------------------------------------------------------- contract strength

def params_state(fn: Fn, structs=None):
    vals = Values(structs)
    env, assumptions = {}, []
    for p, t in fn.params:
        v = vals.fresh(t, p)
        env[p] = v
        assumptions += vals.domain(t, v)
    env["\0steps"] = z3.Int(fresh_name("steps"))
    return env, assumptions


def requires_satisfiable(prog: Program, fn: Fn, timeout_ms=5000):
    """A requires that no input meets makes every ensures hold vacuously."""
    v = FnVerifier(prog, fn, timeout_ms)
    env, asm = params_state(fn, prog.structs)
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    s.add(*asm)
    for c in fn.requires:
        s.add(v.spec(c.expr, env))
    r = s.check()
    return "yes" if r == z3.sat else "no" if r == z3.unsat else "unknown"


def ensures_is_trivial(prog: Program, fn: Fn, timeout_ms=5000):
    """'yes' when the ensures holds for every possible result, so it says
    nothing about what the function computes."""
    if fn.ret == VOID or not fn.ensures:
        return "n/a"
    v = FnVerifier(prog, fn, timeout_ms)
    env, asm = params_state(fn, prog.structs)
    r = v.vals.fresh(fn.ret, "anything")
    asm += v.vals.domain(fn.ret, r)
    env["\0result"] = r
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    s.add(*asm)
    for c in fn.requires:
        s.add(v.spec(c.expr, env))
    s.add(z3.Not(z3.And(*[v.spec(c.expr, env) for c in fn.ensures])))
    res = s.check()
    return "no" if res == z3.sat else "yes" if res == z3.unsat else "unknown"


def z3_version():
    return z3.get_version_string()


def cvc5_version():
    try:
        import cvc5
        return cvc5.__version__ if hasattr(cvc5, "__version__") else "installed"
    except ImportError:
        return "missing"
