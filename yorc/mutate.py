"""Contract strength: break the body in small ways and check that the
function's own annotations reject each broken version. If no broken body
is ever rejected, the contract has not been shown to constrain anything."""
from __future__ import annotations

import copy
import random

from .lang import (Fn, IntLit, BoolLit, Unary, Binary, Return, Assign, AssignIndex, Assert, If, While,
                   Let, Print, ExprStmt, walk_stmts, walk_expr, BOOL, INT, ARR, ArrLit, show, AssignPath, StructLit, show_path,
                   Expr)
from .verify import FnVerifier
from .symexec import equivalent

CMP = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "=="}
ARITH = {"+": "-", "-": "+", "*": "+"}


def _code_exprs(stmt):
    """Expressions that run, not invariants or asserts."""
    if isinstance(stmt, (Let, Assign)):
        return [stmt.value]
    if isinstance(stmt, AssignIndex):
        return [stmt.idx, stmt.value]
    if isinstance(stmt, AssignPath):
        return [p for p in stmt.path if isinstance(p, Expr)] + [stmt.value]
    if isinstance(stmt, If):
        return [stmt.cond]
    if isinstance(stmt, While):
        return [stmt.cond]
    if isinstance(stmt, Return):
        return [stmt.value] if stmt.value is not None else []
    if isinstance(stmt, (Print, ExprStmt)):
        return [getattr(stmt, "value", None) or getattr(stmt, "expr")]
    return []


def _sites(body):
    """Deterministic list of (kind, locator) mutation sites."""
    sites = []
    stmts = list(walk_stmts(body))
    for si, s in enumerate(stmts):
        if isinstance(s, (Assign, AssignIndex, AssignPath)) and not getattr(s, "generated", False):
            sites.append(("delete", si, None, f"line {s.line}: delete `{_stmt_text(s)}`"))
        if isinstance(s, If):
            sites.append(("negate-if", si, None, f"line {s.line}: negate `if {show(s.cond)}`"))
        if isinstance(s, Return) and s.value is not None and not (isinstance(s.value, IntLit) and s.value.value == 0) \
                and s.value.ty is not None and s.value.ty.name in ("int", "i64"):
            sites.append(("return-0", si, None, f"line {s.line}: `return {show(s.value)}` -> `return 0`"))
        if isinstance(s, Return) and s.value is not None and s.value.ty is not None and s.value.ty.name == "arr" \
                and s.value.ty != ARR and not (isinstance(s.value, ArrLit) and not s.value.elems):
            sites.append(("return-empty", si, None, f"line {s.line}: `return {show(s.value)}` -> `return []`"))
        ei = 0
        # the condition and the step a for loop writes for itself are not the user's code
        own = getattr(s, "for_step", False) or getattr(s, "for_var", None) is not None
        for root in _code_exprs(s):
            for e in walk_expr(root):
                if own:
                    pass
                elif isinstance(e, Binary) and e.op in CMP:
                    sites.append(("op", si, ei, f"line {e.line}: `{e.op}` -> `{CMP[e.op]}` in `{show(e)}`"))
                elif isinstance(e, Binary) and e.op in ARITH:
                    sites.append(("op", si, ei, f"line {e.line}: `{e.op}` -> `{ARITH[e.op]}` in `{show(e)}`"))
                elif isinstance(e, Binary) and e.op in ("&&", "||"):
                    alt = "||" if e.op == "&&" else "&&"
                    sites.append(("op", si, ei, f"line {e.line}: `{e.op}` -> `{alt}` in `{show(e)}`"))
                elif isinstance(e, IntLit):
                    sites.append(("lit", si, ei, f"line {e.line}: `{e.value}` -> `{e.value + 1}`"))
                elif isinstance(e, StructLit) and _swap_pair(e) is not None:
                    a, b = _swap_pair(e)
                    sites.append(("swap", si, ei, f"line {e.line}: swap fields `{e.names[a]}` and "
                                                  f"`{e.names[b]}` in `{e.sname} {{ ... }}`"))
                ei += 1
    return sites


def _swap_pair(e):
    """The first two fields of a record literal with the same type, to swap."""
    for a in range(len(e.values)):
        for b in range(a + 1, len(e.values)):
            if e.values[a].ty is not None and e.values[a].ty == e.values[b].ty:
                return a, b
    return None


def _stmt_text(s):
    if isinstance(s, AssignPath):
        return f"{show_path(s.name, s.path)} = {show(s.value)};"
    if isinstance(s, Assign):
        return f"{s.name} = {show(s.value)};"
    if isinstance(s, AssignIndex):
        return f"{s.name}[{show(s.idx)}] = {show(s.value)};"
    return type(s).__name__


def _apply(body, site):
    kind, si, ei, _ = site
    body = copy.deepcopy(body)
    stmts = list(walk_stmts(body))
    s = stmts[si]
    if kind == "delete":
        noop = Assert(BoolLit(True, line=s.line), line=s.line)
        _replace_stmt(body, s, noop)
    elif kind == "negate-if":
        s.cond = Unary("!", s.cond, line=s.line)
        s.cond.ty = BOOL
    elif kind == "return-empty":
        lit = ArrLit([], line=s.line)
        lit.ty = s.value.ty
        s.value = lit
    elif kind == "return-0":
        lit = IntLit(0, line=s.line)
        lit.ty = s.value.ty
        s.value = lit
    else:
        n = 0
        for root in _code_exprs(s):
            for e in walk_expr(root):
                if n == ei:
                    if kind == "lit":
                        e.value += 1
                    elif kind == "swap":
                        a, b = _swap_pair(e)
                        e.values[a], e.values[b] = e.values[b], e.values[a]
                    elif e.op in CMP:
                        e.op = CMP[e.op]
                    elif e.op in ARITH:
                        e.op = ARITH[e.op]
                    else:
                        e.op = "||" if e.op == "&&" else "&&"
                    return body
                n += 1
    return body


def _replace_stmt(stmts, old, new):
    for i, s in enumerate(stmts):
        if s is old:
            stmts[i] = new
            return True
        if isinstance(s, If) and (_replace_stmt(s.then, old, new) or _replace_stmt(s.els, old, new)):
            return True
        if isinstance(s, While) and _replace_stmt(s.body, old, new):
            return True
    return False


RUN_KINDS = {"postcondition": "ensures", "loop invariant": "loop invariant", "termination": "decreases",
             "precondition": "callee precondition"}


def _run_mutant(prog, fn: Fn, body, cases: int = 60):
    """Property-test the changed body (inputs that meet requires, every
    contract checked). Returns the kind of obligation a real run breaks, or
    None. Running first decides most mutants in milliseconds; the solver is
    asked only about the ones no test input exposes (and on hard specs it
    often times out on those, which used to leave them undecided)."""
    import dataclasses
    from .testing import run_tests
    try:
        mfn = dataclasses.replace(fn, body=body)
        mprog = copy.copy(prog)
        mprog.fns = dict(prog.fns)
        mprog.fns[fn.name] = mfn
        res = run_tests(mprog, mfn, cases=cases, max_attempts=cases * 10, fuel=200_000)
    except Exception:
        return None
    f = res.get("failure")
    if not f:
        return None
    k = f["kind"]
    if k == "postcondition" and f["fn"] != fn.name:
        return "callee ensures"
    if k == "precondition" and f["fn"] == fn.name:
        return None          # the input generator's fault, not the mutant's
    return RUN_KINDS.get(k, k)


def mutation_report(prog, fn: Fn, limit: int = 14, timeout_ms: int = 3000):
    sites = _sites(fn.body)
    if len(sites) > limit:
        rng = random.Random(f"mut:{fn.name}")
        sites = sorted(rng.sample(sites, limit), key=lambda x: (x[1], x[2] or 0, x[0]))
    out = []
    for site in sites:
        body = _apply(fn.body, site)
        hit = _run_mutant(prog, fn, body)
        if hit:
            # a real run of the changed body breaks a contract: rejected, no solver needed
            out.append({"mutant": site[3], "verdict": "killed", "killed_by": [hit], "by_running": True})
            continue
        obs = FnVerifier(prog, fn, timeout_ms, body=body).run()
        failed = [o for o in obs if o.status == "failed"]
        unknown = [o for o in obs if o.status == "unknown"]
        if failed:
            verdict = "killed"
        elif unknown:
            verdict = "undecided"
        else:
            verdict = "survived"
        entry = {
            "mutant": site[3],
            "verdict": verdict,
            "killed_by": sorted({o.kind for o in failed}),
        }
        if verdict != "killed":
            # does the change matter at all? compare both bodies directly
            eq, inputs = equivalent(prog, fn, fn.body, body, K=4, timeout_ms=timeout_ms)
            entry["equivalence"] = eq          # equivalent / different / unknown
            entry["equivalence_bounded"] = any(isinstance(x, While) for x in walk_stmts(fn.body))
            if inputs is not None:
                entry["differs_on"] = inputs
            if verdict == "undecided":
                # the solver timed out on the broken body: running it can still
                # show a contract failing, which is as good a rejection
                hit = _run_kills(prog, fn, body, inputs)
                if hit is not None:
                    entry.update(verdict="killed", killed_by=[hit], killed_by_test=True)
                    for k in ("equivalence", "equivalence_bounded", "differs_on"):
                        entry.pop(k, None)
        out.append(entry)
    return out


RUN_KINDS = {"postcondition": "ensures", "loop invariant": "loop invariant is preserved",
             "precondition": "precondition of a call", "termination": "loop measure goes down",
             "assertion": "assert", "missing key": "key in map", "index out of bounds": "index in bounds",
             "division by zero": "no division by zero", "i64 overflow": "no i64 overflow"}
SAFETY = {"missing key", "index out of bounds", "division by zero", "i64 overflow", "assertion"}


def _run_kills(prog, fn, body, hint=None, cases=150):
    """The kind of contract a run of the broken body breaks, or None."""
    from .interp import Interp, Violation, OutOfFuel
    from .testing import gen_value, uses_text
    from .lang import Program
    mfn = copy.copy(fn)
    mfn.body = body
    mprog = Program(dict(prog.fns), prog.source, prog.structs)
    mprog.fns[fn.name] = mfn
    rng = random.Random(f"mutrun:{fn.name}")
    text = uses_text(prog)
    tries = [hint] if hint else []
    tries += [None] * cases
    for inputs in tries:
        if inputs is None:
            inputs = {p: gen_value(rng, t, prog.structs, text) for p, t in fn.params}
        args = [copy.deepcopy(inputs[p]) for p, _ in fn.params]
        try:
            env = dict(zip([p for p, _ in fn.params], copy.deepcopy(args)))
            if not all(Interp(prog, fuel=20_000).ev(c.expr, env, fn) for c in fn.requires):
                continue
        except Exception:
            continue
        # first with loop invariants unchecked, so a broken result shows as the ensures failing
        for skip in (True, False):
            it = Interp(mprog, fuel=50_000)
            it.no_invariants = skip
            try:
                it.call(fn.name, copy.deepcopy(args))
            except Violation as v:
                if v.fn == fn.name and v.kind in RUN_KINDS and not (v.kind in SAFETY and fn.panic):
                    return RUN_KINDS[v.kind]
            except Exception:
                pass
    return None
