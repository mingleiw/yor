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

  - a locked data label on a parameter or result is gone (private, untrusted, clean), or a locked
    function gained a named effect; a host binding (trusted fn) lost one of its named effects
  - a function that is not in the lock became a validator or redactor (`-> clean`, `-> public`)

Code, new functions, new ensures and stronger claims are free. Changing a rule is the rule owner's act:
they edit the contract and run `yor lock` again, which shows up in review like an edit to a rules file.

Project policies. The lock above freezes the contracts that exist; an md file's rules also speak about
code nobody has written yet ("nothing here prints", "every parameter named email is personal data",
"only the repository layer touches the database"). Those are `policies` in the same file, each with the
md text it came from, and every command checks them against every function, new ones included:

  no_effect      functions matching `fns` (globs, minus `except`) may not have `effect` in their row
                 (io, panic, diverge, leak or a named effect); a draft counts as panic and diverge
  label          parameters whose name matches the regex `params`, in functions matching `fns`, carry
                 `label` (private, untrusted or secret; secret counts as private)
  sink           parameters matching `params` of functions matching `fns` are labeled clean
  min_claim      functions matching `fns` claim at least `claim` (tested or proved)
  steps_bound    functions matching `fns` declare a steps bound
  no_new_trusted the only trusted functions (unchecked code, host bindings) are the locked ones
  only_callers   functions matching `callee` are called only from functions matching `callers`
  frozen         the function `fn` keeps exactly its locked text

`yor rules import RULES.md F.yor` writes policies from an md file (mdrules.py); `yor lock` keeps them.
"""
import fnmatch
import json
import os
import re

from .lang import Parser, show, LEVEL, YorError


def _norm(t):
    return " ".join(str(t).split())


def _row(fn):
    from .effects import apply_defaults
    if fn.status != "pure" and (fn.panic is None or fn.diverge is None or fn.leak is None):
        apply_defaults(fn)
    return {"io": bool(fn.io), "panic": bool(fn.panic), "diverge": bool(fn.diverge), "leak": bool(fn.leak)}


def lock_of_source(src, policies=None):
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
            if fn.caps:
                e["caps"] = sorted(fn.caps)
            if fn.labels:
                e["labels"] = dict(sorted(fn.labels.items()))
            if fn.ret_label:
                e["ret_label"] = fn.ret_label
        e["requires"] = [_norm(c.text) for c in fn.requires]
        e["ensures"] = [_norm(c.text) for c in fn.ensures]
        out[name] = e
    lk = {"yor_rules": 1, "functions": out,
          "validators": sorted(n for n, f in prog.fns.items() if f.ret_labels & {"clean", "public"}),
          "trusted": sorted(n for n, f in prog.fns.items() if f.status == "trusted")}
    if policies:
        lk["policies"] = policies
    return lk


def fn_text(fn):
    return _norm(fn.source)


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
            for p, lab in e.get("labels", {}).items():
                now = fn.labels.get(p)
                if now != lab and not (lab == "private" and p in fn.secret):
                    out.append((name, line, f"'{name}' dropped the locked `{lab}` label of parameter '{p}'"))
            for w in set((e.get("ret_label") or "").split()) & {"private", "untrusted"}:
                if w not in fn.ret_labels:
                    out.append((name, line, f"'{name}' dropped the locked `{w}` label of its result"))
            for c in sorted(fn.caps - set(e.get("caps", []))):
                out.append((name, line, f"'{name}' added the effect `{c}`"))
            if e["claim"] == "trusted":
                for c in sorted(set(e.get("caps", [])) - fn.caps):
                    out.append((name, line, f"host binding '{name}' dropped its effect `{c}`, which callers "
                                            f"must declare"))
        have_r = {_norm(c.text) for c in fn.requires}
        for t in e["requires"]:
            if t not in have_r:
                out.append((name, line, f"'{name}' dropped or changed its locked `requires {t}`"))
        have_e = {_norm(c.text) for c in fn.ensures}
        for t in e["ensures"]:
            if t not in have_e:
                out.append((name, line, f"'{name}' dropped or changed its locked `ensures {t}`"))
    if "validators" in lock:
        for name, fn in prog.fns.items():
            if fn.ret_labels & {"clean", "public"} and name not in lock["validators"]:
                kind = "validator (`-> clean`)" if "clean" in fn.ret_labels else "redactor (`-> public`)"
                out.append((name, fn.line, f"'{name}' is a new {kind}; only the rule owner adds those, since "
                                           f"they are where data loses a label"))
    for pol in lock.get("policies", []):
        for name, line, msg in policy_problems(prog, pol, lock):
            src = f" ({pol['source']})" if pol.get("source") else ""
            rule = f"the project rule \"{pol['md']}\"{src}" if pol.get("md") else f"project rule {pol.get('id', '')}"
            out.append((name, line, f"{msg}, which breaks {rule}"))
    return out


def _match(name, globs):
    return any(fnmatch.fnmatchcase(name, g) for g in (globs or []))


def _targets(prog, pol):
    for name, fn in prog.fns.items():
        if fn.status == "pure":
            continue
        if _match(name, pol.get("fns", ["*"])) and not _match(name, pol.get("except", [])):
            yield name, fn


def _has_effect(fn, eff):
    if eff == "io":
        return bool(fn.io)
    if eff in ("panic", "diverge", "leak"):
        return bool(_row(fn)[eff])
    return eff in fn.caps


def _param_rx(pol):
    return re.compile(pol.get("params", ".*"), re.I)


def policy_problems(prog, pol, lock=None):
    """Every way the program breaks one policy, as (function, line, message)."""
    k = pol.get("kind")
    out = []
    if k == "no_effect":
        eff = pol["effect"]
        for name, fn in _targets(prog, pol):
            if eff not in ("io", "panic", "diverge", "leak") and fn.status == "trusted" and \
                    name in (lock or {}).get("trusted", []):
                continue     # a locked host binding is where the effect comes from; the rule is about who calls it
            if _has_effect(fn, eff):
                why = (" (a draft may stop early: make it tested or proved, without panic)"
                       if eff in ("panic", "diverge") and fn.status == "draft" else "")
                out.append((name, fn.line, f"'{name}' has `{eff}` in its effects{why}"))
    elif k in ("label", "sink"):
        want = "clean" if k == "sink" else pol["label"]
        rx = _param_rx(pol)
        for name, fn in _targets(prog, pol):
            for p, _ in fn.params:
                if not rx.search(p):
                    continue
                ok = (p in fn.secret) if want == "secret" else (
                    fn.labels.get(p) == want or (want == "private" and p in fn.secret)
                    or (want == "untrusted" and fn.labels.get(p) == "clean"))   # a sink: validated data only
                if not ok:
                    out.append((name, fn.line, f"parameter '{p}' of '{name}' isn't labeled {want} "
                                               f"(write `{p}: {want} ...`)"))
    elif k == "min_claim":
        need = LEVEL.get(pol["claim"], 0)
        for name, fn in _targets(prog, pol):
            if LEVEL.get(fn.status, 0) < need or (fn.status == "trusted" and pol["claim"] == "proved"
                                                  and name not in (lock or {}).get("trusted", [])):
                out.append((name, fn.line, f"'{name}' is a {fn.status} fn, below the required {pol['claim']}"))
    elif k == "steps_bound":
        for name, fn in _targets(prog, pol):
            if fn.bound_steps is None:
                out.append((name, fn.line, f"'{name}' declares no steps bound"))
    elif k == "no_new_trusted":
        allowed = set((lock or {}).get("trusted", [])) | set(pol.get("allow", []))
        for name, fn in prog.fns.items():
            if fn.status == "trusted" and name not in allowed:
                out.append((name, fn.line, f"'{name}' is new trusted (unchecked) code"))
    elif k == "only_callers":
        from .lang import walk_stmts, walk_expr, stmt_exprs, Call
        for name, fn in prog.fns.items():
            if fn.status == "pure" or not fn.body or _match(name, pol.get("callers", [])):
                continue
            for st in walk_stmts(fn.body):
                for r in stmt_exprs(st):
                    for e in walk_expr(r):
                        if isinstance(e, Call) and _match(e.name, [pol["callee"]]) and e.name != name:
                            out.append((name, e.line, f"'{name}' calls '{e.name}'"))
    elif k == "frozen":
        fn = prog.fns.get(pol["fn"])
        if fn is None:
            out.append((pol["fn"], 0, f"the frozen function '{pol['fn']}' is missing"))
        elif fn_text(fn) != pol["text"]:
            out.append((pol["fn"], fn.line, f"'{pol['fn']}' was edited"))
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
        where = os.path.basename(lock_path(path)) if path else "rules lock"
        if "which breaks the project rule" in msg or "which breaks project rule" in msg:
            raise YorError(f"{msg}{more}. This is a locked project rule ({where}); change the code to keep it. "
                           f"Only the rule's owner changes the rule; if a request conflicts with it, report the "
                           f"conflict.", line)
        raise YorError(f"{msg}{more}. This contract is a locked project rule "
                       f"({where}): keep it as it was. "
                       f"Only the rule's owner changes it (edit the contract, then `yor lock`); if a request "
                       f"conflicts with it, report the conflict.", line)
