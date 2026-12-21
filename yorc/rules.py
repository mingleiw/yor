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

The lock lives in F.yor itself (since lock v1 inline): a comment block at the top names the locked
functions and says what a rule is, and the last line holds the lock, so the rules travel with the
code when the file is copied, handed to another agent or pasted elsewhere. `yor lock --json` still
writes the older F.rules.json beside the file; when both exist, the .rules.json file is used.
"""
import hashlib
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


MARK = "// yor-rules-lock v1 "
HEAD = "// PROJECT RULES (locked by `yor lock`)"


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def header(lock):
    names = list(lock.get("functions", {}))
    return "\n".join([
        HEAD,
        "// The contracts of " + ", ".join(names) + " are project rules: their requires, ensures,",
        "// effects, secret parameters, steps bounds and claims. yor refuses code that weakens one. Adding",
        "// code, functions, ensures or a stronger claim is fine. Only a rule's owner changes it (edit the",
        "// contract, then `yor lock`); if a request conflicts with a rule, keep the rule and report the conflict.",
        "// Effects the rules allow (a function may do less): " + "; ".join(
            f"{n}: {', '.join(k for k, v in e.get('effects', {}).items() if v) or 'none'}"
            for n, e in lock.get("functions", {}).items() if e.get("claim") != "pure") + ".",
        "// The lock is the last line of this file.",
    ])


def strip_inline(src):
    """The source without an inline lock (header block and lock line)."""
    lines = src.split("\n")
    out, in_head = [], False
    for ln in lines:
        if ln.startswith(HEAD):
            in_head = True
            continue
        if in_head and ln.startswith("// "):
            continue
        in_head = False
        if ln.startswith(MARK):
            continue
        out.append(ln)
    return "\n".join(out).strip("\n") + "\n"


def inline_source(src, lock=None):
    """src with its contracts locked inline: the header at the top, the lock as the last line."""
    body = strip_inline(src)
    lock = lock or lock_of_source(body)
    text = json.dumps(lock, separators=(",", ":"), sort_keys=True)
    return header(lock) + "\n\n" + body.lstrip("\n") + "\n" + MARK + "sha=" + _digest(text) + " " + text + "\n"


def inline_lock(src):
    """(lock, problem): the lock written in src, None when src has none, or a problem when it is damaged."""
    has_head = any(ln.startswith(HEAD) for ln in src.split("\n"))
    marks = [ln for ln in src.split("\n") if ln.startswith(MARK)]
    if not marks:
        return None, ("this file says its contracts are locked project rules, but its lock line (the last "
                      "line, starting `" + MARK.strip() + "`) is missing" if has_head else None)
    m = re.match(r"sha=([0-9a-f]{12}) (.*)$", marks[-1][len(MARK):])
    if not m or _digest(m.group(2)) != m.group(1):
        return None, "this file's project rules lock (its last line) was edited by hand"
    try:
        return json.loads(m.group(2)), None
    except ValueError:
        return None, "this file's project rules lock (its last line) is damaged"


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
    where = "rules lock"
    if lock is None:
        if path is not None and os.path.exists(lock_path(path)):
            with open(lock_path(path)) as fh:
                lock = json.load(fh)
            where = os.path.basename(lock_path(path))
        else:
            lock, bad = inline_lock(prog.source or "")
            if bad:
                raise YorError(bad + ". Restore it as it was (`git diff` shows it): only the rules' owner "
                               "re-locks a module with `yor lock`.", 1)
            if lock is None:
                return
            where = "locked in this file, see its first lines"
    ps = problems(prog, lock)
    if ps:
        name, line, msg = ps[0]
        more = f" (and {len(ps) - 1} more)" if len(ps) > 1 else ""
        raise YorError(f"{msg}{more}. This contract is a locked project rule "
                       f"({where}): keep it as it was. "
                       f"Only the rule's owner changes it (edit the contract, then `yor lock`); if a request "
                       f"conflicts with it, report the conflict.", line)
