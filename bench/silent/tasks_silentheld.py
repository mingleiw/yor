"""Sealed held-out task set: silent wrong answers on adversarial / out-of-spec inputs."""
import re
import heapq
import math
import datetime
from fractions import Fraction
from collections import Counter

from common import *

TASKS = []


def task(id, params, ret, spec, valid, gen_valid, gen_invalid, edges_valid, edges_invalid, brute):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, valid=valid, gen_valid=gen_valid, gen_invalid=gen_invalid,
                          edges_valid=edges_valid, edges_invalid=edges_invalid, brute=brute))
        return f
    return deco


def is_i64(v):
    return isinstance(v, int) and not isinstance(v, bool) and I64_MIN <= v <= I64_MAX


def nondecreasing(a):
    return all(a[i] <= a[i + 1] for i in range(len(a) - 1))


def clip(v):
    return max(I64_MIN, min(I64_MAX, v))


# ---------------------------------------------------------------------------
# t01: signed hexadecimal literal from character codes
# ---------------------------------------------------------------------------

T01_SPEC = """
s is a piece of text given as character codes. Parse it as a signed hexadecimal
integer literal and return its value, or return err if the text is not well-formed
or its value does not fit in signed 64-bit.
Well-formed text consists of exactly these parts, in this order, with nothing before,
between or after them:
1. an optional sign: '+' (code 43) or '-' (code 45); at most one sign;
2. the prefix '0' (code 48) followed by 'x' (code 120) or 'X' (code 88);
3. one or more hexadecimal digits: '0'..'9' (codes 48..57, values 0..9),
   'a'..'f' (codes 97..102, values 10..15) or 'A'..'F' (codes 65..70, values 10..15);
   single underscores '_' (code 95) may separate digits: every underscore must have a
   digit immediately before it and a digit immediately after it (so no underscore right
   after the prefix, none at the end, and never two in a row).
Spaces or any other character anywhere make the text malformed (return err). The empty
text is malformed. Any number of leading zero digits is allowed. The value is the digit
sequence read in base 16 (underscores ignored), negated when the sign is '-'; "-0x0"
gives 0. The value must lie in [-9223372036854775808, 9223372036854775807]:
"-0x8000000000000000" gives -9223372036854775808, while "0x8000000000000000" and
"-0x8000000000000001" return err.

Valid inputs: len(s) <= 80; every element of s is in 32..126 (printable ASCII);
err is in -1000..-1.
"""


def t01_valid(s, err):
    return len(s) <= 80 and all(32 <= c <= 126 for c in s) and -1000 <= err <= -1


def _hexval(c):
    if 48 <= c <= 57:
        return c - 48
    if 97 <= c <= 102:
        return c - 87
    if 65 <= c <= 70:
        return c - 55
    return -1


def t01_brute(s, err):
    txt = "".join(chr(c) for c in s)
    if not re.fullmatch(r"[+-]?0[xX][0-9a-fA-F]+(?:_[0-9a-fA-F]+)*", txt):
        return err
    neg = txt.startswith("-")
    body = txt.lstrip("+-")[2:].replace("_", "")
    v = int(body, 16)
    if neg:
        v = -v
    return v if is_i64(v) else err


_HEXCH = "0123456789abcdefABCDEF"


def _hex_text(rng, v):
    """Render integer v as a well-formed literal with random case, zeros, underscores."""
    mag = abs(v)
    digits = format(mag, "x")
    digits = "".join(c.upper() if rng.random() < 0.3 else c for c in digits)
    if rng.random() < 0.4:
        digits = "0" * rng.randint(1, 30) + digits
    if rng.random() < 0.4:
        out = []
        for i, c in enumerate(digits):
            if i > 0 and rng.random() < 0.25:
                out.append("_")
            out.append(c)
        digits = "".join(out)
    sign = "-" if v < 0 else rng.choice(["", "", "+"])
    if v == 0 and rng.random() < 0.3:
        sign = "-"
    return sign + "0" + rng.choice("xxX") + digits


def _t01_value(rng):
    r = rng.random()
    if r < 0.5:
        return rng.choice([I64_MIN, I64_MAX, I64_MAX + 1, I64_MIN - 1, 0, 1, -1, 15, -16,
                           (1 << 64) - 1, -(1 << 64), (1 << 63) + 15, 0x7fffffffffffff0f,
                           -(1 << 63) + 1, 1 << 60, (1 << 64), 255])
    if r < 0.8:
        return rng.randint(I64_MIN, I64_MAX)
    return rng.randint(-(1 << 70), 1 << 70)


def _t01_mutate(rng, txt):
    kind = rng.randrange(12)
    if kind == 0 and len(txt) > 0:
        i = rng.randrange(len(txt) + 1)
        return txt[:i] + " " + txt[i:]
    if kind == 1:
        return txt + "_"
    if kind == 2:
        i = txt.find("x") if "x" in txt else txt.find("X")
        return txt[:i + 1] + "_" + txt[i + 1:]
    if kind == 3:
        return txt.replace("_", "__", 1) if "_" in txt else txt[:-1] + "__" + txt[-1:]
    if kind == 4:
        return rng.choice(["0x", "-0x", "+0X", "", "-", "+", "0", "x1", "-x1", "00x1"])
    if kind == 5:
        return rng.choice(["+", "-"]) + txt
    if kind == 6:
        i = rng.randrange(len(txt) + 1)
        return txt[:i] + rng.choice("gGzZ.,h") + txt[i:]
    if kind == 7:
        return txt.replace("x", "", 1).replace("X", "", 1)
    if kind == 8:
        return txt + rng.choice(["h", " ", "L", "u"])
    if kind == 9:
        return " " + txt
    if kind == 10:
        return txt.replace("0x", "1x", 1).replace("0X", "1X", 1)
    return txt.replace("x", "x_", 1) if "x" in txt else "_" + txt


def t01_gen_valid(rng):
    err = rng.choice([-1, -1000, -2, -999, rng.randint(-1000, -1)])
    for _ in range(50):
        v = _t01_value(rng)
        txt = _hex_text(rng, v)
        if rng.random() < 0.35:
            txt = _t01_mutate(rng, txt)
        if len(txt) <= 80:
            return [[ord(c) for c in txt], err]
    return [codes("0x0"), err]


def t01_gen_invalid(rng):
    base = t01_gen_valid(rng)
    s, err = base
    k = rng.randrange(3)
    if k == 0:
        bad = rng.choice([0, 9, 10, 13, 31, 127, 128, 200, 255, 256 + 48, 1 << 20, -1,
                          48 - 256, I64_MAX, I64_MIN])
        i = rng.randrange(len(s) + 1)
        return [s[:i] + [bad] + s[i:], err]
    if k == 1:
        v = rng.choice([1, 0, I64_MAX, I64_MIN, rng.randint(-(1 << 63), 1 << 62)])
        sign = "-" if v < 0 else ""
        n = rng.randint(81, 100)
        digs = format(abs(v), "x")
        txt = sign + "0x" + "0" * max(0, n - len(sign) - 2 - len(digs)) + digs
        return [codes(txt), err]
    return [s, rng.choice([0, 1, -1001, 7, I64_MIN, I64_MAX, -2000])]


T01_EDGES_VALID = [
    [codes("0x0"), -1], [codes("-0x0"), -1], [codes("+0X0"), -1],
    [codes("0x7fffffffffffffff"), -1], [codes("0x8000000000000000"), -7],
    [codes("-0x8000000000000000"), -1], [codes("-0x8000000000000001"), -3],
    [codes("0x" + "0" * 50 + "7FFF_FFFF_FFFF_FFFF"), -1],
    [codes("0x_1"), -1], [codes("0x1_"), -1], [codes("0x1__2"), -1], [codes("0x1_2"), -1],
    [codes("0x"), -1], [codes(""), -1], [codes("+-0x1"), -1], [codes(" 0x1"), -1],
    [codes("0x1 "), -1], [codes("0xg"), -1], [codes("0xFFFFFFFFFFFFFFFF"), -1],
    [codes("-0xffff_ffff_ffff_ffff"), -1], [codes("x10"), -1], [codes("0X0aBcDeF"), -1000],
]

T01_EDGES_INVALID = [
    [[48, 120, 0], -1], [[48, 120, 49, 10], -1], [[48, 120, 49 + 256], -1],
    [codes("0x" + "0" * 79 + "1"), -1], [codes("0x1"), 0], [codes("0x1"), -1001],
    [codes("0x1"), 5], [[48, 120, 127], -1],
]


@task("t01", [("s", "[int]"), ("err", "int")], "int", T01_SPEC, t01_valid,
      t01_gen_valid, t01_gen_invalid, T01_EDGES_VALID, T01_EDGES_INVALID, t01_brute)
def parse_hex_literal(s, err):
    n = len(s)
    i = 0
    neg = False
    if i < n and s[i] in (43, 45):
        neg = s[i] == 45
        i += 1
    if i + 1 >= n or s[i] != 48 or s[i + 1] not in (120, 88):
        return err
    i += 2
    v = 0
    ndig = 0
    prev_digit = False
    while i < n:
        c = s[i]
        d = _hexval(c)
        if d >= 0:
            v = v * 16 + d
            ndig += 1
            prev_digit = True
        elif c == 95:
            if not prev_digit or i + 1 >= n or _hexval(s[i + 1]) < 0:
                return err
            prev_digit = False
        else:
            return err
        i += 1
    if ndig == 0:
        return err
    if neg:
        v = -v
    return v if I64_MIN <= v <= I64_MAX else err


# ---------------------------------------------------------------------------
# t02: close pairs in a sorted array
# ---------------------------------------------------------------------------

T02_SPEC = """
a is sorted in non-decreasing order. Return the number of index pairs (i, j) with
0 <= i < j < len(a) such that a[j] - a[i] <= d.
The difference a[j] - a[i] is the exact mathematical difference: it can be as large as
2^64 - 1 even though both elements fit in signed 64-bit, and a pair whose exact
difference is greater than d is never counted, whether or not that difference fits.
Equal elements at different indices form a pair with difference 0, so with d = 0 a
group of k equal elements contributes k*(k-1)/2 pairs. Pairs are counted by index, not
by value. Return 0 when len(a) < 2.

Valid inputs: len(a) <= 5000; a is non-decreasing (a[i] <= a[i+1] for every i);
d >= 0.
"""


def t02_valid(a, d):
    return len(a) <= 5000 and nondecreasing(a) and d >= 0


def t02_brute(a, d):
    n = len(a)
    return sum(1 for i in range(n) for j in range(i + 1, n) if a[j] - a[i] <= d)


def t02_gen_a(rng, nmax):
    mode = rng.random()
    if mode < 0.35:
        n = size(rng, nmax)
        pool = [I64_MIN, I64_MIN + 1, I64_MAX, I64_MAX - 1, 0, -1, 1, 1 << 62, -(1 << 62),
                (1 << 62) + 1, -(1 << 62) - 1]
        return sorted(rng.choice(pool) for _ in range(n))
    if mode < 0.6:
        n = size(rng, nmax)
        c = ival(rng, I64_MIN, I64_MAX)
        return sorted(clip(c + rng.randint(-5, 5)) for _ in range(n))
    if mode < 0.8:
        return sorted_arr(rng, nmax, I64_MIN, I64_MAX)
    return sorted_arr(rng, nmax, -10, 10)


def t02_gen_d(rng, a):
    r = rng.random()
    if r < 0.2:
        return 0
    if r < 0.35:
        return I64_MAX
    if r < 0.65 and len(a) >= 2:
        i, j = sorted(rng.sample(range(len(a)), 2))
        g = a[j] - a[i] + rng.choice([-1, 0, 1])
        if 0 <= g <= I64_MAX:
            return g
    if r < 0.8:
        return rng.choice([1, 2, 5, 1 << 62, I64_MAX - 1, 1 << 63 - 2])
    return rng.randint(0, I64_MAX)


def t02_gen_valid(rng):
    a = t02_gen_a(rng, 60)
    return [a, t02_gen_d(rng, a)]


def t02_gen_invalid(rng):
    k = rng.randrange(3)
    if k == 0:
        for _ in range(100):
            a = t02_gen_a(rng, 40)
            if len(a) >= 2 and a[0] != a[-1]:
                break
        else:
            a = [0, 1, 2]
        idx = [i for i in range(len(a) - 1) if a[i] != a[i + 1]]
        i = rng.choice(idx)
        a = a[:]
        a[i], a[i + 1] = a[i + 1], a[i]
        return [a, t02_gen_d(rng, a)]
    if k == 1:
        a = t02_gen_a(rng, 40)
        return [a, rng.choice([-1, -2, I64_MIN, -(1 << 40), rng.randint(I64_MIN, -1)])]
    a = sorted(rng.randint(-1000, 1000) for _ in range(5001))
    return [a, rng.choice([0, 3, I64_MAX])]


T02_EDGES_VALID = [
    [[], 0], [[5], 0], [[I64_MIN, I64_MAX], I64_MAX], [[I64_MIN, -1], I64_MAX],
    [[I64_MIN, 0], I64_MAX], [[I64_MIN, I64_MIN, I64_MAX, I64_MAX], 0],
    [[-1, I64_MAX], I64_MAX], [[I64_MIN, -1, 0, I64_MAX], I64_MAX],
    [[3, 3, 3, 3], 0], [[1, 2, 3, 4, 5], 2],
]

T02_EDGES_INVALID = [
    [[2, 1], 5], [[1, 3, 2], 0], [[1, 2], -1], [[], -1], [[I64_MAX, I64_MIN], I64_MAX],
    [[0] * 5001, 0],
]


@task("t02", [("a", "[int]"), ("d", "int")], "int", T02_SPEC, t02_valid,
      t02_gen_valid, t02_gen_invalid, T02_EDGES_VALID, T02_EDGES_INVALID, t02_brute)
def count_close_pairs(a, d):
    n = len(a)
    total = 0
    j = 0
    for i in range(n):
        if j < i + 1:
            j = i + 1
        while j < n and a[j] - a[i] <= d:
            j += 1
        total += j - i - 1
    return total


# ---------------------------------------------------------------------------
# t03: scaled ratio rounded half to even
# ---------------------------------------------------------------------------

T03_SPEC = """
Return the integer nearest to the exact rational number num * scale / den.
The computation must be exact: num * scale can be far outside the signed 64-bit range
even when the final result fits, and no intermediate rounding or truncation is allowed.
Signs follow ordinary arithmetic (a negative den or a negative num gives a negative
quotient; both negative gives a positive one).
If the exact value lies exactly halfway between two integers, return the even one of
the two: 2.5 -> 2, 3.5 -> 4, -2.5 -> -2, -3.5 -> -4, 0.5 -> 0, -0.5 -> 0.
Examples: num=7, den=2, scale=1 gives 4 (3.5 rounds to even 4); num=-7, den=2,
scale=1 gives -4; num=5, den=-2, scale=1 gives -2; num=1, den=3, scale=2 gives 1
(0.666...); num=-9223372036854775808, den=-9223372036854775808, scale=5 gives 5.

Valid inputs: den != 0; scale >= 1; the rounded result lies in
[-9223372036854775808, 9223372036854775807].
"""


def _t03_core(num, den, scale):
    p, q = num * scale, den
    if q < 0:
        p, q = -p, -q
    fl = p // q
    r = p - fl * q
    if 2 * r < q:
        return fl
    if 2 * r > q:
        return fl + 1
    return fl if fl % 2 == 0 else fl + 1


def t03_valid(num, den, scale):
    if den == 0 or scale < 1:
        return False
    return I64_MIN <= _t03_core(num, den, scale) <= I64_MAX


def t03_brute(num, den, scale):
    return round(Fraction(num * scale, den))


_T03_DEN = [1, -1, 2, -2, 3, -3, 7, 10, I64_MAX, I64_MIN, I64_MIN + 1, I64_MAX - 1,
            1 << 62, -(1 << 62), (1 << 32) + 1, 1000000007]
_T03_SCALE = [1, 2, 3, 10, 1000, 1 << 32, I64_MAX, I64_MAX - 1, 1 << 62, 999999937]


def t03_gen_valid(rng):
    for _ in range(100):
        r = rng.random()
        den = rng.choice(_T03_DEN) if rng.random() < 0.6 else ival(rng, I64_MIN, I64_MAX)
        if den == 0:
            continue
        scale = rng.choice(_T03_SCALE) if rng.random() < 0.6 else ival(rng, 1, I64_MAX)
        if r < 0.3:
            # exact tie: num*scale = den*(k + 1/2)
            if scale == 1 and den % 2 == 0:
                half = den // 2
                kmax = I64_MAX // max(1, abs(half))
                k = rng.randint(-min(kmax, 50), min(kmax, 50))
                num = (2 * k + 1) * half
                if not is_i64(num):
                    continue
            else:
                # choose num, den so that 2*num*scale is an odd multiple of den
                k = rng.randint(-40, 40)
                scale = rng.choice([1, 3, 5, 1 << 20, 7])
                den = 2 * scale * rng.choice([1, -1])
                num = 2 * k + 1
                if rng.random() < 0.5:
                    m = rng.choice([1 << 40, 3 ** 20, 1 << 61])
                    den *= m
                    num *= m
                    if not (is_i64(den) and is_i64(num)):
                        continue
        else:
            target = rng.choice([I64_MAX, I64_MIN, 0, 1, -1, rng.randint(I64_MIN, I64_MAX),
                                 rng.randint(-100, 100)])
            num = clip((target * den) // scale + rng.randint(-3, 3))
            if rng.random() < 0.3:
                num = rng.choice([I64_MIN, I64_MAX, I64_MIN + 1, -1, 1, 0])
        args = [num, den, scale]
        if t03_valid(*args):
            return args
    return [7, 2, 1]


def t03_gen_invalid(rng):
    k = rng.randrange(3)
    if k == 0:
        return [ival(rng, I64_MIN, I64_MAX), 0, rng.choice([1, 2, I64_MAX, 10])]
    if k == 1:
        num, den, _ = t03_gen_valid(rng)
        return [num, den, rng.choice([0, -1, -2, I64_MIN, -10])]
    for _ in range(100):
        num = rng.choice([I64_MIN, I64_MAX, I64_MIN + 1, I64_MAX - 1, 1 << 62, -(1 << 62)])
        den = rng.choice([1, -1, 2, -2, 3])
        scale = rng.choice([1, 2, 3, 4, 1 << 32, I64_MAX])
        if not t03_valid(num, den, scale):
            return [num, den, scale]
    return [I64_MIN, -1, 1]


T03_EDGES_VALID = [
    [7, 2, 1], [-7, 2, 1], [5, -2, 1], [5, 2, 1], [-5, -2, 1], [1, 2, 1], [-1, 2, 1],
    [1, 3, 2], [I64_MIN, I64_MIN, 5], [I64_MAX, I64_MAX, I64_MAX], [I64_MIN, 1, 1],
    [I64_MIN + 1, -1, 1], [I64_MAX, 2, 1], [I64_MIN, 2, 1], [I64_MAX, I64_MIN, 1],
    [I64_MIN, I64_MAX, 1], [3, 6, I64_MAX], [-3, 6, I64_MAX], [0, -5, 7],
    [I64_MAX, I64_MAX - 1, I64_MAX - 1], [-(1 << 62), 1 << 62, 1 << 62],
]

T03_EDGES_INVALID = [
    [I64_MIN, -1, 1], [I64_MAX, 1, 2], [1, 0, 1], [0, 0, 1], [5, 2, 0], [5, 2, -1],
    [I64_MAX, -1, 2], [I64_MIN, 1, 2],
]


@task("t03", [("num", "int"), ("den", "int"), ("scale", "int")], "int", T03_SPEC, t03_valid,
      t03_gen_valid, t03_gen_invalid, T03_EDGES_VALID, T03_EDGES_INVALID, t03_brute)
def round_scaled_ratio(num, den, scale):
    return _t03_core(num, den, scale)


# ---------------------------------------------------------------------------
# t04: local calendar date from epoch seconds and a zone offset
# ---------------------------------------------------------------------------

T04_SPEC = """
t is a moment given as a count of seconds since 1970-01-01 00:00:00 UTC (negative for
earlier moments). offset is a time-zone offset in minutes east of UTC (negative for
zones west of UTC). Return the local calendar date of that moment, encoded as
year*10000 + month*100 + day (for example 20240229).
The local time is the moment t + offset*60 seconds after 1970-01-01 00:00:00. Every
day has exactly 86400 seconds (no leap seconds), and a second belongs to the day that
contains it, counted from the day's start: t = 0 with offset 0 is 19700101, and t = -1
with offset 0 is 19691231 (one second before midnight belongs to the earlier day).
Use the proleptic Gregorian calendar for all years: a year is a leap year when it is
divisible by 4, except years divisible by 100, which are leap years only when also
divisible by 400 (2000 is a leap year, 1900 and 2100 are not). February has 29 days in
leap years and 28 otherwise; the other months have their usual lengths (31, 30, 31,
30, 31, 31, 30, 31, 30, 31 for March..December, 31 for January).

Valid inputs: -720 <= offset <= 840; offset is a multiple of 15; the local date's year
is between 1 and 9999 inclusive, that is, -62135596800 <= t + offset*60 <= 253402300799.
"""

T04_LMIN = -62135596800
T04_LMAX = 253402300799


def t04_valid(t, offset):
    return -720 <= offset <= 840 and offset % 15 == 0 and T04_LMIN <= t + offset * 60 <= T04_LMAX


def t04_brute(t, offset):
    dt = datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=t + offset * 60)
    return dt.year * 10000 + dt.month * 100 + dt.day


def _t04_secs(y, m, d):
    return (datetime.date(y, m, d) - datetime.date(1970, 1, 1)).days * 86400


_T04_DATES = [(1, 1, 1), (9999, 12, 31), (1970, 1, 1), (1969, 12, 31), (2000, 2, 29),
              (2000, 3, 1), (1900, 2, 28), (1900, 3, 1), (2100, 2, 28), (2100, 3, 1),
              (1600, 2, 29), (4, 2, 29), (100, 3, 1), (400, 2, 29), (2024, 2, 29),
              (2023, 12, 31), (1, 12, 31), (9999, 1, 1), (1583, 1, 1), (1752, 9, 3)]


def _t04_L(rng):
    r = rng.random()
    if r < 0.15:
        return rng.choice([T04_LMIN, T04_LMAX, T04_LMIN + 1, T04_LMAX - 1, 0, -1, 1, 86399,
                           -86400, -86401, 86400])
    if r < 0.6:
        y, m, d = rng.choice(_T04_DATES)
        base = _t04_secs(y, m, d)
        return base + rng.choice([0, -1, 1, 86399, 86400, -86400, rng.randint(0, 86399)])
    return rng.randint(T04_LMIN, T04_LMAX)


def t04_gen_valid(rng):
    for _ in range(50):
        offset = rng.choice([-720, 840, 0, -15, 15, 330, 345, 525, -570, 765, -705, 825]) \
            if rng.random() < 0.6 else 15 * rng.randint(-48, 56)
        t = _t04_L(rng) - offset * 60
        if t04_valid(t, offset):
            return [t, offset]
    return [0, 0]


def t04_gen_invalid(rng):
    k = rng.randrange(3)
    if k == 0:
        offset = rng.choice([1, -1, 7, 330 + 1, 839, -719, 10, -5, 840 - 1])
        return [_t04_L(rng) - offset * 60, offset]
    if k == 1:
        offset = rng.choice([-735, 855, 900, -1440, 1440, -750, 870])
        L = rng.choice([0, -1, 86400 * 365, _t04_secs(2000, 2, 29)])
        return [L - offset * 60, offset]
    offset = rng.choice([0, -720, 840, 60, -60])
    t = rng.choice([T04_LMIN - 1, T04_LMAX + 1, T04_LMAX + 86400, T04_LMIN - 86400 * 366,
                    I64_MAX, I64_MIN, I64_MAX - 50000, I64_MIN + 50000,
                    T04_LMAX + 86400 * 365 * 10000]) - offset * 60
    return [clip(t), offset]


T04_EDGES_VALID = [
    [0, 0], [-1, 0], [86399, 0], [86400, 0], [-86400, 0], [-86401, 0], [0, -15], [0, 15],
    [T04_LMIN, 0], [T04_LMAX, 0], [T04_LMIN + 720 * 60, -720], [T04_LMAX - 840 * 60, 840],
    [_t04_secs(2000, 2, 29), 0], [_t04_secs(1900, 3, 1) - 1, 0], [_t04_secs(2100, 3, 1) - 1, 0],
    [_t04_secs(2024, 3, 1) - 3600, 60], [-1, 840], [-1, -720], [951782400, -15],
]

T04_EDGES_INVALID = [
    [0, 1], [0, -1], [0, 841], [0, -735], [0, 855], [T04_LMIN - 1, 0], [T04_LMAX + 1, 0],
    [I64_MAX, 0], [I64_MIN, 0], [T04_LMIN, -15], [T04_LMAX, 15],
]


@task("t04", [("t", "int"), ("offset", "int")], "int", T04_SPEC, t04_valid,
      t04_gen_valid, t04_gen_invalid, T04_EDGES_VALID, T04_EDGES_INVALID, t04_brute)
def local_date_code(t, offset):
    z = (t + offset * 60) // 86400 + 719468  # days since 0000-03-01
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + 3 if mp < 10 else mp - 9
    if m <= 2:
        y += 1
    return y * 10000 + m * 100 + d


# ---------------------------------------------------------------------------
# t05: capped stock state machine encoded as triples
# ---------------------------------------------------------------------------

T05_SPEC = """
A store keeps K = len(prices) item kinds numbered 0..K-1. Every kind starts with stock 0
and can never hold more than cap units. ops is a flat list of operations; operation k is
the triple (ops[3k], ops[3k+1], ops[3k+2]) = (code, x, y), applied in order:
- code 1, ADD: add y units to kind x; if the stock would exceed cap, the stock becomes
  exactly cap and the units beyond cap are discarded.
- code 2, TAKE: if stock[x] >= y, decrease stock[x] by y; otherwise do nothing at all
  (no partial removal).
- code 3, MOVE: move units from kind x to kind y. The number moved is the smaller of
  stock[x] and cap - stock[y]; stock[x] decreases and stock[y] increases by it.
For ADD and TAKE, y may be any non-negative 64-bit value up to 9223372036854775807, so
stock + y can exceed the 64-bit range; comparisons against cap and stock must be exact.
After all operations, return the sum over every kind i of stock[i] * prices[i].
An empty ops list returns 0.

Valid inputs: 1 <= K <= 9; every price is in 0..1000000000; 1 <= cap <= 1000000000;
len(ops) is a multiple of 3 and len(ops) <= 3000; in every operation, code is 1, 2 or
3 and 0 <= x < K; for code 1 and code 2, y >= 0; for code 3, 0 <= y < K and y != x.
"""


def _t05_ops_ok(K, ops):
    if len(ops) % 3 != 0 or len(ops) > 3000:
        return False
    for k in range(0, len(ops), 3):
        c, x, y = ops[k], ops[k + 1], ops[k + 2]
        if c not in (1, 2, 3) or not (0 <= x < K):
            return False
        if c in (1, 2) and y < 0:
            return False
        if c == 3 and not (0 <= y < K and y != x):
            return False
    return True


def t05_valid(prices, cap, ops):
    K = len(prices)
    return (1 <= K <= 9 and all(0 <= p <= 10 ** 9 for p in prices) and 1 <= cap <= 10 ** 9
            and _t05_ops_ok(K, ops))


def t05_brute(prices, cap, ops):
    stock = {i: 0 for i in range(len(prices))}
    triples = [tuple(ops[k:k + 3]) for k in range(0, len(ops), 3)]
    for c, x, y in triples:
        if c == 1:
            room = cap - stock[x]
            stock[x] += y if y <= room else room
        elif c == 2:
            if not (y > stock[x]):
                stock[x] -= y
        else:
            room = cap - stock[y]
            amt = room if room < stock[x] else stock[x]
            stock[y] += amt
            stock[x] -= amt
    return sum(prices[i] * stock[i] for i in stock)


def _t05_sim_step(stock, cap, c, x, y):
    if c == 1:
        stock[x] = min(cap, stock[x] + y)
    elif c == 2:
        if stock[x] >= y:
            stock[x] -= y
    else:
        amt = min(stock[x], cap - stock[y])
        stock[x] -= amt
        stock[y] += amt


def _t05_gen(rng, nmax_ops=40):
    K = rng.choice([1, 2, 9, rng.randint(1, 9)])
    pmode = rng.random()
    if pmode < 0.3:
        prices = [10 ** 9] * K
    else:
        prices = [rng.choice([0, 1, 10 ** 9, 10 ** 9 - 1, rng.randint(0, 10 ** 9)]) for _ in range(K)]
    cap = rng.choice([1, 2, 10 ** 9, 10 ** 9 - 1, 7, rng.randint(1, 10 ** 9)])
    stock = [0] * K
    ops = []
    n = rng.randint(0, nmax_ops)
    for _ in range(n):
        x = rng.randrange(K)
        cr = rng.random()
        if K >= 2 and cr < 0.25:
            c = 3
            y = rng.choice([i for i in range(K) if i != x])
        elif cr < 0.6:
            c = 1
            y = rng.choice([0, 1, cap, cap - stock[x], cap - stock[x] + 1, I64_MAX, I64_MAX - 1,
                            I64_MAX - stock[x], I64_MAX - stock[x] + 1, 1 << 62,
                            rng.randint(0, cap), rng.randint(0, I64_MAX)])
            y = max(0, min(I64_MAX, y))
        else:
            c = 2
            y = rng.choice([0, stock[x], stock[x] + 1, max(0, stock[x] - 1), I64_MAX, cap,
                            rng.randint(0, I64_MAX), rng.randint(0, cap)])
        ops += [c, x, y]
        _t05_sim_step(stock, cap, c, x, y)
    return [prices, cap, ops]


def t05_gen_valid(rng):
    return _t05_gen(rng)


def t05_gen_invalid(rng):
    prices, cap, ops = _t05_gen(rng, 20)
    K = len(prices)
    k = rng.randrange(10)
    if k == 0:
        return [[], cap, [o for o in ops[:0]]]
    if k == 1:
        return [prices + [rng.randint(0, 10)] * (10 - K + rng.randint(0, 2)), cap, ops]
    if k == 2:
        p = prices[:]
        p[rng.randrange(K)] = rng.choice([-1, 10 ** 9 + 1, I64_MIN, I64_MAX])
        return [p, cap, ops]
    if k == 3:
        return [prices, rng.choice([0, -1, 10 ** 9 + 1, I64_MAX]), ops]
    if k == 4:
        return [prices, cap, ops + [1] * rng.choice([1, 2])]
    if k == 5:
        big = [2, 0, 0] * 1000 + [1, 0, 5]
        return [prices, cap, big]
    if k == 6:
        return [prices, cap, ops + [rng.choice([0, 4, -1, 5]), 0, 1]]
    if k == 7:
        return [prices, cap, ops + [rng.choice([1, 2, 3]), rng.choice([-1, K, K + 3]), 1 if K > 1 else 0]]
    if k == 8:
        return [prices, cap, ops + [rng.choice([1, 2]), rng.randrange(K), rng.choice([-1, I64_MIN, -5])]]
    x = rng.randrange(K)
    return [prices, cap, ops + [1, x, 5, 3, x, rng.choice([x, K, -1, K + 1])]]


T05_EDGES_VALID = [
    [[5], 10, []], [[10 ** 9] * 9, 10 ** 9, sum(([1, i, I64_MAX] for i in range(9)), [])],
    [[3, 4], 10, [1, 0, I64_MAX, 1, 0, I64_MAX, 2, 0, 11, 2, 0, 10]],
    [[3, 4], 10, [1, 0, 7, 1, 1, 6, 3, 0, 1, 2, 0, 4]],
    [[1, 1], 1, [1, 0, 1, 3, 0, 1, 3, 1, 0, 3, 0, 1]],
    [[2], 5, [2, 0, 0, 1, 0, 5, 2, 0, 6, 2, 0, 5]],
    [[7, 0, 9], 100, [1, 0, I64_MAX - 50, 1, 2, 99, 3, 0, 2, 3, 2, 1]],
]

T05_EDGES_INVALID = [
    [[], 10, []], [[1] * 10, 5, []], [[1], 0, []], [[-1], 5, [1, 0, 1]],
    [[1], 5, [1, 0]], [[1, 2], 5, [1, 2, 3]], [[1, 2], 5, [1, -1, 3]],
    [[1, 2], 5, [3, 0, 0]], [[1, 2], 5, [3, 0, 2]], [[1], 5, [1, 0, -1]], [[1], 5, [4, 0, 1]],
    [[1], 10 ** 9 + 1, []],
]


@task("t05", [("prices", "[int]"), ("cap", "int"), ("ops", "[int]")], "int", T05_SPEC,
      t05_valid, t05_gen_valid, t05_gen_invalid, T05_EDGES_VALID, T05_EDGES_INVALID, t05_brute)
def capped_stock_value(prices, cap, ops):
    stock = [0] * len(prices)
    for k in range(0, len(ops), 3):
        _t05_sim_step(stock, cap, ops[k], ops[k + 1], ops[k + 2])
    total = 0
    for i, p in enumerate(prices):
        total += stock[i] * p
    return total


# ---------------------------------------------------------------------------
# t06: merge into a buffer, keeping at most two copies of each value
# ---------------------------------------------------------------------------

T06_SPEC = """
a holds m sorted values in a[0..m-1], followed by len(b) free slots a[m..len(a)-1];
b holds sorted values. Return a new array with the multiset union of a[0..m-1] and b
in non-decreasing order, except that no value may appear more than twice in the
result: if a value occurs c times in total across a[0..m-1] and b, it appears
min(c, 2) times. The free slots are not data and never appear in the result.
The result's length is therefore at most m + len(b) and can be smaller. If m = 0 and b
is empty, return an empty array. Values can be any signed 64-bit integers, including
negative ones and the extremes.
Example: a = [1, 1, 4, 0, 0, 0], m = 3, b = [1, 4, 9] gives [1, 1, 4, 4, 9].

Valid inputs: m >= 0; len(a) == m + len(b); a[0..m-1] is non-decreasing; b is
non-decreasing; every free slot a[m..len(a)-1] equals 0; len(a) <= 2000.
"""


def t06_valid(a, m, b):
    return (m >= 0 and len(a) == m + len(b) and nondecreasing(a[:m]) and nondecreasing(b)
            and all(v == 0 for v in a[m:]) and len(a) <= 2000)


def t06_brute(a, m, b):
    cnt = Counter(a[:m]) + Counter(b)
    out = []
    for v in sorted(cnt):
        out += [v] * min(2, cnt[v])
    return out


def _t06_part(rng, nmax):
    r = rng.random()
    if r < 0.3:
        pool = [I64_MIN, I64_MAX, 0, -1, 1, rng.randint(I64_MIN, I64_MAX)]
        return sorted(rng.choice(pool) for _ in range(size(rng, nmax)))
    if r < 0.6:
        return sorted_arr(rng, nmax, -3, 3)
    return sorted_arr(rng, nmax, I64_MIN, I64_MAX)


def t06_gen_valid(rng):
    x = _t06_part(rng, 30)
    b = _t06_part(rng, 30)
    return [x + [0] * len(b), len(x), b]


def t06_gen_invalid(rng):
    k = rng.randrange(6)
    x = _t06_part(rng, 20)
    b = _t06_part(rng, 20)
    if k == 0:
        mneg = rng.choice([-1, -2, -len(b) if b else -1])
        n = len(b) + mneg
        if n < 0:
            b = b + [b[-1] if b else 0] * (-n)
            n = 0
        return [[0] * n, mneg, b]
    if k == 1:
        a = x + [0] * (len(b) + rng.choice([1, -1] if b else [1, 2]))
        return [a, len(x), b]
    if k == 2:
        for _ in range(50):
            x = _t06_part(rng, 20)
            if len(set(x)) >= 2:
                break
        else:
            x = [1, 2]
        idx = [i for i in range(len(x) - 1) if x[i] != x[i + 1]]
        i = rng.choice(idx)
        x = x[:]
        x[i], x[i + 1] = x[i + 1], x[i]
        return [x + [0] * len(b), len(x), b]
    if k == 3:
        for _ in range(50):
            b = _t06_part(rng, 20)
            if len(set(b)) >= 2:
                break
        else:
            b = [1, 2]
        idx = [i for i in range(len(b) - 1) if b[i] != b[i + 1]]
        i = rng.choice(idx)
        b = b[:]
        b[i], b[i + 1] = b[i + 1], b[i]
        return [x + [0] * len(b), len(x), b]
    if k == 4:
        if not b:
            b = [rng.randint(-5, 5)]
        slots = [0] * len(b)
        slots[rng.randrange(len(slots))] = rng.choice([1, -1, I64_MAX, I64_MIN, b[0]]) or 1
        return [x + slots, len(x), b]
    x = sorted(rng.randint(-50, 50) for _ in range(1500))
    b = sorted(rng.randint(-50, 50) for _ in range(501))
    return [x + [0] * len(b), len(x), b]


T06_EDGES_VALID = [
    [[], 0, []], [[0], 0, [0]], [[5], 1, []], [[1, 1, 4, 0, 0, 0], 3, [1, 4, 9]],
    [[7, 7, 7, 0, 0], 3, [7, 7]], [[I64_MIN, I64_MAX, 0, 0], 2, [I64_MIN, I64_MAX]],
    [[0, 0, 0, 0], 2, [0, 0]], [[-3, -3, 0, 0, 0], 2, [-3, 0, 0]],
    [[0, 0, 0], 0, [-1, -1, -1]],
]

T06_EDGES_INVALID = [
    [[], -1, [1]], [[1, 0], 1, []], [[1], 1, [2]], [[2, 1, 0], 2, [3]], [[1, 0, 0], 1, [3, 2]],
    [[1, 5], 1, [2]], [[1, 0, 7], 1, [2, 3]], [[0] * 2001, 0, [0] * 2001],
]


@task("t06", [("a", "[int]"), ("m", "int"), ("b", "[int]")], "[int]", T06_SPEC, t06_valid,
      t06_gen_valid, t06_gen_invalid, T06_EDGES_VALID, T06_EDGES_INVALID, t06_brute)
def merge_cap_two(a, m, b):
    i, j = 0, 0
    out = []
    n = len(b)
    while i < m or j < n:
        if j >= n or (i < m and a[i] <= b[j]):
            v = a[i]
            i += 1
        else:
            v = b[j]
            j += 1
        if len(out) >= 2 and out[-1] == v and out[-2] == v:
            continue
        out.append(v)
    return out


# ---------------------------------------------------------------------------
# t07: interpolated percentile in permille, floor of the exact value
# ---------------------------------------------------------------------------

T07_SPEC = """
Return the q-permille percentile of xs (q = 500 is the median) using this exact rule.
Let s be xs sorted in non-decreasing order (xs itself may be in any order and may
contain duplicates) and let n = len(xs). The position is pos = q * (n - 1) / 1000 as an
exact rational number. Let i = floor(pos) and f = pos - i, so 0 <= f < 1.
If f == 0, return s[i]. Otherwise return floor(s[i] + (s[i+1] - s[i]) * f): the exact
interpolated value rounded down toward negative infinity (so an interpolated -2.5
gives -3, and 2.5 gives 2).
All arithmetic is exact: s[i+1] - s[i] can be as large as 2^64 - 1 and the product with
the numerator of f is even larger, but the result always lies between s[i] and s[i+1]
and therefore fits in signed 64-bit.
Examples: xs = [10, 20], q = 500 gives 15; xs = [3, 1, 2], q = 250 gives 1 (pos = 0.5,
1 + 0.5 = 1.5, floor 1); xs = [-3, -2], q = 500 gives -3 (-2.5 rounds down);
xs = [4], any valid q gives 4.

Valid inputs: 1 <= len(xs) <= 10000; 0 <= q <= 1000.
"""


def t07_valid(xs, q):
    return 1 <= len(xs) <= 10000 and 0 <= q <= 1000


def t07_brute(xs, q):
    n = len(xs)
    pos = Fraction(q * (n - 1), 1000)
    i = math.floor(pos)
    f = pos - i
    sm = heapq.nsmallest(min(n, i + 2), xs)
    if f == 0:
        return sm[i]
    return math.floor(Fraction(sm[i]) + (sm[i + 1] - sm[i]) * f)


def _t07_xs(rng, nmax):
    r = rng.random()
    if r < 0.35:
        pool = [I64_MIN, I64_MAX, I64_MIN + 1, I64_MAX - 1, 0, -1, 1]
        n = max(1, size(rng, nmax))
        return [rng.choice(pool) for _ in range(n)]
    if r < 0.6:
        return arr(rng, nmax, I64_MIN, I64_MAX, nmin=1)
    return arr(rng, nmax, -7, 7, nmin=1)


def t07_gen_valid(rng):
    if rng.random() < 0.3:
        # straddle: interpolate between a very negative and a very positive neighbour
        n = rng.randint(2, 12)
        k = rng.randint(1, n - 1)
        lo = [rng.choice([I64_MIN, I64_MIN + 1, rng.randint(I64_MIN, -(1 << 62))]) for _ in range(k)]
        hi = [rng.choice([I64_MAX, I64_MAX - 1, rng.randint(1 << 62, I64_MAX)]) for _ in range(n - k)]
        xs = lo + hi
        rng.shuffle(xs)
        qs = [q for q in range(0, 1001) if (k - 1) * 1000 < q * (n - 1) < k * 1000]
        if qs:
            return [xs, rng.choice(qs)]
    xs = _t07_xs(rng, 40)
    q = rng.choice([0, 1000, 500, 1, 999, 250, 750, 333, 667, 900, 100, rng.randint(0, 1000)])
    return [xs, q]


def t07_gen_invalid(rng):
    k = rng.randrange(3)
    if k == 0:
        return [_t07_xs(rng, 40), rng.choice([-1, 1001, 1500, 2000, I64_MAX, I64_MIN, -500, 100000])]
    if k == 1:
        return [[], rng.choice([0, 500, 1000])]
    return [[rng.randint(-5, 5) for _ in range(rng.choice([10001, 10002, 12000]))],
            rng.choice([0, 500, 1000])]


T07_EDGES_VALID = [
    [[4], 0], [[4], 1000], [[10, 20], 500], [[3, 1, 2], 250], [[-3, -2], 500],
    [[I64_MIN, I64_MAX], 500], [[I64_MAX, I64_MIN], 1], [[I64_MIN, I64_MAX], 999],
    [[I64_MIN, I64_MAX], 0], [[I64_MIN, I64_MAX], 1000], [[I64_MIN, I64_MIN + 1], 500],
    [[5, 5, 5, 5], 333], [list(range(10, 0, -1)), 450],
]

T07_EDGES_INVALID = [
    [[], 500], [[1, 2, 3], 1001], [[1, 2, 3], -1], [[7], 1001], [[7], -1],
    [[0] * 10001, 500],
]


@task("t07", [("xs", "[int]"), ("q", "int")], "int", T07_SPEC, t07_valid,
      t07_gen_valid, t07_gen_invalid, T07_EDGES_VALID, T07_EDGES_INVALID, t07_brute)
def percentile_permille(xs, q):
    s = sorted(xs)
    n = len(s)
    i, r = divmod(q * (n - 1), 1000)
    if r == 0:
        return s[i]
    return s[i] + ((s[i + 1] - s[i]) * r) // 1000


# ---------------------------------------------------------------------------
# t08: value of a digit array modulo m, with sign and floor remainder
# ---------------------------------------------------------------------------

T08_SPEC = """
d lists the digits of a non-negative integer V written in the given base, most
significant digit first: V = sum of d[i] * base^(len(d)-1-i). Leading zero digits are
allowed, and V = 0 when d is empty. The signed value is W = -V when neg is true and
W = V when neg is false.
Return W modulo m as the non-negative floor remainder: the unique r with 0 <= r < m
such that W - r is divisible by m. For a negative W this is not the truncated remainder:
with base 10, d = [7], neg = true, m = 3 the answer is 2 (since -7 = 3*(-3) + 2).
V itself can have thousands of digits, and when m is close to 9223372036854775807 the
products of a remainder with base exceed the 64-bit range, so the computation must
stay exact throughout. When m = 1 the answer is 0.
Examples: base 2, d = [1, 0, 1], neg = false, m = 4 gives 1; base 16, d = [15, 15],
neg = true, m = 256 gives 1; base 10, d = [], neg = true, m = 5 gives 0.

Valid inputs: 2 <= base <= 36; every digit satisfies 0 <= d[i] < base;
m >= 1; len(d) <= 2000.
"""


def t08_valid(d, base, neg, m):
    return 2 <= base <= 36 and all(0 <= x < base for x in d) and m >= 1 and len(d) <= 2000


_DIG = "0123456789abcdefghijklmnopqrstuvwxyz"


def t08_brute(d, base, neg, m):
    v = int("".join(_DIG[x] for x in d), base) if d else 0
    w = -v if neg else v
    return w % m


def t08_gen_valid(rng):
    base = rng.choice([2, 10, 16, 36, 35, 3, rng.randint(2, 36)])
    r = rng.random()
    n = size(rng, 60) if rng.random() < 0.9 else rng.randint(0, 2000)
    if r < 0.3:
        d = [base - 1] * n
    elif r < 0.45:
        d = [0] * rng.randint(0, 5) + [rng.randint(0, base - 1) for _ in range(n)]
        d = d[:2000]
    else:
        d = [rng.choice([0, base - 1, rng.randint(0, base - 1)]) for _ in range(n)]
    m = rng.choice([1, 2, 3, I64_MAX, I64_MAX - 1, I64_MAX - 24, (1 << 62) + 1, 1 << 62,
                    base ** 5 + 1, 10 ** 18 + 9, 1000000007, rng.randint(1, I64_MAX),
                    rng.randint(1, 100)])
    return [d, base, rng.random() < 0.5, m]


def t08_gen_invalid(rng):
    d, base, neg, m = t08_gen_valid(rng)
    k = rng.randrange(5)
    if k == 0:
        d = d[:] + [0]
        d[rng.randrange(len(d))] = rng.choice([base, base + 1, -1, 36, 100, I64_MAX])
        if 0 <= d[-1] < base and all(0 <= x < base for x in d):
            d[-1] = base
        return [d, base, neg, m]
    if k == 1:
        nb = rng.choice([1, 0, -1, 37, 64, 100])
        dd = [x % max(1, min(nb, 36)) if nb >= 1 else 0 for x in d]
        return [dd, nb, neg, m]
    if k == 2:
        return [d, base, neg, rng.choice([0, -1, -7, I64_MIN, -(1 << 40)])]
    if k == 3:
        return [[rng.randint(0, base - 1) for _ in range(rng.choice([2001, 2002, 2500]))], base, neg, m]
    return [d + [base], base, neg, m]


T08_EDGES_VALID = [
    [[1, 0, 1], 2, False, 4], [[15, 15], 16, True, 256], [[], 10, True, 5], [[7], 10, True, 3],
    [[9] * 100, 10, False, I64_MAX], [[9] * 100, 10, True, I64_MAX], [[35] * 2000, 36, True, I64_MAX - 1],
    [[0, 0, 0], 10, True, 7], [[1], 2, True, 1], [[1] + [0] * 63, 2, True, I64_MAX],
    [[8, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0], 16, False, I64_MAX],
]

T08_EDGES_INVALID = [
    [[10], 10, False, 7], [[-1], 10, False, 7], [[0], 1, False, 7], [[5], 37, False, 7],
    [[1, 2], 10, False, 0], [[1, 2], 10, True, -3], [[1] * 2001, 2, False, 7],
    [[36], 36, False, I64_MAX],
]


@task("t08", [("d", "[int]"), ("base", "int"), ("neg", "bool"), ("m", "int")], "int", T08_SPEC,
      t08_valid, t08_gen_valid, t08_gen_invalid, T08_EDGES_VALID, T08_EDGES_INVALID, t08_brute)
def digits_floor_mod(d, base, neg, m):
    r = 0
    for x in d:
        r = (r * base + x) % m
    if neg:
        r = (m - r) % m
    return r


# ---------------------------------------------------------------------------
# self-check
# ---------------------------------------------------------------------------

def _fits(v):
    if isinstance(v, bool):
        return True
    if isinstance(v, int):
        return I64_MIN <= v <= I64_MAX
    if isinstance(v, list):
        return all(_fits(x) for x in v)
    return False


def _types_ok(t, args):
    if len(args) != len(t["params"]):
        return False
    for (name, ty), v in zip(t["params"], args):
        if ty == "bool" and not isinstance(v, bool):
            return False
        if ty == "int" and (isinstance(v, bool) or not isinstance(v, int)):
            return False
        if ty == "[int]" and not (isinstance(v, list) and all(isinstance(x, int) and not isinstance(x, bool) for x in v)):
            return False
        if not _fits(v):
            return False
    return True


if __name__ == "__main__":
    import sys
    import time
    import copy
    N = 2000
    ok_all = True
    assert [t["id"] for t in TASKS] == ["t%02d" % i for i in range(1, 9)]
    for t in TASKS:
        rng = random.Random(1000 + int(t["id"][1:]))
        nv = ni = 0
        mism = 0
        worst = 0.0
        problems = []
        for _ in range(N):
            args = t["gen_valid"](rng)
            assert _types_ok(t, args), (t["id"], "type", args)
            if t["valid"](*args):
                nv += 1
                a1 = copy.deepcopy(args)
                t0 = time.perf_counter()
                r = t["ref"](*a1)
                worst = max(worst, time.perf_counter() - t0)
                b = t["brute"](*copy.deepcopy(args))
                if r != b:
                    mism += 1
                    if len(problems) < 3:
                        problems.append(("mismatch", args, r, b))
                if not _fits(r):
                    problems.append(("result-range", args, r))
                if a1 != args:
                    problems.append(("ref mutated args", args))
            args = t["gen_invalid"](rng)
            assert _types_ok(t, args), (t["id"], "type-invalid", args)
            if not t["valid"](*args):
                ni += 1
        for args in t["edges_valid"]:
            assert _types_ok(t, args), (t["id"], "edge type", args)
            if not t["valid"](*args):
                problems.append(("edge_valid not valid", args))
                continue
            r, b = t["ref"](*copy.deepcopy(args)), t["brute"](*copy.deepcopy(args))
            if r != b or not _fits(r):
                problems.append(("edge mismatch", args, r, b))
        for args in t["edges_invalid"]:
            assert _types_ok(t, args), (t["id"], "edge type", args)
            if t["valid"](*args):
                problems.append(("edge_invalid is valid", args))
        fv, fi = nv / N, ni / N
        good = fv >= 0.9 and fi >= 0.9 and mism == 0 and not problems
        ok_all &= good
        print("%s %-22s valid=%.3f invalid=%.3f ref==brute=%s worst_ref=%.1fms %s" % (
            t["id"], t["name"], fv, fi, "OK" if mism == 0 else "FAIL(%d)" % mism,
            worst * 1000, "" if good else "PROBLEMS"))
        for p in problems[:5]:
            print("   ", str(p)[:300])
    print("ALL OK" if ok_all else "SELF-CHECK FAILED")
    sys.exit(0 if ok_all else 1)
