"""The source side of unbounded translation validation: yor run on 64-bit
words, one loop-free segment at a time.

A *cut point* is the head of a `while` loop. Every run of a function is a
sequence of segments: from the entry, or from a loop head, to the next loop
head or to a return. A segment never goes around a loop, so it can be run
symbolically in one pass with no unrolling. x86check.py runs the machine
code segment by segment too, and proves that at every cut point the machine
state still encodes the source state. By induction over the number of
segments, that covers runs of any length.

This builds on symexec.SX (bv=True: integers are 64-bit words, with `ovf`
set whenever the mathematical result would not fit) and adds:

  * arrays as (Array BV64 BV64, BV64 length), with the same bounds rules as
    the interpreter;
  * pure calls in code evaluated as code (on words, with overflow), which is
    what the compiler's inlining does;
  * cut points: reaching a loop head records the state under its guard and
    stops that path.

A call to a non-pure function returns fresh symbols (one set per call
node), recorded with its guard and arguments. The machine side pairs each
of its `call` instructions with a source call, proves the arguments equal
(arrays by length and elements), and then uses the same symbols for the
result. That is sound because a callee computes a function of its
arguments: whatever the source call returns, the machine call returns the
same thing (the callee's own validation shows its machine code computes
its source function)."""
from __future__ import annotations

import z3

from .lang import (Program, Fn, IntLit, Var, Index, Len, Call, ArrLit, ArrRepeat, Let, Assign,
                   AssignIndex, If, While, Assert, BOOL, ARR, VOID, INT, I64, YorError)
from .symexec import SX, S, OUTBV, ite

W = z3.BitVecSort(64)
WARR = z3.ArraySort(W, W)


def wv(n):
    return z3.BitVecVal(n, 64)


def word_sorts(ty):
    if ty == ARR:
        return [WARR, W]
    if ty == BOOL:
        return [z3.BoolSort()]
    return [W]


_ids = [0]


class CallSite:
    """One execution of a source call in a segment: the condition under
    which it runs, its arguments, and fresh symbols for what it returns and
    prints. A segment never repeats a statement, so each call node runs at
    most once per segment."""

    def __init__(self, callee: Fn, guard, args, err, ovf):
        _ids[0] += 1
        tag = f"{callee.name}_{_ids[0]}"
        self.callee, self.guard, self.args, self.err, self.ovf = callee, guard, args, err, ovf
        self.out = z3.Const(f"call_out_{tag}", OUTBV) if callee.io else None
        if callee.ret == VOID:
            self.ret = None
        elif callee.ret == ARR:
            self.ret = (z3.Const(f"call_ret_{tag}", WARR), z3.BitVec(f"call_retlen_{tag}", 64))
        else:
            self.ret = z3.Const(f"call_ret_{tag}", word_sorts(callee.ret)[0])


class Goto:
    """End of a loop body: back to that loop's head."""

    def __init__(self, loop):
        self.loop = loop
        self.line = loop.line


class Head:
    """Start of a segment at a loop head: test the condition once."""

    def __init__(self, loop, cont):
        self.loop, self.cont = loop, cont
        self.line = loop.line


def continuation(fn: Fn, target):
    """Statements that run after `target` finishes, up to the next cut point
    or the end of the function."""
    def find(stmts, owner):
        for i, s in enumerate(stmts):
            if s is target:
                return [(stmts, i, owner)]
            kids = []
            if isinstance(s, If):
                kids = [s.then, s.els]
            elif isinstance(s, While):
                kids = [s.body]
            for k in kids:
                r = find(k, s)
                if r:
                    return [(stmts, i, owner)] + r
        return None

    path = find(fn.body, None)
    if path is None:
        raise YorError("validator: statement not found in its function")
    cont = []
    for stmts, i, owner in reversed(path):
        cont += stmts[i + 1:]
        if isinstance(owner, While):
            cont.append(Goto(owner))
            return cont
    return cont


def scope_at(fn: Fn, target):
    """(name, type) of every variable declared before `target` on its path,
    parameters first. yor has no shadowing, so names are unique."""
    out = list(fn.params)

    def walk(stmts):
        for s in stmts:
            if s is target:
                return True
            if isinstance(s, If):
                saved = len(out)
                if walk(s.then):
                    return True
                del out[saved:]
                if walk(s.els):
                    return True
                del out[saved:]
            elif isinstance(s, While):
                saved = len(out)
                if walk(s.body):
                    return True
                del out[saved:]
            if isinstance(s, Let):
                out.append((s.name, s.value.ty))
        return False

    walk(fn.body)
    return out


class SegSX(SX):
    def __init__(self, prog: Program, fn: Fn, env: dict, out):
        super().__init__(prog, fn, K=0, params=dict(env), contracts=False, bv=True)
        self.out0 = out
        self.exits = {}           # id(while) -> state snapshot when reaching its head
        self.calls = {}           # id(call node) -> CallSite

    def srt(self, ty):
        return word_sorts(ty)

    def segment(self, start=None):
        """Run from the entry (start=None) or from the head of loop `start`."""
        st = S()
        st.env = dict(self.params)
        st.active, st.returned, st.err, st.oob, st.pre = (z3.BoolVal(True), z3.BoolVal(False),
                                                          z3.BoolVal(False), z3.BoolVal(False), z3.BoolVal(False))
        if self.fn.ret == ARR:
            st.ret = (z3.K(W, wv(0)), wv(0))
        elif self.fn.ret == BOOL:
            st.ret = z3.BoolVal(False)
        else:
            st.ret = wv(0)
        st.out = self.out0
        st.steps = z3.IntVal(0)
        st.ovf = z3.BoolVal(False)
        body = self.fn.body if start is None else [Head(start, continuation(self.fn, start))]
        st = self.block(body, st)
        if self.fn.ret == VOID:
            st.returned = z3.Or(st.returned, st.active)
        else:
            st.err = z3.Or(st.err, st.active)          # fell off the end
        st.active = z3.BoolVal(False)
        return st

    # ---- statements
    def reach(self, loop, st):
        snap = st.copy()
        old = self.exits.get(id(loop))
        if old is None:
            self.exits[id(loop)] = snap
        else:                                          # a second way to the same head
            m = S()
            m.env = {}
            for k in set(snap.env) | set(old.env):
                if k in snap.env and k in old.env:
                    m.env[k] = ite(snap.active, snap.env[k], old.env[k])
                else:
                    m.env[k] = snap.env.get(k, old.env.get(k))
            for k in ("returned", "err", "oob", "pre", "out", "steps", "ovf", "ret"):
                setattr(m, k, ite(snap.active, getattr(snap, k), getattr(old, k)))
            m.active = z3.Or(snap.active, old.active)
            self.exits[id(loop)] = m
        st.active = z3.BoolVal(False)
        return st

    def stmt(self, s, st: S) -> S:
        if isinstance(s, While):
            return self.reach(s, st)
        if isinstance(s, Goto):
            return self.reach(s.loop, st)
        if isinstance(s, Head):
            c = self.ev(s.loop.cond, st, st.active)
            a, b = st.copy(), st.copy()
            a.active = z3.And(st.active, c)
            b.active = z3.And(st.active, z3.Not(c))
            a = self.block(list(s.loop.body) + [Goto(s.loop)], a)
            b = self.block(s.cont, b)
            from .symexec import merge
            return merge(c, a, b)
        if isinstance(s, AssignIndex):
            arr, n = st.env[s.name]
            i = self.ev(s.idx, st, st.active)
            v = self.ev(s.value, st, st.active)
            self.error(st, st.active, z3.Not(z3.And(i >= 0, i < n)))
            st.env[s.name] = (z3.If(st.active, z3.Store(arr, i, v), arr), n)
            return st
        if isinstance(s, Assert) and self.fn.panic:
            # with panic in the effects an assert is a runtime check, compiled
            # as code: evaluate it on words, as the machine does
            c = self.ev(s.cond, st, st.active)
            self.error(st, st.active, z3.Not(c))
            return st
        return super().stmt(s, st)

    # ---- expressions
    def ev(self, e, st: S, g):
        sub = lambda x, gg=g: self.ev(x, st, gg)
        if isinstance(e, Index):
            arr, n = sub(e.arr)
            i = sub(e.idx)
            self.error(st, g, z3.Not(z3.And(i >= 0, i < n)))
            return z3.Select(arr, i)
        if isinstance(e, Len):
            return sub(e.arr)[1]
        if isinstance(e, ArrLit):
            vals = [sub(x) for x in e.elems]
            arr = z3.K(W, wv(0))
            for i, v in enumerate(vals):
                arr = z3.Store(arr, wv(i), v)
            return (arr, wv(len(e.elems)))
        if isinstance(e, ArrRepeat):
            n = sub(e.count)                   # length first, as the interpreter does
            v = sub(e.value)
            self.error(st, g, n < 0)
            return (z3.K(W, v), n)
        if isinstance(e, Call):
            return self.call(e, st, g)
        return super().ev(e, st, g)

    def call(self, e: Call, st: S, g):
        callee = self.prog.fns[e.name]
        args = [self.ev(a, st, g) for a in e.args]
        if callee.status == "pure":
            # the compiler inlines a pure call and runs its body as code
            saved = st.env
            st.env = {p: a for (p, _), a in zip(callee.params, args)}
            try:
                return self.ev(callee.pure_body, st, g)
            finally:
                st.env = saved
        site = CallSite(callee, g, args, st.err, st.ovf)
        self.calls[id(e)] = site
        if site.out is not None:
            st.out = z3.If(g, z3.Concat(st.out, site.out), st.out)
        return site.ret
