"""yor's effect system.

Everything a function can do besides return a value is one entry in its
effect row, written in one clause:

    effects { io, panic, diverge, leak, steps <= e, depth <= e }

  io           it may print
  panic        it may stop the program early (a failed runtime check, or `panic("...")`)
  diverge      it may run forever
  leak         it may reveal a `secret` parameter through timing or memory access
  steps <= e   it takes at most e loop iterations plus calls
  depth <= e   its calls nest at most e frames deep

The row is an upper bound: a function may do what its row lists and
nothing else. Each entry stands for one family of checks, and listing it
switches that family off for this function:

  io       <-> no print and no call to an io function
  panic    <-> every runtime check (overflow, bounds, division, assert,
               panic) is proved never to fail
  diverge  <-> every loop and recursive call has a measure that goes down
  leak     <-> no branch, index, division or print depends on a secret
  steps/depth bounds <-> the bound is proved, and checked at run time

So one rule covers every effect: what is absent from the row is checked,
at the level of the function's claim (proved by the verifier, tested by
the tests, assumed for trusted functions). And one rule covers calls: a
caller's row must include its callees' rows (for leak: whenever a secret
reaches the callee; for bounds: the callee's bound is charged to the
caller's).

`io` after a signature and `bound steps <= e` / `bound depth <= e` are the
older spellings and mean the same entries. Without an effects clause a
function gets the row its claim implies: a draft may panic and diverge
(nothing is checked; that holds even when it declares a row without them),
every other claim promises neither.
"""
from __future__ import annotations

from .lang import (Program, Fn, YorError, code_calls_of, walk_stmts, walk_expr, stmt_exprs, show,
                   Binary, Unary, Index, ArrRepeat, Call, Assert, Panic, AssignIndex, While, I64)

NAMES = ("io", "panic", "diverge", "leak")


def apply_defaults(fn: Fn):
    """Fill in the row an undeclared function gets from its claim."""
    if fn.status == "pure":
        fn.panic = fn.diverge = fn.leak = False
        return
    if fn.status == "draft":
        # nothing in a draft is checked, so its row always includes panic and
        # diverge; listing them (or leaving them out) changes nothing
        fn.panic = fn.diverge = True
    if fn.panic is None:
        fn.panic = False
    if fn.diverge is None:
        fn.diverge = False
    if fn.leak is None:
        fn.leak = False


def check_effects(prog: Program):
    """A caller's row must include each callee's panic and diverge (io is
    checked by the type checker, leak by the secret-flow check, bounds by
    the verifier)."""
    fns = prog.fns
    for fn in fns.values():
        if fn.status == "pure":
            continue
        for c in sorted(code_calls_of(fn)):
            callee = fns[c]
            if callee.status == "pure":
                continue
            for eff, word in (("panic", "may stop the program early"), ("diverge", "may run forever")):
                if getattr(callee, eff) and not getattr(fn, eff):
                    raise YorError(
                        f"'{fn.name}' calls '{c}', which {word} ({eff} is in its effects), but the effects "
                        f"of '{fn.name}' don't include {eff}. Add {eff} to the effects of '{fn.name}', or "
                        f"remove it from those of '{c}'.", fn.line)


def row(fn: Fn) -> list:
    """The function's row as a list of entries, in canonical order."""
    out = [n for n in NAMES if (fn.io if n == "io" else getattr(fn, n))]
    out += sorted(getattr(fn, "caps", ()))
    if fn.bound_steps is not None:
        out.append(f"steps <= {show(fn.bound_steps)}")
    if fn.bound_depth is not None:
        out.append(f"depth <= {show(fn.bound_depth)}")
    return out


def row_text(fn: Fn) -> str:
    r = row(fn)
    return "effects { " + ", ".join(r) + " }" if r else "effects { }"


def stop_sites(prog: Program, fn: Fn) -> list:
    """Places where a run could stop early, read off the source: (line, what)."""
    out = []
    if not fn.body:
        return out
    for s in walk_stmts(fn.body):
        if isinstance(s, Panic):
            out.append((s.line, f'panic("{s.message}")'))
        if isinstance(s, Assert):
            out.append((s.line, f"assert {show(s.cond)}"))
            continue
        if isinstance(s, AssignIndex):
            out.append((s.line, f"{s.name}[{show(s.idx)}] = ... (index)"))
        if isinstance(s, While):
            roots = [s.cond]
        else:
            roots = list(stmt_exprs(s))
        for r in roots:
            for e in walk_expr(r):
                if isinstance(e, Binary) and e.op in ("/", "%"):
                    out.append((e.line, f"{show(e)} (division)"))
                elif isinstance(e, (Binary, Unary)) and e.ty == I64 and e.op in ("+", "-", "*"):
                    out.append((e.line, f"{show(e)} (i64 arithmetic)"))
                elif isinstance(e, Index):
                    out.append((e.line, f"{show(e)} (index)"))
                elif isinstance(e, ArrRepeat):
                    out.append((e.line, f"{show(e)} (array length)"))
                elif isinstance(e, Call) and prog.fns[e.name].panic:
                    out.append((e.line, f"call to {e.name}, which may panic"))
    seen, uniq = set(), []
    for x in out:
        if x not in seen:
            seen.add(x)
            uniq.append(x)
    return uniq


def how_backed(fn: Fn) -> str:
    return {"proved": "proved", "tested": "checked by tests", "trusted": "assumed",
            "draft": "not checked (draft)"}.get(fn.status, "")


def summary(prog: Program, fn: Fn) -> dict:
    """For the ledger and for agents: what the row allows and how each
    absent entry is backed."""
    if fn.status == "pure":
        return {"row": [], "declared": False}
    backed = how_backed(fn)
    d = {"row": row(fn), "declared": fn.effects_declared}
    d["io"] = "may print" if fn.io else "never prints (checked by the type checker)"
    if fn.panic:
        d["panic"] = "may stop early"
    else:
        d["panic"] = f"never stops early ({backed})"
    if fn.diverge:
        d["diverge"] = "may run forever"
    else:
        d["diverge"] = ("always finishes (" + ("proved" if fn.status == "proved" else
                                              "runs that took too long are reported, not proved" if fn.status == "tested"
                                              else backed) + ")")
    if fn.secret:
        d["leak"] = ("may reveal " + ", ".join(sorted(fn.secret))) if fn.leak else \
            "timing and memory accesses don't depend on " + ", ".join(sorted(fn.secret)) + " (checked on the source)"
    elif fn.leak:
        d["leak"] = "may reveal secrets passed to it"
    if fn.caps:
        d["named"] = sorted(fn.caps)
    if fn.labels:
        d["labels"] = dict(fn.labels)
    if fn.ret_label:
        d["result_label"] = fn.ret_label
    return d


def english(prog: Program, fn: Fn) -> list:
    """One line per row entry, for `yor explain`."""
    if fn.status == "pure":
        return []
    backed = how_backed(fn)
    lines = []
    lines.append("It may print." if fn.io else "It never prints.")
    if fn.panic:
        n = len(stop_sites(prog, fn))
        where = f" ({n} place{'s' if n != 1 else ''} where a check can stop it)" if n else ""
        lines.append(f"It may stop the program early{where}.")
    elif fn.status == "draft":
        lines.append("It claims never to stop early, but as a draft nothing checks that.")
    else:
        lines.append(f"It never stops the program early ({backed}).")
    if fn.diverge:
        lines.append("It may run forever.")
    elif fn.status == "proved":
        lines.append("It always finishes (proved).")
    elif fn.status == "tested":
        lines.append("It is expected to finish; tests report runs that take too long but don't prove it.")
    elif fn.status == "trusted":
        lines.append("It is assumed to finish.")
    if fn.bound_steps is not None:
        lines.append(f"It takes at most {show(fn.bound_steps)} steps (loop iterations plus calls) ({backed}).")
    if fn.bound_depth is not None:
        lines.append(f"Its calls nest at most {show(fn.bound_depth)} frames deep ({backed}).")
    if fn.secret:
        names = ", ".join(sorted(fn.secret))
        if fn.leak:
            lines.append(f"It may reveal {names} through its timing or memory accesses (leak is in its effects).")
        else:
            lines.append(f"Its timing and memory accesses don't depend on {names}.")
    for c in sorted(fn.caps):
        desc = prog.effects.get(c, ("", 0))[0]
        lines.append(f"It may do {c}" + (f" ({desc})" if desc else "") + "; its callers must list it too.")
    for p, lab in fn.labels.items():
        lines.append({"private": f"{p} is private: it is never printed, returned unlabeled or passed to an "
                                 f"unlabeled parameter.",
                      "untrusted": f"{p} is untrusted input: it reaches no clean parameter, print or unlabeled "
                                   f"result without a validator.",
                      "clean": f"{p} takes only clean data: never untrusted input that hasn't been validated."}[lab])
    for w in (fn.ret_label or "").split():
        lines.append({"private": "Its result is private.", "untrusted": "Its result is untrusted input.",
                      "clean": "It is a validator: its result counts as clean (it must back its ensures).",
                      "public": "It is a redactor: its result is no longer private (it must back its ensures)."
                      }[w])
    return lines
