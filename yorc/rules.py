"""Locked project rules.

A project can lock the contracts of a module so that they act as project rules rather than as code
anyone may edit: `yor lock F.yor` writes F.rules.json, and from then on every yor command that loads
F.yor (check, next, done, run, call, test, explain, build) refuses a program that weakens a locked
contract. Weakening means any of:

  - a locked function is missing, or its parameters or result type changed
  - a locked `requires` or `ensures` line is gone or changed (adding new ones is fine)
  - a `secret` parameter is no longer secret
  - the effect row gained an entry the lock does not allow (io, panic, diverge, leak)
  - a locked `steps` / `depth` bound is gone or changed
  - the claim went down (proved -> tested -> draft)
  - a locked `pure fn` (a definition the rules use) has a different body

Code, new functions, new ensures and stronger claims are free. Changing a rule is the rule owner's act:
they edit the contract and run `yor lock` again, which shows up in review like an edit to a rules file.
"""
import json
import os

from .lang import Parser, show, LEVEL, YorError


def _norm(t):
    return " ".join(str(t).split())


def _row(fn):
    from .effects import apply_defaults
    if fn.status != "pure" and (fn.panic is None or fn.diverge is None or fn.leak is None):
        apply_defaults(fn)
    return {"io": bool(fn.io), "panic": bool(fn.panic), "diverge": bool(fn.diverge), "leak": bool(fn.leak)}


def lock_of_source(src):
    """The lock for a module's contracts. Bodies are not checked (a scaffold with TODO bodies is fine)."""
    prog = Parser(src).program()
    out = {}
    for name, fn in prog.fns.items():
        e = {"params": [[p, str(t)] for p, t in fn.params], "ret": str(fn.ret), "claim": fn.status}
        if fn.status == "pure":
            e["body"] = _norm(show(fn.pure_body)) if fn.pure_body is not None else ""
        else:
            e["secret"] = sorted(fn.secret)
            e["effects"] = _row(fn)
            e["steps"] = _norm(show(fn.bound_steps)) if fn.bound_steps is not None else None
            e["depth"] = _norm(show(fn.bound_depth)) if fn.bound_depth is not None else None
        e["requires"] = [_norm(c.text) for c in fn.requires]
        e["ensures"] = [_norm(c.text) for c in fn.ensures]
        out[name] = e
    return {"yor_rules": 1, "functions": out}


def lock_path(path):
    return os.path.splitext(path)[0] + ".rules.json"


def problems(prog, lock):
    """Every way the program weakens the lock, as (function, line, message)."""
    out = []
    for name, e in lock.get("functions", {}).items():
        fn = prog.fns.get(name)
        if fn is None:
            out.append((name, 0, f"the locked function '{name}' is missing"))
            continue
        line = fn.line
        if [[p, str(t)] for p, t in fn.params] != e["params"] or str(fn.ret) != e["ret"]:
            out.append((name, line, f"'{name}' changed its locked signature"))
        if e["claim"] == "pure":
            if fn.status != "pure" or _norm(show(fn.pure_body)) != e.get("body"):
                out.append((name, line, f"the locked definition '{name}' changed"))
        else:
            if LEVEL.get(fn.status, 0) < LEVEL.get(e["claim"], 0):
                out.append((name, line, f"'{name}' lowered its locked claim from {e['claim']} to {fn.status}"))
            for p in e.get("secret", []):
                if p not in fn.secret:
                    out.append((name, line, f"'{name}' no longer marks '{p}' secret"))
            row = _row(fn)
            for k, allowed in e.get("effects", {}).items():
                if row.get(k) and not allowed and not (k in ("panic", "diverge") and fn.status == "draft"):
                    out.append((name, line, f"'{name}' added `{k}` to its effects"))
            for k, b in (("steps", fn.bound_steps), ("depth", fn.bound_depth)):
                if e.get(k) is not None and (b is None or _norm(show(b)) != e[k]):
                    out.append((name, line, f"'{name}' changed its locked `{k} <= {e[k]}` bound"))
        have_r = {_norm(c.text) for c in fn.requires}
        for t in e["requires"]:
            if t not in have_r:
                out.append((name, line, f"'{name}' dropped or changed its locked `requires {t}`"))
        have_e = {_norm(c.text) for c in fn.ensures}
        for t in e["ensures"]:
            if t not in have_e:
                out.append((name, line, f"'{name}' dropped or changed its locked `ensures {t}`"))
    return out


def enforce(prog, path=None, lock=None):
    """Raise YorError if the program weakens its lock (F.rules.json next to F.yor, or the lock given)."""
    if lock is None:
        if path is None or not os.path.exists(lock_path(path)):
            return
        with open(lock_path(path)) as fh:
            lock = json.load(fh)
    ps = problems(prog, lock)
    if ps:
        name, line, msg = ps[0]
        more = f" (and {len(ps) - 1} more)" if len(ps) > 1 else ""
        raise YorError(f"{msg}{more}. This contract is a locked project rule "
                       f"({os.path.basename(lock_path(path)) if path else 'rules lock'}): keep it as it was. "
                       f"Only the rule's owner changes it (edit the contract, then `yor lock`); if a request "
                       f"conflicts with it, report the conflict.", line)
