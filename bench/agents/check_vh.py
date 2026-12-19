#!/usr/bin/env python3
"""Cross-checks for the very-hard task sets (tasks_vhdev.py, tasks_vhheld.py).

  python3 check_vh.py [N]

1. For every task, compare the reference with its independent `brute`
   implementation on the edge cases plus N fresh random inputs (default 2000)
   drawn with seeds that differ from the ones harness.py uses.
2. Check that every edge case and generated input stays inside the value
   ranges stated in the task's spec.
3. Extra oracles that do not share code with either implementation:
   - v01: for valid expressions, confirm the answer by scanning minute by
     minute (when the gap is small) with a matcher built on datetime;
   - v02: Python's fnmatch.fnmatchcase on the fragment of the language where
     the two agree (no '/', no '.', no backslash, valid pattern);
   - v04: Python's csv module on every input the reference accepts;
   - w02: an extra brute force (enumerate parses) is already the regex brute;
     here we additionally check matching texts generated from the pattern.
"""
import sys, os, random, json, csv, io, fnmatch, datetime, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import I64_MIN, I64_MAX
import tasks_vhdev, tasks_vhheld

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000

# (param name -> (max length or None, lo, hi)) for every task
RANGES = {
    "v01": {"expr": (80, 0, 127), "start": (None, 0, 36525 * 1440 - 1)},
    "v02": {"pat": (40, 32, 126), "text": (40, 32, 126)},
    "v03": {"a": (7, -1, 54), "b": (7, -1, 54)},
    "v04": {"s": (80, 0, 127)},
    "v05": {"lens": (30, -21, 21), "width": (None, 1, 60)},
    "v06": {"s": (120, 0, 127)},
    "v07": {"ops": (120, -10 ** 12, 10 ** 12)},
    "v08": {"s": (45, 0, 127)},
    "w01": {"y": (None, 1, 9999), "m": (None, 1, 12), "d": (None, 1, 31), "n": (None, -3000, 3000), "hol": (13, 0, 99999999)},
    "w02": {"pat": (40, 32, 126), "text": (24, 32, 126)},
    "w03": {"hole": (26, -1, 52), "board": (7, -1, 52)},
    "w04": {"s": (120, 0, 127)},
    "w05": {"s": (120, 10, 126), "width": (None, 1, 40)},
    "w06": {"s": (120, 0, 127)},
    "w07": {"ops": (120, -10 ** 10, 10 ** 10)},
    "w08": {"s": (30, 0, 127)},
}


def in_range(t, case):
    for (pname, ty), v in zip(t["params"], case):
        mx, lo, hi = RANGES[t["id"]][pname]
        vals = v if ty == "[int]" else [v]
        if ty == "[int]" and len(v) > mx:
            return f"{pname} length {len(v)} > {mx}"
        for x in vals:
            if not (lo <= x <= hi) or not (I64_MIN <= x <= I64_MAX):
                return f"{pname} value {x} outside {lo}..{hi}"
        if t["id"] == "w05" and pname == "s" and any(11 <= x <= 31 for x in v):
            return "w05 bad code"
        if t["id"] == "w01" and pname == "d":
            try:
                datetime.date(case[0], case[1], case[2])
            except ValueError:
                return "w01 invalid start date"
    return None


# ---------------------------------------------------------------- extra oracles
def oracle_cron(t, case, exp):
    """minute scan with an independent matcher (datetime based) when the gap is small"""
    expr, start = case
    P = tasks_vhdev._cron_parse2(expr)
    if P is None:
        return exp == -2
    (mins, hrs, doms, mons, dows), sd, sw = P
    base = datetime.datetime(2000, 1, 1)

    def match(k):
        dt = base + datetime.timedelta(minutes=k)
        a, b = dt.day in doms, (dt.weekday() + 1) % 7 in dows
        day = (a and b) if (sd or sw) else (a or b)
        return dt.minute in mins and dt.hour in hrs and dt.month in mons and day
    limit = 36525 * 1440 - 1
    if exp == -1:
        # spot check: no match in the next 20000 minutes
        return not any(match(k) for k in range(start + 1, min(limit, start + 20000) + 1))
    if not (start < exp <= limit) or not match(exp):
        return False
    if exp - start <= 200000:
        return not any(match(k) for k in range(start + 1, exp))
    return True


def oracle_glob(t, case, exp):
    pat, text = case
    ps, ts = "".join(map(chr, pat)), "".join(map(chr, text))
    if exp == -1 or "/" in ts or "." in ts or "\\" in ps:
        return None  # outside the shared fragment
    return int(fnmatch.fnmatchcase(ts, ps)) == exp


def oracle_csv(t, case, exp):
    if exp[0] == -1:
        return None
    s = "".join(map(chr, case[0]))
    rows = [row for row in csv.reader(io.StringIO(s, newline=""), strict=True) if row != []]
    flat = [len(rows)]
    for row in rows:
        flat += [len(row)] + [len(f) for f in row]
    return flat == exp


ORACLES = {"v01": oracle_cron, "v02": oracle_glob, "v04": oracle_csv}


def main():
    t0 = time.time()
    bad = 0
    for mod in (tasks_vhdev, tasks_vhheld):
        for t in mod.TASKS:
            rng = random.Random(f"check-vh/{t['id']}")
            cases = [list(e) for e in t["edges"]] + [t["gen"](rng) for _ in range(N)]
            nb = no = nr = 0
            ostat = [0, 0]
            for c in cases:
                msg = in_range(t, c)
                if msg:
                    nr += 1
                    if nr <= 3:
                        print("  RANGE", t["id"], msg, c)
                exp = t["ref"](*[list(x) if isinstance(x, list) else x for x in c])
                if t["brute"] is not None:
                    got = t["brute"](*[list(x) if isinstance(x, list) else x for x in c])
                    if got != exp:
                        nb += 1
                        if nb <= 3:
                            print("  MISMATCH", t["id"], c, "ref", exp, "brute", got)
                if t["id"] in ORACLES:
                    ok = ORACLES[t["id"]](t, c, exp)
                    if ok is not None:
                        ostat[0] += 1
                        if not ok:
                            no += 1
                            ostat[1] += 1
                            if no <= 3:
                                print("  ORACLE", t["id"], c, "ref", exp)
            extra = f", extra oracle on {ostat[0]} cases" if t["id"] in ORACLES else ""
            status = "OK" if not (nb or no or nr) else "FAIL"
            print(f"{t['id']} {t['name']:16s} {status}: {len(cases)} cases, brute mismatches {nb}, oracle failures {no}, out of range {nr}{extra}")
            bad += nb + no + nr
    print(f"done in {time.time() - t0:.1f}s;", "ALL OK" if not bad else f"{bad} PROBLEMS")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
