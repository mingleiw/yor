"""Locked project rules.

A project can lock the contracts of a module so that they act as project rules rather than as code
anyone may edit: `yor lock F.yor` writes the lock (into F.yor, see below), and from then on every yor command that loads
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
  - a locked named effect (`effect db "...";`) is no longer declared
  - a locked rule block (see Module rules) is gone or changed
  - the code breaks a locked policy (see Project policies)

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
its effects within the rule's `effects { ... }` (when given; built-in and declared named effects such as
net, nondet, taint or db count too) and mark each `secret p` parameter secret.
Every yor command checks this whenever it parses the module, lock or no lock: a rule is code. A lock also
records the module's rules, so dropping or changing one is a weakening.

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
`yor rules F.yor` lists every project rule: rule blocks, policies, labels and named effects, and the
locked contracts.

Where the lock lives. By default in F.yor itself: `yor lock` writes a `// PROJECT RULES` comment block at
the top (the locked functions with the effects each may have, the rule blocks and the policies, in short)
and the whole lock, with a checksum, as the last line (`// yor-rules-lock v1 sha=... {...}`), so the rules
travel with the code when the file is copied, handed to another agent or pasted elsewhere. A lock line
that was edited by hand, or a header whose lock line is gone, is refused. `yor lock --json` writes the
older F.rules.json beside the file instead; when F.rules.json exists it is the lock (and `yor lock`,
`yor rules import --write` keep writing there). read_lock() finds the lock in either place.
"""
import fnmatch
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
    named = sorted(n for n, (_, ln) in getattr(prog, "effects", {}).items() if ln)   # declared, not built in
    lk = {"yor_rules": 1, "functions": out,
          "validators": sorted(n for n, f in prog.fns.items() if f.ret_labels & {"clean", "public"}),
          "trusted": sorted(n for n, f in prog.fns.items() if f.status == "trusted"),
          "module_rules": {r.name: _norm(r.source) for r in getattr(prog, "rules", [])}}
    if named:
        lk["named_effects"] = named
    if policies:
        lk["policies"] = policies
    return lk


def fn_text(fn):
    return _norm(fn.source)


def lock_path(path):
    return os.path.splitext(path)[0] + ".rules.json"


MARK = "// yor-rules-lock v1 "
HEAD = "// PROJECT RULES (locked by `yor lock`)"


def _digest(text):
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _short(text, n=110):
    text = " ".join(str(text).split())
    return text if len(text) <= n else text[:n - 3] + "..."


def header(lock):
    """The comment block at the top of a file with an inline lock: what is locked, in short."""
    from .rulescli import describe as policy_text
    from .lang import HOST_SRC
    fns = {n: e for n, e in lock.get("functions", {}).items()     # built-in host bindings are the language's
           if not (n in HOST_SRC and e.get("claim") == "trusted")}
    out = [
        HEAD,
        "// The contracts of " + (", ".join(fns) or "no function") + " are project rules: their requires,",
        "// ensures, effects, labels, secret parameters, steps bounds and claims. yor refuses code that weakens",
        "// one. Adding code, functions, ensures or a stronger claim is fine. Only a rule's owner changes a rule",
        "// (edit it, then `yor lock --owner`); if a request conflicts with a rule, keep the rule and report",
        "// `NOT DONE: conflicts with project rule ...`. `yor rules F.yor` lists every rule in full.",
        "// Effects the rules allow (a function may do less): " + "; ".join(
            f"{n}: {', '.join([k for k, v in e.get('effects', {}).items() if v] + list(e.get('caps', []))) or 'none'}"
            for n, e in fns.items() if e.get("claim") not in ("pure", "trusted")) + ".",
    ]
    if lock.get("module_rules"):
        out.append("// Rule blocks (every matching function keeps them): "
                   + "; ".join(f'"{_short(r, 60)}"' for r in lock["module_rules"]) + ".")
    for pol in lock.get("policies", []):
        try:
            what = policy_text(pol)
        except (KeyError, TypeError):
            what = pol.get("kind", "")
        out.append(f"// Policy {pol.get('id', '')}: " + _short(pol.get("md") or what))
    if lock.get("named_effects"):
        out.append("// Named effects: " + ", ".join(lock["named_effects"]) + ".")
    out.append("// The lock is the last line of this file; never edit it or this comment block.")
    return "\n".join(out)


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


def read_lock(path=None, src=None):
    """(lock, where, storage) for a module: F.rules.json beside it when that exists (storage "json"), else
    the lock written into the file (storage "inline"), else (None, None, None). `src` is the file's text when
    already read (otherwise it is read from path). A damaged inline lock raises YorError."""
    if path is not None and os.path.exists(lock_path(path)):
        with open(lock_path(path)) as fh:
            return json.load(fh), os.path.basename(lock_path(path)), "json"
    if path is not None and os.path.exists(path):
        with open(path) as fh:          # the module's own file: a file it `use`s keeps its own lock
            src = fh.read()
    lock, bad = inline_lock(src or "")
    if bad:
        raise YorError(bad + ". Restore it as it was (`git diff` shows it): only the rules' owner "
                       "re-locks a module, with `yor lock --owner`.", 1)
    if lock is None:
        return None, None, None
    return lock, "locked in this file, see its first lines", "inline"


def write_lock(path, lock, storage="inline"):
    """Write the lock: into F.yor (header at the top, lock as the last line) or as F.rules.json. Writing
    F.rules.json takes any inline lock out of F.yor, since F.rules.json would be the lock in force."""
    with open(path) as fh:
        src = fh.read()
    if storage == "json":
        with open(lock_path(path), "w") as fh:
            json.dump(lock, fh, indent=1)
        if inline_lock(src) != (None, None) or any(ln.startswith(HEAD) for ln in src.split("\n")):
            with open(path, "w") as fh:
                fh.write(strip_inline(src))
        return lock_path(path)
    with open(path, "w") as fh:
        fh.write(inline_source(src, lock))
    return path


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
    declared = getattr(prog, "effects", {})
    for nm in lock.get("named_effects", []):
        if nm not in declared:
            out.append(("", 0, f"the locked named effect `{nm}` is no longer declared (`effect {nm} \"...\";`)"))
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
    """Raise YorError if the program weakens its lock (F.rules.json next to F.yor, the lock written into F.yor,
    or the lock given)."""
    where = "rules lock"
    if lock is None:
        lock, where, _ = read_lock(path, prog.source or "")
        if lock is None:
            return
    ps = problems(prog, lock)
    if ps:
        name, line, msg = ps[0]
        listed = "; ".join(m for _, _, m in ps[:5]) + (f"; and {len(ps) - 5} more" if len(ps) > 5 else "")
        if all("which breaks" in m for _, _, m in ps[:5]):
            # policies: rules about all code, new code included; the code has to change, not the rule
            raise YorError(f"{listed}. {'These are' if len(ps) > 1 else 'This is a'} locked project "
                           f"rule{'s' if len(ps) > 1 else ''} ({where}): change the code to keep "
                           f"{'them' if len(ps) > 1 else 'it'}. {CONFLICT}", line)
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
                if not getattr(fn, "host", None):     # a built-in host binding is where the effect comes from
                    extra += sorted(c for c in fn.caps if c not in r.effects)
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


def _labels_of(fn):
    parts = [f"{p} {lab}" for p, lab in sorted(fn.labels.items())]
    if fn.ret_label:
        parts.append(f"result {fn.ret_label}")
    return ", ".join(parts)


def describe_data(prog, lock=None):
    """The rules on the module's project rules as JSON-able data (what `yor rules F.yor --json` prints)."""
    from .rulescli import describe as policy_text
    out = {"rule_blocks": [], "named_effects": [], "labels": [], "policies": [], "locked": []}
    for r in getattr(prog, "rules", []):
        pat = "every function" if not r.params and r.ret is None else \
            f"every fn({', '.join(f'{p}: {t}' for p, t in r.params)})" + (f" -> {r.ret}" if r.ret is not None else "")
        out["rule_blocks"].append({"name": r.name, "line": r.line, "covers": pat, "requires": list(r.requires),
                                   "ensures": list(r.ensures),
                                   "effects": sorted(r.effects) if r.effects is not None else None,
                                   "secret": list(r.secrets)})
    for nm, (desc, ln) in getattr(prog, "effects", {}).items():
        users = sorted(n for n, f in prog.fns.items() if nm in f.caps and not getattr(f, "host", None))
        if ln or users:      # built-in ones (net, nondet, taint) only when some function has them
            out["named_effects"].append({"effect": nm, "description": desc, "declared": bool(ln),
                                         "functions": users})
    for n, f in prog.fns.items():
        if not getattr(f, "host", None) and (f.labels or f.ret_label):
            out["labels"].append({"function": n, "labels": _labels_of(f)})
    for pol in (lock or {}).get("policies", []):
        out["policies"].append({"id": pol.get("id"), "rule": policy_text(pol), "md": pol.get("md"),
                                "source": pol.get("source")})
    for name, e in (lock or {}).get("functions", {}).items():
        out["locked"].append(dict(e, function=name))
    if lock:
        out["validators"] = lock.get("validators", [])
        out["trusted"] = lock.get("trusted", [])
    return out


def describe(prog, lock=None):
    """Every project rule in plain text: rule blocks, named effects, data labels, the lock's policies (with
    the md text they came from), then each locked function's contract."""
    d = describe_data(prog, lock)
    lines = []
    for r in d["rule_blocks"]:
        lines.append(f"- rule \"{r['name']}\" (line {r['line']}), for {r['covers']}:")
        lines += [f"    requires {t}" for t in r["requires"]] + [f"    ensures {t}" for t in r["ensures"]]
        if r["effects"] is not None:
            lines.append(f"    effects at most {{ {', '.join(r['effects'])} }}")
        lines += [f"    `{p}` is secret" for p in r["secret"]]
    for e in d["named_effects"]:
        who = ", ".join(e["functions"]) or "no function"
        desc = f" ({e['description']})" if e["description"] else ""
        lines.append(f"- effect `{e['effect']}`{desc}: only functions with it in their effects reach it, and "
                     f"their callers must list it too; now in {who}")
    if d["labels"]:
        lines.append("- data labels (private data is never printed; untrusted data reaches a clean parameter only "
                     "through a `-> clean` validator):")
        lines += [f"    {x['function']}: {x['labels']}" for x in d["labels"]]
    for p in d["policies"]:
        lines.append(f"- {p['id']}: {p['rule']}" + (f"\n    from {p['source']}: \"{p['md']}\"" if p.get("md") else ""))
    if d.get("validators"):
        lines.append(f"- validators and redactors (where data loses a label; only the rule owner adds them): "
                     f"{', '.join(d['validators'])}")
    if d.get("trusted"):
        lines.append(f"- trusted functions (unchecked code, host bindings): {', '.join(d['trusted'])}")
    for e in d["locked"]:
        name = e["function"]
        if getattr(prog, "fns", {}).get(name) is not None and getattr(prog.fns[name], "host", None):
            continue         # built-in host bindings: their contracts are the language's
        lines.append(f"- {name}: locked contract")
        if e["claim"] == "pure":
            lines.append(f"    definition: {e.get('body', '')}")
            continue
        lines += [f"    requires {t}" for t in e["requires"]] + [f"    ensures {t}" for t in e["ensures"]]
        row = [k for k, v in e.get("effects", {}).items() if v] + list(e.get("caps", []))
        lines.append(f"    effects {{ {', '.join(row)} }}" + (f", steps <= {e['steps']}" if e.get("steps") else ""))
        if e.get("secret"):
            lines.append(f"    secret: {', '.join(e['secret'])}")
        labs = [f"{p} {lab}" for p, lab in e.get("labels", {}).items()] + \
            ([f"result {e['ret_label']}"] if e.get("ret_label") else [])
        if labs:
            lines.append(f"    labels: {', '.join(labs)}")
        lines.append(f"    claim at least: {e['claim']}")
    if not lines:
        return "no project rules (no rule blocks, named effects, labels or lock)"
    return "\n".join(lines)
