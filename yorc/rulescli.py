"""`yor rules [import|show|check]`: the project rules in force, in English, and where code breaks them.

    yor rules F.yor                          every project rule: rule blocks, named effects, data labels, the
                                             lock's policies (with their md text) and locked contracts
    yor rules show F.yor                     the same
    yor rules check F.yor                    every place the code breaks a rule, not just the first
    yor rules import RULES.md F.yor [--write] [--only R1,R3]
                                             read an md rules file into policies (and lock them with --write,
                                             into F.yor, or F.rules.json when the module has one)
"""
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


ACTIONS = ("import", "show", "check")


def _load_lock(f):
    """The module's lock, from F.rules.json or written into F.yor (None when it has none)."""
    from .rules import read_lock
    return read_lock(f)[0]


def run_rules(args):
    from .rules import lock_path, problems, rule_problems, read_lock, write_lock
    from .module import read_source, parse_file
    paths = list(args.paths)
    action = paths.pop(0) if paths and paths[0] in ACTIONS and (len(paths) > 1 or paths[0] == "import") else "list"
    args.action, args.paths = action, paths
    if action == "import":
        if len(args.paths) != 2:
            print("usage: yor rules import RULES.md F.yor [--write]", file=sys.stderr)
            return 2
        md, f = args.paths
        from .mdrules import import_md, render
        try:
            rep, lock = import_md(read_source(f)[0], _read(md), os.path.basename(md))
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
        written = None
        if args.write:
            try:
                storage = read_lock(f)[2]
            except YorError:
                storage = None       # a damaged inline lock: the import writes a whole new one
            written = write_lock(f, lock, "json" if storage == "json" else "inline")
        if args.json:
            print(json.dumps({"rules": rep, "written": written}, indent=1))
        else:
            sys.stdout.write(render(rep, os.path.basename(md)))
            if args.write:
                print(f"\nwrote {len(lock.get('policies', []))} policies and the lock of "
                      f"{len(lock['functions'])} functions' contracts to {written}"
                      + (" (rules at its top, lock on its last line)" if written == f else ""))
            else:
                print("\n(nothing written. Read each policy above: the reading is pattern matching and can be "
                      "wrong. Then `--write` locks them all, or `--write --only R1,R3` the ones you accept.)")
        return 0
    if len(args.paths) != 1:
        print("usage: yor rules F.yor | yor rules show|check F.yor | yor rules import RULES.md F.yor [--write]",
              file=sys.stderr)
        return 2
    f = args.paths[0]
    try:
        lock = _load_lock(f)
    except YorError as err:
        print(f"{f}: {err}", file=sys.stderr)
        return 2
    except (OSError, ValueError) as err:
        print(f"{f}: can't read {os.path.basename(lock_path(f))}: {err}", file=sys.stderr)
        return 2
    if action in ("list", "show"):
        from .rules import describe, describe_data
        try:
            prog = parse_file(f, check_rules=False)   # a program that breaks a rule still has rules to show
        except YorError as err:
            print(f"{f}: {err}", file=sys.stderr)
            return 2
        if args.json:
            print(json.dumps(describe_data(prog, lock), indent=1))
        else:
            print(describe(prog, lock))
        return 0
    # check: every problem, not just the first
    try:
        src = read_source(f)[0]
        from .lang import Parser
        prog = Parser(src).program()
    except YorError as err:
        print(f"{f}: {err}", file=sys.stderr)
        return 1
    ps = (problems(prog, lock) if lock else []) + rule_problems(prog)
    try:
        parse(src, check_rules=False)   # labels, effects and types: rules the language itself checks
    except YorError as err:
        ps.append(("", err.line, err.msg))
    if args.json:
        print(json.dumps([{"function": n, "line": ln, "problem": m} for n, ln, m in ps], indent=1))
    else:
        for n, ln, m in ps:
            print(f"line {ln}: {m}")
        print(f"{len(ps)} problems" if ps else "the code keeps every project rule")
    return 1 if ps else 0
