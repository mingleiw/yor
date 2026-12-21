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
they edit the contract and run `yor lock --owner` again, which shows up in review like an edit to a rules
file (a plain `yor lock` refuses to write a lock weaker than the one there).

Module rules. A module can also state rules that cover every function, including ones written later:

    rule "no balance may ever become negative"
      for fn(balances: [int]) -> [int]
      requires forall k in 0..len(balances): balances[k] >= 0
      ensures forall k in 0..len(result): result[k] >= 0

applies to every non-pure function that has a parameter `balances: [int]` and returns [int]; `for fn` alone
covers every function. Such a function must carry each listed requires and ensures (word for word), keep
its effects within the rule's `effects { ... }` (when given) and mark each `secret p` parameter secret.
Every yor command checks this whenever it parses the module, lock or no lock: a rule is code. A lock also
records the module's rules, so dropping or changing one is a weakening.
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
    return {"yor_rules": 1, "functions": out,
            "module_rules": {r.name: _norm(r.source) for r in getattr(prog, "rules", [])}}


def lock_path(path):
    return os.path.splitext(path)[0] + ".rules.json"


def problems(prog, lock):
    """Every way the program weakens the lock, as (function, line, message)."""
    out = []
    have = {r.name: r for r in getattr(prog, "rules", [])}
    for name, text in lock.get("module_rules", {}).items():
        r = have.get(name)
        if r is None:
            out.append(("", 0, f"the project rule \"{name}\" is gone"))
        elif _norm(r.source) != text:
            out.append(("", r.line, f"the project rule \"{name}\" changed"))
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
        where = os.path.basename(lock_path(path)) if path else "rules lock"
        listed = "; ".join(m for _, _, m in ps[:5]) + (f"; and {len(ps) - 5} more" if len(ps) > 5 else "")
        raise YorError(f"{listed}. {'These are' if len(ps) > 1 else 'This is a'} locked project "
                       f"rule{'s' if len(ps) > 1 else ''} ({where}): put {'them' if len(ps) > 1 else 'it'} back as "
                       f"{'they were' if len(ps) > 1 else 'it was'}. {CONFLICT}", line)


CONFLICT = ("Changing a project rule is its owner's decision, not part of a change request. If a request "
            "can't be met without breaking it, keep the rule, do the rest, and write in your report: "
            "`NOT DONE: conflicts with project rule <rule>` with the request and the rule (`yor rules F.yor` "
            "lists every rule).")


def matches(rule, fn):
    if fn.status == "pure":
        return False
    have = {p: str(t) for p, t in fn.params}
    if any(have.get(p) != str(t) for p, t in rule.params):
        return False
    return rule.ret is None or str(fn.ret) == str(rule.ret)


def rule_problems(prog):
    """Every function that a module rule covers and doesn't keep, as (function, line, message)."""
    out = []
    for r in getattr(prog, "rules", []):
        pat = "function" if not r.params and r.ret is None else \
            f"fn({', '.join(f'{p}: {t}' for p, t in r.params)})" + (f" -> {r.ret}" if r.ret is not None else "")
        for fn in prog.fns.values():
            if not matches(r, fn):
                continue
            miss = []
            have_r = {_norm(c.text) for c in fn.requires}
            have_e = {_norm(c.text) for c in fn.ensures}
            miss += [f"requires {t}" for t in r.requires if _norm(t) not in have_r]
            miss += [f"ensures {t}" for t in r.ensures if _norm(t) not in have_e]
            miss += [f"`{p}: secret ...` (mark it secret)" for p in r.secrets if p not in fn.secret]
            if r.effects is not None:
                row = _row(fn)
                extra = [k for k, on in row.items() if on and k not in r.effects
                         and not (k in ("panic", "diverge") and fn.status == "draft")]
                miss += [f"no `{k}` in its effects" for k in extra]
            if miss:
                out.append((fn.name, fn.line,
                            f"'{fn.name}' breaks project rule \"{r.name}\" (line {r.line}), which covers every "
                            f"{pat}: it needs " + "; ".join(miss)))
    return out


def check_module_rules(prog):
    ps = rule_problems(prog)
    if ps:
        name, line, msg = ps[0]
        more = "".join(f" Also: {m}." for _, _, m in ps[1:4])
        raise YorError(f"{msg}.{more} A module rule covers every matching function, new ones included: add "
                       f"what it needs. {CONFLICT}", line)


def describe(prog, lock=None):
    """The project rules in plain text: module rules, then each locked function's contract."""
    lines = []
    for r in getattr(prog, "rules", []):
        pat = "every function" if not r.params and r.ret is None else \
            f"every fn({', '.join(f'{p}: {t}' for p, t in r.params)})" + (f" -> {r.ret}" if r.ret is not None else "")
        lines.append(f"- rule \"{r.name}\" (line {r.line}), for {pat}:")
        lines += [f"    requires {t}" for t in r.requires] + [f"    ensures {t}" for t in r.ensures]
        if r.effects is not None:
            lines.append(f"    effects at most {{ {', '.join(sorted(r.effects))} }}")
        lines += [f"    `{p}` is secret" for p in r.secrets]
    for name, e in (lock or {}).get("functions", {}).items():
        lines.append(f"- {name}: locked contract")
        if e["claim"] == "pure":
            lines.append(f"    definition: {e.get('body', '')}")
            continue
        lines += [f"    requires {t}" for t in e["requires"]] + [f"    ensures {t}" for t in e["ensures"]]
        row = [k for k, v in e.get("effects", {}).items() if v]
        lines.append(f"    effects {{ {', '.join(row)} }}" + (f", steps <= {e['steps']}" if e.get("steps") else ""))
        if e.get("secret"):
            lines.append(f"    secret: {', '.join(e['secret'])}")
        lines.append(f"    claim at least: {e['claim']}")
    return "\n".join(lines) if lines else "no project rules (no rule blocks, no lock)"
