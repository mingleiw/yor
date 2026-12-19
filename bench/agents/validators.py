"""Input validators: each hidden test input must satisfy the ranges its spec states.
Added after round 3 wave 1, when yor contracts rejected two inputs outside the spec (y08, y10)."""
import math
B18 = 10**18
def L(a, lo, hi): return lo <= len(a) <= hi
def C(a, lo=0, hi=127): return all(lo <= x <= hi for x in a)
def R(x, lo, hi): return lo <= x <= hi
def depth_ok(s, d=30):
    k = m = 0
    for c in s:
        if c == 40: k += 1; m = max(m, k)
        elif c == 41: k -= 1
    return m <= d
def date_ok(y, m, d):
    if not (1 <= y <= 9999 and 1 <= m <= 12): return False
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    return 1 <= d <= [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
V = {
 "x01": lambda b: L(b, 0, 40) and C(b, 0, 255),
 "x02": lambda s: L(s, 0, 20) and C(s),
 "x03": lambda s: L(s, 0, 120) and C(s) and depth_ok(s),
 "x04": lambda s: L(s, 0, 40) and C(s),
 "x05": lambda s: L(s, 0, 40) and C(s),
 "x06": lambda n: R(n, 0, 2**63 - 1),
 "x07": lambda n, k: R(n, 0, 20) and R(k, 0, math.factorial(n) - 1),
 "x08": lambda lo, hi, s: -B18 <= lo <= hi <= B18 and R(s, 0, 200),
 "x09": lambda y, m, d, k: date_ok(y, m, d) and R(k, -10**6, 10**6),
 "x10": lambda a, b: L(a, 0, 80) and L(b, 0, 80) and C(a) and C(b),
 "x11": lambda r: L(r, 0, 25) and C(r, -1, 11),
 "x12": lambda lens, w: L(lens, 0, 60) and C(lens, 1, 100) and R(w, 1, 200),
 "x13": lambda s: L(s, 0, 60) and C(s),
 "x14": lambda cap, ops: R(cap, 0, 10) and len(ops) % 3 == 0 and len(ops) <= 90 and all(R(ops[i + 1], 0, 10**9) and R(ops[i + 2], -5, 10**9) for i in range(0, len(ops), 3)),
 "x15": lambda busy, lo, hi, ml: len(busy) % 2 == 0 and L(busy, 0, 20) and C(busy + [lo, hi], -B18, B18) and lo <= hi and R(ml, 1, B18),
 "x16": lambda y, m, d: date_ok(y, m, d),
 "y01": lambda u: L(u, 0, 30) and C(u, 0, 65535),
 "y02": lambda a, b: L(a, 0, 20) and L(b, 0, 20) and C(a) and C(b),
 "y03": lambda s: L(s, 0, 120) and C(s),
 "y04": lambda s: L(s, 0, 60) and C(s),
 "y05": lambda s: L(s, 0, 40) and C(s),
 "y06": lambda n: True,
 "y07": lambda p: L(p, 0, 20) and C(p, -1, 21),
 "y08": lambda lo, hi: 0 <= lo <= hi <= B18,
 "y09": lambda y1, m1, d1, y2, m2, d2: R(y1, 1, 9999) and R(y2, 1, 9999) and R(m1, -1, 13) and R(m2, -1, 13) and R(d1, 0, 32) and R(d2, 0, 32),
 "y10": lambda a, b: L(a, 0, 80) and L(b, 0, 80) and C(a) and C(b),
 "y11": lambda p: L(p, 0, 200) and all(x in (1, 2) for x in p),
 "y12": lambda a, k: 1 <= k <= len(a) <= 60 and C(a, 0, 10**12),
 "y13": lambda s: L(s, 0, 400) and C(s),
 "y14": lambda cap, ops: R(cap, 0, 10) and len(ops) % 3 == 0 and len(ops) <= 90 and all(R(ops[i + 1], 0, 10**9) and R(ops[i + 2], -5, 100) for i in range(0, len(ops), 3)),
 "y15": lambda req, cap: len(req) % 2 == 0 and L(req, 0, 40) and C(req, -B18, B18) and R(cap, 0, 5),
 "y16": lambda y, m, n, wd: R(y, 1, 9999) and R(m, 0, 13) and R(n, -6, 6) and R(wd, -1, 7),
}
from validators_prog import V2 as _V2; V.update(_V2)
