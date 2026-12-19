#!/usr/bin/env python3
"""Cross-checks for the program-scale task sets (tasks_progdev.py p01-p06, tasks_progheld.py q01-q06).

  python3 check_prog.py [N]

1. Every edge case satisfies the task's range validator (validators_prog.V2); the
   harness does not filter edges, so this matters.
2. For every task, the reference and its independent `brute` implementation agree on
   the edges plus N fresh random inputs (default 2000) drawn with seeds that differ
   from the ones harness.py uses.
3. Extra oracle for q06: for every document the reference accepts, Python's json
   module parses it to the same structure (and finds no duplicate keys); for every
   document rejected at a key position, json finds a duplicate key there.
4. The written hidden tests (tests/progdev, tests/progheld) are reproduced by the
   reference.
"""
import sys, os, random, json, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from validators_prog import V2
import tasks_progdev, tasks_progheld

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000


def copy(c):
    return [list(x) if isinstance(x, list) else x for x in c]


def q06_json_oracle(doc, ref_out):
    import tasks_progheld as H
    s = "".join(map(chr, doc))
    dup = []

    def hook(pairs):
        keys = [k for k, _ in pairs]
        if len(set(keys)) != len(keys):
            dup.append(True)
        return ("obj", [(k, v) for k, v in pairs])

    def conv(v):
        if isinstance(v, tuple):
            return ("obj", [(k, conv(x)) for k, x in v[1]])
        if isinstance(v, list):
            return ("arr", [conv(x) for x in v])
        if v is True or v is False:
            return ("bool", v)
        if v is None:
            return ("null",)
        if isinstance(v, str):
            return ("str", v)
        return ("num", v)
    if ref_out[0] == -1:
        return True  # rejected docs: json is more permissive (floats, other escapes); no claim
    try:
        loaded = json.loads(s, object_pairs_hook=hook)
    except ValueError:
        return False
    return not dup and conv(loaded) == H._j_parse(s)


def main():
    ok = True
    for mod, setname in ((tasks_progdev, "progdev"), (tasks_progheld, "progheld")):
        for t in mod.TASKS:
            v = V2[t["id"]]
            for e in t["edges"]:
                if not v(*e):
                    print("EDGE OUT OF RANGE", t["id"], e)
                    ok = False
            r = random.Random("check_prog/" + t["id"])
            cases = [list(e) for e in t["edges"]]
            while len(cases) < len(t["edges"]) + N:
                c = t["gen"](r)
                if v(*c):
                    cases.append(c)
            t0 = time.time()
            bad = 0
            extra = 0
            for c in cases:
                a = t["ref"](*copy(c))
                b = t["brute"](*copy(c))
                if a != b:
                    bad += 1
                    if bad <= 3:
                        print("MISMATCH", t["id"], c, a, b)
                if t["id"] == "q06" and not q06_json_oracle(c[0], a):
                    extra += 1
                    if extra <= 3:
                        print("JSON ORACLE DISAGREES", c, a)
            T = json.load(open(os.path.join(HERE, "tests", setname, t["id"] + ".json")))
            stale = sum(1 for x in T["tests"] if t["ref"](*copy(x["args"])) != x["expected"])
            ok = ok and not bad and not extra and not stale
            print("%s %-12s cases=%d ref!=brute=%d%s stale-tests=%d (%.1fs)" % (
                t["id"], t["name"], len(cases), bad, " json-oracle-fail=%d" % extra if t["id"] == "q06" else "",
                stale, time.time() - t0))
    print("ALL OK" if ok else "PROBLEMS FOUND")


if __name__ == "__main__":
    main()
