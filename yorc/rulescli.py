"""`yor rules import|show|check`: the project rules in force, in English, and where code breaks them."""
import json
import os
import sys

from .lang import YorError, parse


def _read(p):
    with open(p) as fh:
        return fh.read()


def describe(pol):
    k = pol["kind"]
    scope = ", ".join(pol.get("fns", ["*"]))
    scope = "every function" if scope == "*" else f"functions {scope}"
    if pol.get("except"):
        scope += f" except {', '.join(pol['except'])}"
    if k == "no_effect":
        return f"{scope} may not have `{pol['effect']}` in their effects"
    if k == "label":
        return f"in {scope}, parameters matching /{pol['params']}/ are `{pol['label']}`"
    if k == "sink":
        return f"parameters of {scope} take only `clean` data"
    if k == "min_claim":
        return f"{scope} claim at least `{pol['claim']}`"
    if k == "steps_bound":
        return f"{scope} declare a steps bound"
    if k == "no_new_trusted":
        return "no trusted (unchecked) functions beyond the locked ones"
    if k == "only_callers":
        who = ", ".join(pol["callers"]) or "nothing"
        return f"`{pol['callee']}` is called only from {who}"
    if k == "frozen":
        return f"`{pol['fn']}` keeps its exact locked text"
    return k


def run_rules(args):
    from .rules import lock_path, lock_of_source, problems
    if args.action == "import":
        if len(args.paths) != 2:
            print("usage: yor rules import RULES.md F.yor [--write]", file=sys.stderr)
            return 2
        md, f = args.paths
        from .mdrules import import_md, render
        try:
            rep, lock = import_md(_read(f), _read(md), os.path.basename(md))
        except YorError as err:
            print(f"{f}: {err}", file=sys.stderr)
            return 1
        if args.only:
            keep = {x.strip() for x in args.only.split(",") if x.strip()}
            unknown = keep - {p["id"] for p in lock.get("policies", [])}
            if unknown:
                print(f"no policy with id {', '.join(sorted(unknown))}", file=sys.stderr)
                return 2
            lock["policies"] = [p for p in lock.get("policies", []) if p["id"] in keep]
        if args.write:
            with open(lock_path(f), "w") as fh:
                json.dump(lock, fh, indent=1)
        if args.json:
            print(json.dumps({"rules": rep, "written": lock_path(f) if args.write else None}, indent=1))
        else:
            sys.stdout.write(render(rep, os.path.basename(md)))
            if args.write:
                print(f"\nwrote {len(lock.get('policies', []))} policies and the lock of "
                      f"{len(lock['functions'])} functions' contracts to {lock_path(f)}")
            else:
                print("\n(nothing written. Read each policy above: the reading is pattern matching and can be "
                      "wrong. Then `--write` locks them all, or `--write --only R1,R3` the ones you accept.)")
        return 0
    f = args.paths[0]
    if not os.path.exists(lock_path(f)):
        print(f"{f}: no rules lock ({os.path.basename(lock_path(f))}); `yor lock` or `yor rules import` makes one")
        return 1
    lock = json.loads(_read(lock_path(f)))
    if args.action == "show":
        pols = lock.get("policies", [])
        out = {"contracts": len(lock.get("functions", {})), "validators": lock.get("validators", []),
               "trusted": lock.get("trusted", []),
               "policies": [{"id": p.get("id"), "rule": describe(p), "md": p.get("md"), "source": p.get("source")}
                            for p in pols]}
        if args.json:
            print(json.dumps(out, indent=1))
            return 0
        print(f"{os.path.basename(lock_path(f))}: the contracts of {out['contracts']} functions are locked "
              f"(requires, ensures, effects, labels, secret parameters, bounds, claims).")
        if out["validators"]:
            print(f"Validators and redactors (where data loses a label): {', '.join(out['validators'])}")
        if out["trusted"]:
            print(f"Trusted functions (unchecked code, host bindings): {', '.join(out['trusted'])}")
        for p in out["policies"]:
            print(f"- {p['id']}: {p['rule']}" + (f"\n    from {p['source']}: \"{p['md']}\"" if p.get("md") else ""))
        return 0
    # check: every problem, not just the first
    from .lang import Parser
    try:
        prog = Parser(_read(f)).program()
    except YorError as err:
        print(f"{f}: {err}", file=sys.stderr)
        return 1
    ps = problems(prog, lock)
    try:
        parse(_read(f))          # labels, effects and types: rules the language itself checks
    except YorError as err:
        ps.append(("", err.line, err.msg))
    if args.json:
        print(json.dumps([{"function": n, "line": ln, "problem": m} for n, ln, m in ps], indent=1))
    else:
        for n, ln, m in ps:
            print(f"line {ln}: {m}")
        print(f"{len(ps)} problems" if ps else "the code keeps every locked rule")
    return 1 if ps else 0
