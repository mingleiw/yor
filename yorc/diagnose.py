"""Turn a failed check into something a person or an agent can act on:
the smallest input that shows it, what happens when that input runs, a
line-by-line trace, and, where the proof (not the code) is missing a fact,
a loop invariant that yor has checked closes the gap."""
from __future__ import annotations

import copy
import dataclasses
import random

import z3

from .lang import (Program, Fn, Var, IntLit, Binary, Call, Len, While, If, Quant, Result, Print, INT, I64, BOOL,
                   ARR, show, walk_stmts, walk_expr, Let)
from .interp import Interp, TreeInterp, Violation, OutOfFuel, _Return, vcopy
from .testing import gen_value, allowed_stop
from .verify import FnVerifier, ARR as VARR

# ---------------------------------------------------------------- smallest counterexample


def _size_terms(verifier):
    """Integer terms to make small: |x| for numbers, the length of arrays."""
    terms, arrays = [], []
    for p, (t, v) in verifier.params.items():
        if t in (INT, I64):
            terms.append(z3.If(v >= 0, v, -v))
        elif t == ARR:
            terms.append(v[1])
            arrays.append((p, v))
    return terms, arrays


class _MinVerifier(FnVerifier):
    """Re-runs verification; when it reaches the target obligation and finds
    a counterexample, asks Z3 for the smallest one instead of any one."""

    def __init__(self, prog, fn, target, timeout_ms=4000, body=None):
        super().__init__(prog, fn, timeout_ms, body=body)
        self.target = target
        self.found = None

    def oblige(self, st, f, kind, line, text):
        ob = super().oblige(st, f, kind, line, text)
        if self.found is None and ob.status == "failed" and (kind, line, text) == self.target:
            self.found = self._minimize(st, f) or (ob.counterexample, ob.state)
        return ob

    def _minimize(self, st, f):
        """Binary search on the total size of the inputs (|x| for numbers,
        the length of arrays), then on the size of array elements. Plain
        solver calls, so it works with the quantifiers in contracts."""
        if st.binders:
            return None
        terms, arrays = _size_terms(self)
        if not terms:
            return None
        base = list(st.pc) + list(st.guards) + [z3.Not(f)]

        def solve(extra):
            s = z3.Solver()
            s.set("timeout", min(self.timeout, 2000))
            s.add(*base, *extra)
            return s.model() if s.check() == z3.sat else None

        def squeeze(metric, fixed, m):
            hi = m.eval(metric, model_completion=True).as_long()
            lo, rounds = 0, 0
            while lo < hi and rounds < 70:
                rounds += 1
                mid = (lo + hi) // 2
                m2 = solve(fixed + [metric <= mid])
                if m2 is None:
                    lo = mid + 1
                else:
                    m, hi = m2, m2.eval(metric, model_completion=True).as_long()
            return m

        try:
            m = solve([])
            if m is None:
                return None
            total = z3.Sum(terms) if len(terms) > 1 else terms[0]
            m = squeeze(total, [], m)
            if arrays:
                fixed = [total == m.eval(total, model_completion=True)]
                for _, (arr, n) in arrays:
                    fixed.append(n == m.eval(n, model_completion=True))
                small = []
                for _, (arr, n) in arrays:
                    for i in range(min(m.eval(n, model_completion=True).as_long(), 24)):
                        x = z3.Select(arr, i)
                        small.append(z3.If(x >= 0, x, -x))
                if small:
                    m = squeeze(z3.Sum(small) if len(small) > 1 else small[0], fixed, m)
            cex = {p: self.value(m, t, v) for p, (t, v) in self.params.items()}
            state = {}
            for k, v in st.env.items():
                if k.startswith("\0") or k in self.params:
                    continue
                try:
                    if isinstance(v, tuple):
                        state[k] = self.value(m, VARR, v)
                    elif isinstance(v, (z3.ArithRef, z3.BoolRef)):
                        state[k] = self.value(m, BOOL if z3.is_bool(v) else INT, v)
                except Exception:
                    pass
            return cex, state
        except z3.Z3Exception:
            return None


def smallest_counterexample(prog: Program, fn: Fn, ob: dict, timeout_ms=4000):
    """(inputs, state) for the obligation, as small as Z3 can make them."""
    v = _MinVerifier(prog, fn, (ob["kind"], ob["line"], ob["text"]), timeout_ms)
    v.run()
    return v.found


def run_once(prog: Program, fn: Fn, inputs: dict, fuel=200_000):
    """('returned', value) / ('violation', Violation) / ('stopped', Violation) / ('timeout', None)"""
    args = [copy.deepcopy(inputs[p]) for p, _ in fn.params]
    try:
        return "returned", Interp(prog, fuel=fuel).call(fn.name, args)
    except Violation as v:
        return ("stopped" if allowed_stop(prog, v) else "violation"), v
    except (OutOfFuel, RecursionError):
        return "timeout", None


def _meets_requires(prog, fn, inputs):
    it = Interp(prog, fuel=50_000)
    try:
        return all(it.ev(c.expr, dict(inputs), fn) for c in fn.requires)
    except (Violation, OutOfFuel, RecursionError):
        return False


def _smaller(v):
    if isinstance(v, bool):
        return [False] if v else []
    if isinstance(v, int):
        if v == 0:
            return []
        out = [0, v // 2 if v > 0 else -((-v) // 2), v - 1 if v > 0 else v + 1]
        if v < 0:
            out.insert(1, -v)
        return [x for x in dict.fromkeys(out) if abs(x) < abs(v) or (x == -v and v < 0)]
    if isinstance(v, list):
        out = []
        for i in range(len(v)):
            out.append(v[:i] + v[i + 1:])
        for i, x in enumerate(v):
            for y in _smaller(x):
                out.append(v[:i] + [y] + v[i + 1:])
        return out
    return []


def shrink(prog: Program, fn: Fn, inputs: dict, same, budget=300):
    """Greedy shrinking on the interpreter: keep making one input smaller
    while `same(outcome)` still holds and requires is still met."""
    cur = dict(inputs)
    progress = True
    while progress and budget > 0:
        progress = False
        # move every number at once first (keeps relations like lo <= hi intact)
        nums = [p for p, _ in fn.params if isinstance(cur[p], int) and not isinstance(cur[p], bool)]
        for step in (lambda v: 0, lambda v: v // 2 if v > 0 else -((-v) // 2), lambda v: v - (v > 0) + (v < 0)):
            if len(nums) < 2:
                break
            trial = dict(cur)
            for p in nums:
                trial[p] = step(cur[p])
            if trial == cur:
                continue
            budget -= 1
            if _meets_requires(prog, fn, trial) and same(run_once(prog, fn, trial, fuel=50_000)):
                cur = trial
                progress = True
                break
        if progress:
            continue
        for p, _ in fn.params:
            for cand in _smaller(cur[p]):
                budget -= 1
                trial = dict(cur)
                trial[p] = cand
                if _meets_requires(prog, fn, trial) and same(run_once(prog, fn, trial, fuel=50_000)):
                    cur = trial
                    progress = True
                    break
                if budget <= 0:
                    break
    return cur


# ---------------------------------------------------------------- traces


class _Tracer(TreeInterp):
    """Records what the top frame of one function does. It walks the tree
    (TreeInterp), so every statement and branch passes through its hooks."""

    def __init__(self, prog, target, fuel=50_000, samples=None):
        super().__init__(prog, fuel=fuel)
        self.target = target
        self.events = []          # (line, code, note)
        self.samples = samples    # loop line -> list of env snapshots, or None

    def top(self, fn):
        return fn.name == self.target and self.depth == 1

    def code(self, line):
        lines = self.prog.source.splitlines()
        return lines[line - 1].strip() if 0 < line <= len(lines) else ""

    def on_branch(self, s, taken, env, fn):
        if self.top(fn):
            self.events.append((s.line, self.code(s.line), f"condition is {'true' if taken else 'false'}"))

    def on_loop_head(self, s, env, fn):
        if self.top(fn):
            if self.samples is not None:
                snap = {k: vcopy(v) for k, v in env.items() if not k.startswith("\0")}
                self.samples.setdefault(s.line, []).append(snap)
            shown = ", ".join(f"{k} = {Interp.render(v)}" for k, v in env.items()
                              if not k.startswith("\0") and k not in dict(fn.params) and not _hidden(k))
            self.events.append((s.line, self.code(s.line), f"loop check{': ' + shown if shown else ''}"))

    def stmt(self, s, env, fn):
        if not self.top(fn) or isinstance(s, (If, While)):
            return super().stmt(s, env, fn)
        before = {k: vcopy(v) for k, v in env.items()}
        try:
            super().stmt(s, env, fn)
        except _Return as r:
            note = "returns" + ("" if r.value is None else f" {Interp.render(r.value)}")
            self.events.append((s.line, self.code(s.line), note))
            raise
        except Violation as v:
            self.events.append((s.line, self.code(s.line), f"stops here: {v.kind}"))
            raise
        if getattr(s, "generated", False) and not isinstance(s, Let) or (
                isinstance(s, Let) and _hidden(s.name)):
            return                      # the bookkeeping of a for loop is not shown
        changed = [f"{k} = {Interp.render(env[k])}" for k in env
                   if not k.startswith("\0") and not _hidden(k) and (k not in before or before[k] != env[k])]
        if isinstance(s, Print):
            changed.append(f"prints {self.out[-1] if self.out else ''}")
        self.events.append((s.line, self.code(s.line), ", ".join(changed)))


def trace(prog: Program, fn: Fn, inputs: dict, limit=14):
    """A short, readable trace of one run: a list of {line, code, note}."""
    t = _Tracer(prog, fn.name)
    try:
        t.call(fn.name, [copy.deepcopy(inputs[p]) for p, _ in fn.params])
    except Violation as v:
        if not t.events or not t.events[-1][2].startswith("stops here"):
            t.events.append((v.line, t.code(v.line), f"stops here: {v.kind}"))
    except (OutOfFuel, RecursionError):
        t.events.append((fn.line, "", "did not finish within the step budget"))
    ev = [{"line": a, "code": b, "note": c} for a, b, c in t.events]
    if len(ev) > limit:
        k = limit // 2
        ev = ev[:k] + [{"line": 0, "code": "", "note": f"... {len(ev) - 2 * k} more steps ..."}] + ev[-k:]
    return ev


# ---------------------------------------------------------------- invariant suggestions


def _hidden(name):
    """The read-once bounds of a for loop (i__lo, i__hi)."""
    return name.endswith("__lo") or name.endswith("__hi")


def loop_samples(prog: Program, fn: Fn, runs=40, seed=3):
    """Loop-head states seen on random runs that meet requires."""
    rng = random.Random(f"{seed}:{fn.name}")
    samples, done, tried = {}, 0, 0
    while done < runs and tried < runs * 20:
        tried += 1
        inputs = {p: gen_value(rng, t, prog.structs) for p, t in fn.params}
        if not _meets_requires(prog, fn, inputs):
            continue
        done += 1
        t = _Tracer(prog, fn.name, fuel=20_000, samples=samples)
        try:
            t.call(fn.name, [copy.deepcopy(inputs[p]) for p, _ in fn.params])
        except (Violation, OutOfFuel, RecursionError):
            pass
    return samples


def _terms(fn: Fn, loop: While, samples):
    """Integer-valued things at the loop head: variables and array lengths."""
    if not samples:
        return []
    keys = set(samples[0])
    for s in samples[1:]:
        keys &= set(s)
    out = []
    for k in sorted(keys):
        v = samples[0][k]
        if isinstance(v, bool):
            continue
        if isinstance(v, int):
            out.append((Var(k), lambda env, k=k: env[k]))
        elif isinstance(v, list):
            out.append((Len(Var(k)), lambda env, k=k: len(env[k])))
    return out


def _quants(fn: Fn):
    seen, out = set(), []
    for c in fn.ensures:
        for e in walk_expr(c.expr):
            if isinstance(e, Quant) and show(e) not in seen:
                seen.add(show(e))
                out.append(e)
    return out


def _subst(e, find: str, repl):
    """Copy of e with every subexpression whose text is `find` replaced by repl."""
    from .lang import Expr
    if show(e) == find:
        return copy.deepcopy(repl)
    e = copy.copy(e)
    for k, v in list(vars(e).items()):
        if isinstance(v, Expr):
            setattr(e, k, _subst(v, find, repl))
        elif isinstance(v, list):
            setattr(e, k, [_subst(x, find, repl) if isinstance(x, Expr) else x for x in v])
    return e


def _subst_quant(e, old: str, new: str):
    """Rename a quantified variable everywhere it is bound and used."""
    from .lang import Expr
    e = copy.copy(e)
    if isinstance(e, Quant) and e.var == old:
        e.var = new
    if isinstance(e, Var) and e.name == old:
        e.name = new
        return e
    for k, v in list(vars(e).items()):
        if isinstance(v, Expr):
            setattr(e, k, _subst_quant(v, old, new))
        elif isinstance(v, list):
            setattr(e, k, [_subst_quant(x, old, new) if isinstance(x, Expr) else x for x in v])
    return e


def _subst_bounds(e, find: str, repl):
    """Copy of e where `find` is replaced only as the upper bound of a quantifier."""
    from .lang import Expr
    e = copy.copy(e)
    if isinstance(e, Quant) and show(e.hi) == find:
        e.hi = copy.deepcopy(repl)
    for k, v in list(vars(e).items()):
        if isinstance(v, Expr):
            setattr(e, k, _subst_bounds(v, find, repl))
    return e


def _conj(e):
    if isinstance(e, Binary) and e.op == "&&":
        return _conj(e.left) + _conj(e.right)
    return [e]


def generalized_ensures(fn: Fn, loop: While, terms, prog_fns=None, sample_names=None):
    """The ensures, rewritten as facts about the part of the work the loop has
    done: `result` becomes an accumulator and a bound the loop runs to (len(a),
    n) becomes the loop variable. `result == count(a, x, len(a))` gives
    `c == count(a, x, i)`; `forall k in 0..len(a): a[k] <= result` gives
    `forall k in 0..i: a[k] <= best`. These are the invariants most proofs
    of a scanning loop need, so they are tried first."""
    from .lang import is_arr, modified_vars
    prog_fns = prog_fns or {}
    names = {t.name for t, _ in terms if isinstance(t, Var) and "__" not in t.name}
    all_names = names | {n for n in (sample_names or ()) if "__" not in n}   # arrays too
    index = sorted({x.name for x in walk_expr(loop.cond) if isinstance(x, Var)} & names)
    if getattr(loop, "for_var", None) in names:
        index = [loop.for_var]
    changed = modified_vars(loop.body) if hasattr(loop, "body") else set()
    accs = sorted((all_names & set(changed)) - set(index))
    bounds = [show(Len(Var(p))) for p, t in fn.params if is_arr(t)] + \
             [p for p, t in fn.params if t in (INT, I64)]
    out, seen = [], set()

    def add(c):
        t = show(c)
        if t not in seen:
            seen.add(t)
            out.append(c)
    taken = names | {p for p, _ in fn.params}

    def rename_bound(c):
        # quantified names that clash with a variable get a fresh name (no capture)
        for q in [x for x in walk_expr(c) if isinstance(x, Quant)]:
            if q.var in taken:
                n = 2
                while f"{q.var}{n}" in taken:
                    n += 1
                new = f"{q.var}{n}"
                c = _subst_quant(c, q.var, new)
        return c
    for clause in fn.ensures:
        for c in _conj(clause.expr):
            c = rename_bound(c)
            bound_names = {x.var for x in walk_expr(c) if isinstance(x, Quant)}
            has_result = any(isinstance(x, Result) for x in walk_expr(c))
            versions = [_subst(c, "result", Var(w)) for w in accs if w not in bound_names] if has_result else [c]
            for c1 in versions:
                txt = show(c1)
                for b in bounds:
                    if b in txt:
                        for v in index:
                            if v != b and v not in bound_names:
                                add(_subst_bounds(c1, b, Var(v)))   # only where it bounds a quantifier
                                add(_subst(c1, b, Var(v)))
                if has_result:
                    add(c1)
    # helper folds: every call of a pure definition reachable from the ensures, with its
    # counting argument set to the loop index (or one past it): `b == fibr(i + 1)`,
    # `cur == run_at(a, i)` where the ensures only mentions best(a, len(a))
    from .lang import Call as _Call
    params = {p for p, _ in fn.params}
    calls, seen_fns, stack = [], set(), [c.expr for c in fn.ensures]
    while stack:
        e = stack.pop()
        for x in walk_expr(e):
            if isinstance(x, _Call) and x.name in prog_fns and prog_fns[x.name].status == "pure":
                calls.append(x)
                if x.name not in seen_fns and prog_fns[x.name].pure_body is not None:
                    seen_fns.add(x.name)
                    stack.append(prog_fns[x.name].pure_body)
    done_calls = set()
    for call in calls:
        callee = prog_fns[call.name]
        for pos, arg in enumerate(call.args):
            if pos >= len(callee.params) or callee.params[pos][1] not in (INT, I64):
                continue
            others = [a for k, a in enumerate(call.args) if k != pos]
            if any(isinstance(x, Var) and x.name not in params for o in others for x in walk_expr(o)):
                continue
            for v in index:
                for idx in (Var(v), Binary("+", Var(v), IntLit(1))):
                    nc = _Call(call.name, [idx if k == pos else copy.deepcopy(a) for k, a in enumerate(call.args)])
                    key = show(nc)
                    if key in done_calls:
                        continue
                    done_calls.add(key)
                    for w in accs:
                        add(Binary("==", Var(w), nc))
    return out


def candidates(prog: Program, fn: Fn, loop: While, samples, bad_env):
    """Simple facts that held at this loop's head on every sampled run and
    are false in the state the prover complained about."""
    terms = _terms(fn, loop, samples)
    existing = {show(i) for i in loop.invariants}
    cands = []

    def add(expr, holds):
        txt = show(expr)
        if txt in existing or txt in (show(c) for c, _ in cands):
            return
        try:
            if not all(holds(s) for s in samples):
                return
            if bad_env is not None and holds(bad_env):
                return
        except (KeyError, TypeError, ZeroDivisionError, IndexError, Violation, OutOfFuel, RecursionError):
            return
        cands.append((expr, holds))

    interp0 = Interp(prog, fuel=20_000, check_contracts=False)

    def ev0(c, e):
        interp0.fuel = 20_000          # per evaluation: one shared budget ran out after a few candidates
        return bool(interp0.ev(c, dict(e), fn))
    common = set(samples[0]) if samples else set()
    for smp in samples[1:]:
        common &= set(smp)
    for g in generalized_ensures(fn, loop, terms, prog.fns, common):
        add(g, lambda e, c=g: ev0(c, e))
    # the ensures' quantifiers with one bound replaced by a loop variable:
    # "what the loop has established about the part it has scanned so far"
    for q in _quants(fn):
        for v, _ in terms:
            if not isinstance(v, Var) or v.name == q.var:
                continue
            for cand in (dataclasses.replace(q, lo=Var(v.name)), dataclasses.replace(q, hi=Var(v.name))):
                if any(isinstance(x, Result) for x in walk_expr(cand)):
                    continue
                add(cand, lambda e, c=cand: ev0(c, e))
    # two pointers moving toward each other: i + j == len(a) - 1, or == len(a)
    vterms = [(t, f) for t, f in terms if isinstance(t, Var) and "__" not in t.name]
    lterms = [(t, f) for t, f in terms if not isinstance(t, Var)] + \
             [(Var(p), (lambda e, p=p: e[p])) for p, t in fn.params if t in (INT, I64)]
    for i, (a, fa) in enumerate(vterms):
        for b, fb in vterms[i + 1:]:
            for t, ft in lterms:
                for k in (1, 0):
                    rhs = Binary("-", t, IntLit(k)) if k else t
                    add(Binary("==", a, Binary("-", rhs, b)),
                        lambda e, fa=fa, fb=fb, ft=ft, k=k: fa(e) == ft(e) - k - fb(e))
    for i, (a, fa) in enumerate(terms):
        add(Binary(">=", a, IntLit(0)), lambda e, fa=fa: fa(e) >= 0)
        for j, (b, fb) in enumerate(terms):
            if i == j:
                continue
            add(Binary("<=", a, b), lambda e, fa=fa, fb=fb: fa(e) <= fb(e))
            if i < j:
                add(Binary("==", a, b), lambda e, fa=fa, fb=fb: fa(e) == fb(e))
            add(Binary("<", a, b), lambda e, fa=fa, fb=fb: fa(e) < fb(e))
    # x == f(y) for pure int -> int definitions, e.g. s == triangle(i)
    pures = [f for f in prog.fns.values() if f.status == "pure" and f.ret == INT
             and len(f.params) == 1 and f.params[0][1] == INT]
    interp = Interp(prog, fuel=10_000, check_contracts=False)
    for pf in pures:
        for a, fa in terms:
            for b, fb in terms:
                if isinstance(a, Var) and isinstance(b, Var) and a.name != b.name:
                    call = Call(pf.name, [b])
                    add(Binary("==", a, call),
                        lambda e, fa=fa, fb=fb, pf=pf: (setattr(interp, "fuel", 10_000) or
                                                         fa(e) == interp.call(pf.name, [fb(e)])))
    return [c for c, _ in cands]


def _with_invariants(body, line, extra):
    new = copy.deepcopy(body)
    for s in walk_stmts(new):
        if isinstance(s, While) and s.line == line:
            s.invariants = list(s.invariants) + [copy.deepcopy(x) for x in extra]
    return new


def _failures(prog, fn, body, timeout_ms=3000):
    obs = FnVerifier(prog, fn, timeout_ms, body=body).run()
    return [o for o in obs if o.status != "proved"]


def suggest_invariants(prog: Program, fn: Fn, ob: dict, state: dict | None, inputs: dict | None,
                       max_checks=24, budget_s=45.0, check_ms=3000):
    """Look for loop invariants that make every obligation of `fn` prove.
    Returns a list of {loop_line, add: [text], checked: True} (possibly empty)."""
    loops = [s for s in walk_stmts(fn.body) if isinstance(s, While)]
    if not loops:
        return []
    if ob["kind"].startswith("loop") and any(l.line == ob["line"] for l in loops):
        loops = [l for l in loops if l.line == ob["line"]]
    import time as _time
    deadline = _time.monotonic() + budget_s     # a search must not hold up the answer for long
    samples = loop_samples(prog, fn)
    bad = None
    if state is not None and inputs is not None:
        bad = dict(inputs)
        bad.update(state)
    out, checks = [], 0
    for loop in loops:
        ss = samples.get(loop.line, [])
        if len(ss) < 3:
            continue
        cands = candidates(prog, fn, loop, ss, bad)
        if bad is not None and not cands:
            cands = candidates(prog, fn, loop, ss, None)
        cands = cands[:14]
        # one at a time first: the smallest fix is the most readable
        for c in cands:
            if checks >= max_checks or _time.monotonic() > deadline:
                break
            checks += 1
            if not _failures(prog, fn, _with_invariants(fn.body, loop.line, [c]), check_ms):
                out.append({"loop_line": loop.line, "add": [show(c)], "checked": True})
                return out
        # then all of them together, trimmed to what is needed
        if cands and checks < max_checks and _time.monotonic() < deadline:
            checks += 1
            if not _failures(prog, fn, _with_invariants(fn.body, loop.line, cands), check_ms):
                keep = list(cands)
                for c in list(cands):
                    if checks >= max_checks or _time.monotonic() > deadline:
                        break
                    trial = [x for x in keep if x is not c]
                    checks += 1
                    if not _failures(prog, fn, _with_invariants(fn.body, loop.line, trial), check_ms):
                        keep = trial
                out.append({"loop_line": loop.line, "add": [show(c) for c in keep], "checked": True})
                return out
    return out
