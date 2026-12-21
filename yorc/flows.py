"""Named effects and data labels: the rules a project usually writes in prose, as checks.

Named effects (capabilities). `effect db "database access";` at the top of a file declares a new
effect, and a function lists it in its row like io: `effects { db }`. The rule is the one io already
follows: a caller's row must include every named effect of the functions it calls. So "only the
repository layer touches the database" is "only repo_* functions have db in their row", and "this
module never talks to the network" is "no row here has net". The functions that really do the thing
are the module's host bindings, written as `trusted "..." fn` with the effect in their row.

Data labels. A parameter may be labeled

  private    personal or confidential data (an email, a token, an address): it may not be printed,
             returned from a function whose result isn't `private`, or passed to a parameter that isn't
             `private` (or `secret`). It may decide branches; for timing, use `secret`.
  untrusted  data from outside (a request, user text): it may not be printed or passed to a function
             with `io` whose parameter isn't `untrusted` (unless the row has `taint`), and never to a
             `clean` parameter. It may be returned: the caller's copy is untrusted too.
  clean      a sink: only data that is not untrusted may be passed here (a query, a shell command, a
             log line).

and a result may be labeled `private`, `untrusted`, `clean` or `public`. `-> clean T` makes the
function a validator: its result counts as clean although its inputs are untrusted. `-> public T`
makes it a redactor: its result is no longer private. Both are the only way data loses a label, so a
validator or redactor must promise something about its result (an `ensures` that mentions `result`)
and back it with evidence (claim tested or proved); a project lock fixes the set of them.

Values carry labels through `let`, assignment, array and field writes, operators, `if ... then ...
else` and calls (a call's result has the labels of its arguments, minus what a validator or redactor
removes, plus its result label). `len(x)` carries none. These are explicit flows, as in the usual
taint checkers: a branch on a private value doesn't make what the branch computes private.
"""
from __future__ import annotations

from .lang import (Program, Fn, YorError, walk_stmts, walk_expr, stmt_exprs, Expr, Var, Len, Call, Let,
                   Assign, AssignIndex, AssignPath, Print, Return, Result, LEVEL)

KIND = {"private": "P", "untrusted": "U"}
WORD = {"P": "private", "U": "untrusted"}


def check_caps(prog: Program):
    """A caller's row includes each callee's named effects; pure fns have none."""
    for fn in prog.fns.values():
        if fn.status == "pure":
            continue
        for e in _calls(fn):
            callee = prog.fns.get(e.name)
            if callee is None or callee.status == "pure":
                continue
            missing = sorted(callee.caps - fn.caps)
            if missing:
                m = missing[0]
                desc = prog.effects.get(m, ("", 0))[0]
                raise YorError(
                    f"'{fn.name}' calls '{e.name}', which has the effect {m}" + (f" ({desc})" if desc else "")
                    + f", but the effects of '{fn.name}' don't include {m}. Add {m} to its effects if it may "
                    f"do that, or don't call '{e.name}' from here.", e.line)


def _calls(fn):
    if not fn.body:
        return
    for s in walk_stmts(fn.body):
        for r in stmt_exprs(s):
            for e in walk_expr(r):
                if isinstance(e, Call):
                    yield e


def labels_of(e, env, prog) -> set:
    """The labels a value computed by e carries: 'P' (private), 'U' (untrusted), and, while summaries
    are computed, ('arg', p) for each parameter p of the function it flows from."""
    if e is None:
        return set()
    if isinstance(e, Len):
        return set()
    if isinstance(e, Var):
        return set(env.get(e.name, ()))
    if isinstance(e, Call):
        callee = prog.fns.get(e.name)
        out = set()
        if callee is None:
            for a in e.args:
                out |= labels_of(a, env, prog)
            return out
        flows = summary(prog, callee)
        for a, (p, _) in zip(e.args, callee.params):
            if p in flows:
                out |= labels_of(a, env, prog)
        rl = callee.ret_labels
        if "clean" in rl:
            out.discard("U")
        if "public" in rl:
            out.discard("P")
        for w in rl & set(KIND):
            out.add(KIND[w])
        return out
    out = set()
    for v in vars(e).values():
        if isinstance(v, Expr):
            out |= labels_of(v, env, prog)
        elif isinstance(v, list):
            for x in v:
                if isinstance(x, Expr):
                    out |= labels_of(x, env, prog)
    return out


def summary(prog: Program, fn: Fn) -> set:
    """The parameters whose values may reach fn's result. A pure fn: all of them. A trusted fn (a host
    binding): none, since its result label says what it returns. Others: read off the code, to a
    fixpoint over the call graph."""
    if fn.status == "pure":
        return {p for p, _ in fn.params}
    if fn.status == "trusted" or fn.body is None:
        return set()
    summ = getattr(prog, "_flow_summ", None)
    if summ is None:
        summ = {n: set() for n, f in prog.fns.items() if f.status not in ("pure", "trusted") and f.body}
        prog._flow_summ = summ
        changed = True
        while changed:
            changed = False
            for n in summ:
                f = prog.fns[n]
                env = flow_env(prog, f, {p: {("arg", p)} for p, _ in f.params})
                got = set()
                for st in walk_stmts(f.body):
                    if isinstance(st, Return) and st.value is not None:
                        got |= {t[1] for t in labels_of(st.value, env, prog) if isinstance(t, tuple)}
                if not got <= summ[n]:
                    summ[n] |= got
                    changed = True
    return summ.get(fn.name, set())


def _seed(fn):
    env = {}
    for p, lab in fn.labels.items():
        if lab in KIND:
            env[p] = {KIND[lab]}
    return env


def flow_env(prog: Program, fn: Fn, seed=None) -> dict:
    """Flow-insensitive fixpoint: variable -> labels it may carry."""
    env = _seed(fn) if seed is None else {k: set(v) for k, v in seed.items()}
    stmts = list(walk_stmts(fn.body or []))
    changed = True
    while changed:
        changed = False
        for s in stmts:
            src = set()
            if isinstance(s, (Let, Assign)):
                src = labels_of(s.value, env, prog)
            elif isinstance(s, AssignIndex):
                src = labels_of(s.value, env, prog) | labels_of(s.idx, env, prog)
            elif isinstance(s, AssignPath):
                src = labels_of(s.value, env, prog)
                for p in s.path:
                    if not isinstance(p, str):
                        src |= labels_of(p, env, prog)
            else:
                continue
            have = env.setdefault(s.name, set())
            if not src <= have:
                have |= src
                changed = True
    return env


def _accepts(callee: Fn, pname: str, kind: str) -> bool:
    lab = callee.labels.get(pname)
    if kind == "P":
        return lab == "private" or pname in callee.secret
    # untrusted data may go to any function that can't print it (no io), or that is allowed to (taint)
    return lab == "untrusted" or not callee.io or "taint" in callee.caps


def check_flows(prog: Program, fn: Fn):
    if fn.status == "pure" or fn.body is None:
        return
    if fn.ret_labels & {"clean", "public"}:
        what = "validator" if "clean" in fn.ret_labels else "redactor"
        if LEVEL.get(fn.status, 0) < 1 or fn.status == "trusted":
            raise YorError(f"'{fn.name}' is a {what} (its result is `{fn.ret_label}`), so it needs evidence: "
                           f"make it a tested fn or a proved fn", fn.line)
        if not any(any(isinstance(x, Result) for x in walk_expr(c.expr)) for c in fn.ensures):
            raise YorError(f"'{fn.name}' is a {what} (its result is `{fn.ret_label}`), so it must promise what "
                           f"its result satisfies: add an ensures about result (what makes it "
                           f"{'safe to use' if what == 'validator' else 'safe to show'})", fn.line)
    env = flow_env(prog, fn)
    for s in walk_stmts(fn.body):
        for r in stmt_exprs(s):
            for e in walk_expr(r):
                if isinstance(e, Call):
                    _check_call(prog, fn, env, e)
        if isinstance(s, Print):
            ks = labels_of(s.value, env, prog)
            if "P" in ks:
                raise YorError(f"'{fn.name}' prints private data; private data never goes to output or logs. "
                               f"Print a redacted value (a `-> public` function) or leave it out", s.line)
            if "U" in ks and "taint" not in fn.caps:
                raise YorError(f"'{fn.name}' prints untrusted input (a project rule: untrusted data never reaches "
                               f"output or logs); leave it out, or print a validated value (a `-> clean` "
                               f"function)", s.line)
        if isinstance(s, Return) and s.value is not None:
            ks = labels_of(s.value, env, prog)
            if "P" in ks and not fn.ret_labels & {"private", "public"}:
                raise YorError(f"'{fn.name}' returns private data, but its result isn't labeled private; label "
                               f"it `-> private ...`, or return a redacted value", s.line)
            # untrusted data may be returned: callers see the result as untrusted (a call's result carries
            # its arguments' labels), and a query's shape is a requires/ensures rule


def _check_call(prog, fn, env, e):
    callee = prog.fns.get(e.name)
    if callee is None or callee.status == "pure":
        return
    for arg, (pname, _) in zip(e.args, callee.params):
        ks = labels_of(arg, env, prog)
        if "U" in ks and callee.labels.get(pname) == "clean":
            raise YorError(f"'{fn.name}' passes untrusted input to '{e.name}', whose parameter '{pname}' only "
                           f"takes clean data; validate it first with a `-> clean` function", e.line)
        for k in sorted(x for x in ks if isinstance(x, str)):
            if k == "U" and "taint" in fn.caps:
                continue
            if not _accepts(callee, pname, k):
                raise YorError(f"'{fn.name}' passes {WORD[k]} data to '{e.name}', whose parameter '{pname}' "
                               f"isn't labeled {WORD[k]}; label it `{pname}: {WORD[k]} ...` (then '{e.name}' "
                               f"must keep it {WORD[k]})"
                               + (", or validate it first" if k == "U" else ", or pass a redacted value"), e.line)
