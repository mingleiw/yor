"""Bounded symbolic execution of yor source, written apart from verify.py.

verify.py proves functions for all inputs, using invariants. This module
runs a function body with loops unrolled K times and no invariants, merging
paths into one formula per output. It is a second, independent encoding of
yor's semantics, used three ways:

  * a bounded re-check of every proved function (it must find no
    counterexample among runs of at most K loop iterations),
  * telling equivalent mutants (harmless) from contract gaps,
  * the source side of the compiler's translation validation.

Calls are uninterpreted functions of their arguments (so two versions of
a body that make the same calls compare equal), constrained by the
callee's contract when asked."""
from __future__ import annotations

import itertools

import z3

from .lang import (Program, Fn, IntLit, BoolLit, Var, Result, Steps, Unary, Binary, Index, Len, Call,
                   Quant, ArrLit, ArrRepeat, Let, Assign, AssignIndex, If, While, Return, Assert,
                   Print, ExprStmt, Panic, INT, I64, BOOL, ARR, VOID, YorError, Field, StructLit, AssignPath,
                   is_arr, is_struct, Cond, is_map, is_coll, SetLit, MapLit, CollOp)
from .values import Values

I64_MIN, I64_MAX = -(2 ** 63), 2 ** 63 - 1
_ids = itertools.count()
OUT = z3.SeqSort(z3.IntSort())
OUTBV = z3.SeqSort(z3.BitVecSort(64))
MINBV = z3.BitVecVal(-(2 ** 63), 64)


def _n(base):
    return f"sx_{base}_{next(_ids)}"


def sym(ty, name, structs=None):
    return Values(structs).const(ty, name)


def default(ty, structs=None):
    return Values(structs).default(ty)


def ite(c, a, b):
    if isinstance(a, tuple):
        return tuple(z3.If(c, x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return {f: ite(c, a[f], b[f]) for f in a}
    return z3.If(c, a, b)


def flat(v):
    if isinstance(v, tuple):
        return list(v)
    if isinstance(v, dict):
        return [x for f in v for x in flat(v[f])]
    return [v]


def sorts(ty, structs=None):
    if ty == ARR:
        return [z3.ArraySort(z3.IntSort(), z3.IntSort()), z3.IntSort()]
    if is_arr(ty) or is_struct(ty) or is_coll(ty):
        return Values(structs).flat_sorts(ty)
    return [z3.BoolSort() if ty == BOOL else z3.IntSort()]


class S:
    __slots__ = ("env", "active", "returned", "ret", "err", "oob", "pre", "out", "steps", "ovf")

    def copy(self):
        n = S()
        for k in S.__slots__:
            setattr(n, k, getattr(self, k))
        n.env = dict(self.env)
        return n


def merge(c, a: S, b: S) -> S:
    m = S()
    m.env = {}
    for k in set(a.env) | set(b.env):
        if k in a.env and k in b.env:
            m.env[k] = ite(c, a.env[k], b.env[k])
        else:
            m.env[k] = a.env.get(k, b.env.get(k))
    for k in ("active", "returned", "err", "oob", "pre", "out", "steps", "ovf"):
        m.__setattr__(k, z3.If(c, getattr(a, k), getattr(b, k)))
    m.ret = ite(c, a.ret, b.ret)
    return m


class SX:
    def __init__(self, prog: Program, fn: Fn, K: int = 4, body=None, params=None, contracts=True,
                 bv: bool = False):
        """bv=True runs integers as 64-bit words, with `ovf` set whenever a
        step's mathematical result would not fit. Whenever ovf stays false,
        every word equals the mathematical integer, so this is the source
        semantics restricted to runs that fit in 64 bits: exactly what the
        compiled code can promise."""
        self.prog, self.fn, self.K = prog, fn, K
        self.bv = bv
        self.body = fn.body if body is None else body
        self.contracts = contracts
        self.facts = []
        self.vals = Values(prog.structs)
        self.params = params or {p: sym(t, _n(p), prog.structs) for p, t in fn.params}
        self._types = None
        self._pdefs = {}      # recursive pure functions: name -> function symbol (its axiom is in facts)

    def srt(self, ty):
        if self.bv and ty in (INT, I64):
            return [z3.BitVecSort(64)]
        return sorts(ty, self.prog.structs)

    def var_type(self, name):
        if self._types is None:
            from .lang import walk_stmts
            self._types = {p: t for p, t in self.fn.params}
            for x in walk_stmts(self.body):
                if isinstance(x, Let):
                    self._types[x.name] = x.ty or x.value.ty
        return self._types[name]

    def uf(self, callee: Fn, suffix: str, ret_sort):
        dom = [s for _, t in callee.params for s in self.srt(t)]
        return z3.Function(f"call_{callee.name}_{suffix}", *dom, ret_sort)

    def run(self):
        st = S()
        st.env = dict(self.params)
        st.active, st.returned, st.err, st.oob, st.pre = (z3.BoolVal(True), z3.BoolVal(False),
                                                          z3.BoolVal(False), z3.BoolVal(False), z3.BoolVal(False))
        st.ret = self.vals.default(self.fn.ret) if self.fn.ret != VOID else z3.IntVal(0)
        if self.bv and self.fn.ret in (INT, I64):
            st.ret = z3.BitVecVal(0, 64)
        st.out = z3.Empty(OUTBV if self.bv else OUT)
        st.steps = z3.IntVal(0)
        st.ovf = z3.BoolVal(False)
        st = self.block(self.body, st)
        if self.fn.ret == VOID:
            st.returned = z3.Or(st.returned, st.active)
        else:
            st.err = z3.Or(st.err, st.active)          # fell off the end
        st.active = z3.BoolVal(False)
        return st

    def requires(self):
        return [self.spec(c.expr, dict(self.params)) for c in self.fn.requires]

    def ensures(self, ret):
        env = dict(self.params)
        env["\0result"] = ret
        return [self.spec(c.expr, env) for c in self.fn.ensures]

    def domain(self):
        out = []
        for (p, t) in self.fn.params:
            out += self.vals.domain(t, self.params[p])
        return out

    # ---- statements
    def block(self, stmts, st):
        for s in stmts:
            st = self.stmt(s, st)
        return st

    def stmt(self, s, st: S) -> S:
        if isinstance(s, (Let, Assign)):
            v = self.ev(s.value, st, st.active)
            old = st.env.get(s.name)
            st.env[s.name] = v if old is None else ite(st.active, v, old)
        elif isinstance(s, AssignIndex) and is_map(self.var_type(s.name)):
            k = self.ev(s.idx, st, st.active)
            v = self.ev(s.value, st, st.active)
            old = st.env[s.name]
            st.env[s.name] = ite(st.active, self.vals.insert(self.var_type(s.name), old, k, v), old)
        elif isinstance(s, AssignIndex):
            arr, n = st.env[s.name]
            i = self.ev(s.idx, st, st.active)
            self.error(st, st.active, z3.Not(z3.And(i >= 0, i < n)))
            v = self.vals.pack(self.var_type(s.name).elem, self.ev(s.value, st, st.active))
            st.env[s.name] = (z3.If(st.active, z3.Store(arr, i, v), arr), n)
        elif isinstance(s, AssignPath):
            v = self.ev(s.value, st, st.active)
            new = self.put(self.var_type(s.name), st.env[s.name], s.path, v, st)
            st.env[s.name] = ite(st.active, new, st.env[s.name])
        elif isinstance(s, If):
            c = self.ev(s.cond, st, st.active)
            a, b = st.copy(), st.copy()
            a.active = z3.And(st.active, c)
            b.active = z3.And(st.active, z3.Not(c))
            a = self.block(s.then, a)
            b = self.block(s.els, b)
            st = merge(c, a, b)
        elif isinstance(s, While):
            for _ in range(self.K):
                c = self.ev(s.cond, st, st.active)
                a = st.copy()
                a.active = z3.And(st.active, c)
                a.steps = z3.If(a.active, a.steps + 1, a.steps)
                a = self.block(s.body, a)
                b = st.copy()
                b.active = z3.And(st.active, z3.Not(c))
                st = merge(c, a, b)
            c = self.ev(s.cond, st, st.active)
            st.oob = z3.Or(st.oob, z3.And(st.active, c))
            st.active = z3.And(st.active, z3.Not(c))
        elif isinstance(s, Return):
            v = self.ev(s.value, st, st.active) if s.value is not None else st.ret
            st.ret = ite(st.active, v, st.ret)
            st.returned = z3.Or(st.returned, st.active)
            st.active = z3.BoolVal(False)
        elif isinstance(s, Assert):
            c = self.spec(s.cond, st.env)
            self.error(st, st.active, z3.Not(c))
        elif isinstance(s, Print):
            v = self.ev(s.value, st, st.active)
            one, zero = (z3.BitVecVal(1, 64), z3.BitVecVal(0, 64)) if self.bv else (z3.IntVal(1), z3.IntVal(0))
            if isinstance(v, (tuple, dict)):
                # a printed array or record: one output item, an uninterpreted
                # function of the terms that make up the value
                terms = flat(v)
                from .values import canon
                pf = z3.Function(("print_text_" if s.text else "print_") + "".join(ch if ch.isalnum() else "_" for ch in
                                                     canon(s.value.ty, self.prog.structs)),
                                 *[t.sort() for t in terms], z3.IntSort())
                v = pf(*terms)
            item = z3.If(v, one, zero) if z3.is_bool(v) else v
            st.out = z3.If(st.active, z3.Concat(st.out, z3.Unit(item)), st.out)
        elif isinstance(s, ExprStmt):
            self.ev(s.expr, st, st.active)
        elif isinstance(s, Panic):
            self.error(st, st.active, z3.BoolVal(True))
            st.active = z3.BoolVal(False)
        else:
            raise YorError(f"symexec: unsupported {type(s).__name__}", s.line)
        return st

    def coll(self, e, sub):
        if isinstance(e, CollOp):
            c, key = sub(e.coll), sub(e.key)
            return self.vals.insert(e.ty, c, key) if e.op in ("add", "push") else self.vals.remove(e.ty, c, key)
        out = self.vals.default(e.ty)
        if isinstance(e, SetLit):
            for x in e.elems:
                out = self.vals.insert(e.ty, out, sub(x))
        else:
            for k, x in zip(e.keys, e.values):
                out = self.vals.insert(e.ty, out, sub(k), sub(x))
        return out

    def put(self, ty, cur, path, v, st):
        if not path:
            return v
        step = path[0]
        if isinstance(step, str):
            out = dict(cur)
            out[step] = self.put(dict(self.vals.fields(ty))[step], cur[step], path[1:], v, st)
            return out
        if is_map(ty):
            key = self.ev(step, st, st.active)
            if len(path) == 1:
                return self.vals.insert(ty, cur, key, v)
            self.error(st, st.active, z3.Not(z3.Select(cur[0], key)))
            inner = self.put(ty.elem, self.vals.lookup(ty, cur, key), path[1:], v, st)
            return self.vals.insert(ty, cur, key, inner)
        arr, n = cur
        i = self.ev(step, st, st.active)
        self.error(st, st.active, z3.Not(z3.And(i >= 0, i < n)))
        inner = self.put(ty.elem, self.vals.unpack(ty.elem, z3.Select(arr, i)), path[1:], v, st)
        return (z3.Store(arr, i, self.vals.pack(ty.elem, inner)), n)

    def error(self, st, guard, cond):
        st.err = z3.Or(st.err, z3.And(guard, cond))
        if self.fn.panic:
            # the effect row allows stopping here: the run ends, so nothing
            # after it (a return, a call) belongs to this run
            st.active = z3.And(st.active, z3.Not(z3.And(guard, cond)))

    # ---- expressions (code); guard = the condition under which this runs
    def ev(self, e, st: S, g):
        sub = lambda x, gg=g: self.ev(x, st, gg)
        if isinstance(e, IntLit):
            if self.bv:
                if not I64_MIN <= e.value <= I64_MAX:
                    raise YorError("literal does not fit in 64 bits", e.line)
                return z3.BitVecVal(e.value, 64)
            return z3.IntVal(e.value)
        if isinstance(e, BoolLit):
            return z3.BoolVal(e.value)
        if isinstance(e, Var):
            return st.env[e.name]
        if isinstance(e, Unary):
            if self.bv and e.op == "-" and isinstance(e.arg, IntLit):
                return z3.BitVecVal(-e.arg.value, 64)
            v = sub(e.arg)
            if e.op == "!":
                return z3.Not(v)
            if self.bv:
                st.ovf = z3.Or(st.ovf, z3.And(g, v == MINBV))
                return -v
            return self.rng(-v, e, st, g)
        if isinstance(e, Binary):
            op = e.op
            if op == "&&":
                a = sub(e.left)
                return z3.And(a, sub(e.right, z3.And(g, a)))
            if op == "||":
                a = sub(e.left)
                return z3.Or(a, sub(e.right, z3.And(g, z3.Not(a))))
            a, b = sub(e.left), sub(e.right)
            if op == "in":
                return z3.Select(b[0], a)
            if op in ("==", "!=") and is_struct(e.left.ty):
                same = self.vals.eq(e.left.ty, a, b)
                return same if op == "==" else z3.Not(same)
            if op == "==": return a == b
            if op == "!=": return a != b
            if op == "<": return a < b
            if op == "<=": return a <= b
            if op == ">": return a > b
            if op == ">=": return a >= b
            if self.bv:
                return self.bv_arith(op, a, b, st, g)
            if op in ("/", "%"):
                self.error(st, g, b == 0)
                return self.rng(a / b if op == "/" else a % b, e, st, g)
            if op == "+": return self.rng(a + b, e, st, g)
            if op == "-": return self.rng(a - b, e, st, g)
            if op == "*": return self.rng(a * b, e, st, g)
        if isinstance(e, Index) and is_map(e.arr.ty):
            c, key = sub(e.arr), sub(e.idx)
            self.error(st, g, z3.Not(z3.Select(c[0], key)))
            return self.vals.lookup(e.arr.ty, c, key)
        if isinstance(e, (SetLit, MapLit, CollOp)):
            return self.coll(e, sub)
        if isinstance(e, Index):
            arr, n = sub(e.arr)
            i = sub(e.idx)
            self.error(st, g, z3.Not(z3.And(i >= 0, i < n)))
            return self.vals.unpack(e.ty, z3.Select(arr, i))
        if isinstance(e, Len):
            return sub(e.arr)[1]
        if isinstance(e, Field):
            return sub(e.obj)[e.name]
        if isinstance(e, Cond):
            c = sub(e.cond)
            return ite(c, sub(e.then, z3.And(g, c)), sub(e.els, z3.And(g, z3.Not(c))))
        if isinstance(e, StructLit):
            got = {n: sub(x) for n, x in zip(e.names, e.values)}
            return {f: got[f] for f, _ in self.vals.fields(e.ty)}
        if isinstance(e, ArrLit) and e.ty != ARR:
            arr = self.vals.default(e.ty)[0]
            for i, x in enumerate(e.elems):
                arr = z3.Store(arr, i, self.vals.pack(e.ty.elem, sub(x)))
            return (arr, z3.IntVal(len(e.elems)))
        if isinstance(e, ArrRepeat) and e.ty != ARR:
            v, n = sub(e.value), sub(e.count)
            self.error(st, g, n < 0)
            return (z3.K(z3.IntSort(), self.vals.pack(e.ty.elem, v)), n)
        if isinstance(e, ArrLit):
            arr = z3.K(z3.IntSort(), z3.IntVal(0))
            for i, x in enumerate(e.elems):
                arr = z3.Store(arr, i, sub(x))
            return (arr, z3.IntVal(len(e.elems)))
        if isinstance(e, ArrRepeat):
            v, n = sub(e.value), sub(e.count)
            self.error(st, g, n < 0)
            return (z3.K(z3.IntSort(), v), n)
        if isinstance(e, Call):
            return self.call(e, st, g)
        raise YorError(f"symexec: unsupported {type(e).__name__}", e.line)

    def bv_arith(self, op, a, b, st, g):
        if op == "+":
            r = a + b
            st.ovf = z3.Or(st.ovf, z3.And(g, (a < 0) == (b < 0), (r < 0) != (a < 0)))
            return r
        if op == "-":
            r = a - b
            st.ovf = z3.Or(st.ovf, z3.And(g, (a < 0) != (b < 0), (r < 0) != (a < 0)))
            return r
        if op == "*":
            r = a * b
            st.ovf = z3.Or(st.ovf, z3.And(g, z3.Not(z3.BVMulNoOverflow(a, b, signed=True))))
            return r
        # Euclidean division on words: truncated quotient, then fix a negative remainder
        self.error(st, g, b == 0)
        st.ovf = z3.Or(st.ovf, z3.And(g, a == MINBV, b == -1))
        q, r = a / b, z3.SRem(a, b)
        neg = r < 0
        q2 = z3.If(neg, z3.If(b > 0, q - 1, q + 1), q)
        r2 = z3.If(neg, z3.If(b > 0, r + b, r - b), r)
        return q2 if op == "/" else r2

    def rng(self, v, e, st, g):
        if e.ty == I64:
            self.error(st, g, z3.Or(v < I64_MIN, v > I64_MAX))
        return v

    def call(self, e: Call, st: S, g):
        callee = self.prog.fns[e.name]
        args = [self.ev(a, st, g) for a in e.args]
        if callee.status == "pure":
            if callee.rec_group:
                v = self.pure_app(callee, args)
            else:
                env = {p: a for (p, _), a in zip(callee.params, args)}
                v = self.spec(callee.pure_body, env)
            # the body is mathematics; an i64 result used by code must fit
            return self.rng(v, e, st, g) if callee.ret == I64 and not self.bv else v
        flat_args = [x for a in args for x in flat(a)]
        cenv = {p: a for (p, _), a in zip(callee.params, args)}
        if self.contracts:
            req = [self.spec(c.expr, cenv) for c in callee.requires]
            if req:
                st.pre = z3.Or(st.pre, z3.And(g, z3.Not(z3.And(*req))))
        outs = OUTBV if self.bv else OUT
        if callee.io:
            eff = self.uf(callee, "out", outs)(*flat_args) if flat_args else z3.Const(f"call_{callee.name}_out", outs)
            st.out = z3.If(g, z3.Concat(st.out, eff), st.out)
        if not self.bv:
            cost = self.uf(callee, "steps", z3.IntSort())(*flat_args) if flat_args else z3.Int(f"call_{callee.name}_steps")
            st.steps = z3.If(g, st.steps + 1 + cost, st.steps)
        if callee.ret == VOID:
            return None
        if callee.ret == ARR:
            fa = self.uf(callee, "ret", sorts(ARR)[0])
            fl = self.uf(callee, "retlen", z3.IntSort())
            r = (fa(*flat_args), fl(*flat_args)) if flat_args else (z3.Const(f"call_{callee.name}_ret", sorts(ARR)[0]),
                                                                    z3.Int(f"call_{callee.name}_retlen"))
        elif is_arr(callee.ret) or is_struct(callee.ret) or is_coll(callee.ret):
            terms = []
            for k, srt in enumerate(self.vals.flat_sorts(callee.ret)):
                terms.append(self.uf(callee, f"ret{k}", srt)(*flat_args) if flat_args
                             else z3.Const(f"call_{callee.name}_ret{k}", srt))
            r = self.vals.build(callee.ret, terms)
        else:
            srt = self.srt(callee.ret)[0]
            r = self.uf(callee, "ret", srt)(*flat_args) if flat_args else z3.Const(f"call_{callee.name}_ret", srt)
        if self.contracts:
            renv = dict(cenv)
            renv["\0result"] = r
            ens = [self.spec(c.expr, renv) for c in callee.ensures]
            req = [self.spec(c.expr, cenv) for c in callee.requires]
            ens += self.vals.domain(callee.ret, r)
            if ens:
                self.facts.append(z3.Implies(z3.And(*req) if req else z3.BoolVal(True), z3.And(*ens)))
        return r

    # ---- contracts (no error tracking; well-definedness is verify.py's job)
    def spec(self, e, env):
        sub = lambda x: self.spec(x, env)
        if isinstance(e, IntLit):
            return z3.IntVal(e.value)
        if isinstance(e, BoolLit):
            return z3.BoolVal(e.value)
        if isinstance(e, Var):
            return env[e.name]
        if isinstance(e, Result):
            return env["\0result"]
        if isinstance(e, Steps):
            return env.get("\0steps", z3.IntVal(0))
        if isinstance(e, Unary):
            v = sub(e.arg)
            return z3.Not(v) if e.op == "!" else -v
        if isinstance(e, Binary):
            a, b = sub(e.left), sub(e.right)
            if e.op == "in":
                return z3.Select(b[0], a)
            if e.op in ("==", "!=") and is_struct(e.left.ty):
                same = self.vals.eq(e.left.ty, a, b)
                return same if e.op == "==" else z3.Not(same)
            return {"&&": lambda: z3.And(a, b), "||": lambda: z3.Or(a, b), "==>": lambda: z3.Implies(a, b),
                    "==": lambda: a == b, "!=": lambda: a != b, "<": lambda: a < b, "<=": lambda: a <= b,
                    ">": lambda: a > b, ">=": lambda: a >= b, "+": lambda: a + b, "-": lambda: a - b,
                    "*": lambda: a * b, "/": lambda: a / b, "%": lambda: a % b}[e.op]()
        if isinstance(e, Index) and is_map(e.arr.ty):
            return self.vals.lookup(e.arr.ty, sub(e.arr), sub(e.idx))
        if isinstance(e, (SetLit, MapLit, CollOp)):
            return self.coll(e, sub)
        if isinstance(e, Index):
            return self.vals.unpack(e.ty, z3.Select(sub(e.arr)[0], sub(e.idx)))
        if isinstance(e, Len):
            return sub(e.arr)[1]
        if isinstance(e, Field):
            return sub(e.obj)[e.name]
        if isinstance(e, Cond):
            return ite(sub(e.cond), sub(e.then), sub(e.els))
        if isinstance(e, StructLit):
            got = {n: sub(x) for n, x in zip(e.names, e.values)}
            return {f: got[f] for f, _ in self.vals.fields(e.ty)}
        if isinstance(e, ArrRepeat):
            return (z3.K(z3.IntSort(), self.vals.pack(e.ty.elem, sub(e.value))), sub(e.count))
        if isinstance(e, Quant):
            k = z3.Int(_n(e.var))
            inner = dict(env)
            inner[e.var] = k
            lo, hi = sub(e.lo), sub(e.hi)
            body = self.spec(e.body, inner)
            rng = z3.And(lo <= k, k < hi)
            return z3.ForAll([k], z3.Implies(rng, body)) if e.kind == "forall" else z3.Exists([k], z3.And(rng, body))
        if isinstance(e, Call):
            callee = self.prog.fns[e.name]
            if callee.rec_group:
                return self.pure_app(callee, [sub(a) for a in e.args])
            cenv = {p: sub(a) for (p, _), a in zip(callee.params, e.args)}
            return self.spec(callee.pure_body, cenv)
        if isinstance(e, ArrLit):
            arr = self.vals.default(e.ty)[0]
            for i, x in enumerate(e.elems):
                arr = z3.Store(arr, i, self.vals.pack(e.ty.elem, sub(x)))
            return (arr, z3.IntVal(len(e.elems)))
        raise YorError(f"symexec: unsupported in contract {type(e).__name__}", e.line)


def _pure_app(self, f, args):
    """f(args) for a recursive pure f: an uninterpreted function, with its
    definitional axiom (for arguments that meet its requires) in facts."""
    F = self._pdefs.get(f.name)
    if F is None:
        dom = [srt for _, t in f.params for srt in self.vals.flat_sorts(t)]
        F = self._pdefs[f.name] = z3.Function(f"sxpure_{f.name}", *dom, self.vals.sort(f.ret))
        xs, env, guard = [], {}, []
        for p, t in f.params:
            terms = [z3.Const(_n(f"{f.name}_{p}"), srt) for srt in self.vals.flat_sorts(t)]
            xs += terms
            env[p] = self.vals.build(t, terms)
            guard += self.vals.domain(t, env[p])
        guard += [self.spec(c.expr, env) for c in f.requires]
        body = self.vals.pack(f.ret, self.spec(f.pure_body, env))
        app = F(*xs) if xs else F()
        eq = z3.Implies(z3.And(*guard), app == body) if guard else app == body
        self.facts.append(z3.ForAll(xs, eq, patterns=[app]) if xs else eq)
    flat_args = [x for a in args for x in self.vals.flat(a)]
    return self.vals.unpack(f.ret, F(*flat_args) if flat_args else F())


SX.pure_app = _pure_app


def same_value(ty, a, b, structs=None):
    if ty != ARR and (is_arr(ty) or is_struct(ty) or is_coll(ty)):
        return Values(structs).same(ty, a, b)
    if ty == ARR:
        k = z3.Int(_n("k"))
        return z3.And(a[1] == b[1], z3.ForAll([k], z3.Implies(z3.And(0 <= k, k < a[1]),
                                                               z3.Select(a[0], k) == z3.Select(b[0], k))))
    return a == b


def model_inputs(m, fn, params, structs=None):
    out = {}
    for p, t in fn.params:
        v = params[p]
        if t != ARR and (is_arr(t) or is_struct(t) or is_coll(t)):
            out[p] = Values(structs).value(m, t, v)
        elif t == ARR:
            n = max(0, min(m.eval(v[1], model_completion=True).as_long(), 24))
            out[p] = [m.eval(z3.Select(v[0], i), model_completion=True).as_long() for i in range(n)]
        else:
            r = m.eval(v, model_completion=True)
            out[p] = z3.is_true(r) if z3.is_bool(r) else r.as_long()
    return out


def bounded_check(prog: Program, fn: Fn, K: int = 4, timeout_ms: int = 10000):
    """Independent bounded re-check of a proved function: among runs with at
    most K iterations of each loop, no error, no broken call precondition,
    and the ensures holds. Returns (status, counterexample)."""
    sx = SX(prog, fn, K)
    st = sx.run()
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    s.add(*sx.domain(), *sx.requires())
    s.add(z3.Not(st.oob))
    # with `panic` in the effect row an error is an allowed early stop; the
    # stopped run never returns, so returned runs must still meet the ensures
    bad = [st.pre] if fn.panic else [st.err, st.pre]
    if fn.ensures:
        bad.append(z3.And(st.returned, z3.Not(z3.And(*sx.ensures(st.ret)))))
    s.add(z3.Or(*bad))
    s.add(*sx.facts)            # last: evaluating the contracts may define recursive pure functions
    r = s.check()
    if r == z3.unsat:
        return "holds", None
    if r == z3.sat:
        return "fails", model_inputs(s.model(), fn, sx.params, prog.structs)
    return "unknown", None


def equivalent(prog: Program, fn: Fn, body_a, body_b, K: int = 4, timeout_ms: int = 5000):
    """Do two bodies behave the same on every input that meets requires,
    for runs of at most K loop iterations? Returns ('equivalent', None),
    ('different', inputs) or ('unknown', None)."""
    a = SX(prog, fn, K, body=body_a, contracts=True)
    sa = a.run()
    b = SX(prog, fn, K, body=body_b, params=a.params, contracts=True)
    sb = b.run()
    s = z3.Solver()
    s.set("timeout", timeout_ms)
    s.add(*a.domain(), *a.requires())
    s.add(z3.Not(sa.oob), z3.Not(sb.oob), z3.Not(sa.err), z3.Not(sa.pre))
    differ = [sb.err, sb.pre, sa.returned != sb.returned, sa.out != sb.out]
    if fn.ret != VOID:
        differ.append(z3.Not(same_value(fn.ret, sa.ret, sb.ret, prog.structs)))
    s.add(z3.Or(*differ))
    s.add(*a.facts, *b.facts)
    r = s.check()
    if r == z3.unsat:
        return "equivalent", None
    if r == z3.sat:
        m = s.model()
        inputs = model_inputs(m, fn, a.params, prog.structs)
        return "different", inputs
    return "unknown", None
