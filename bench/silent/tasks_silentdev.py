"""Dev task set s01..s08 for the silent-wrong-answer eval.

Each task combines at least two traps (overflow in intermediates, floor vs truncating
division, inclusive range math, in-spec malformed data with a stated return value, and
preconditions that a careless implementation can ignore while still returning a
plausible value).
"""
import bisect
import re
import sys
import time

from common import *

TASKS = []


def task(id, params, ret, spec, valid, gen_valid, gen_invalid, edges_valid, edges_invalid, brute):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, valid=valid, gen_valid=gen_valid, gen_invalid=gen_invalid,
                          edges_valid=edges_valid, edges_invalid=edges_invalid, brute=brute))
        return f
    return deco


def is_int(x):
    return type(x) is int


def fits(x):
    return is_int(x) and I64_MIN <= x <= I64_MAX


def int_list(xs):
    return type(xs) is list and all(fits(x) for x in xs)


def nondecreasing(a):
    return all(a[i] <= a[i + 1] for i in range(len(a) - 1))


def unsort(rng, a):
    """Return a copy of a that is not nondecreasing (a must hold 2+ distinct values)."""
    b = list(a)
    idx = [i for i in range(len(b) - 1) if b[i] != b[i + 1]]
    i = rng.choice(idx)
    b[i], b[i + 1] = b[i + 1], b[i]
    return b


BIG = [I64_MIN, I64_MIN + 1, I64_MIN + 2, -(1 << 62), -1, 0, 1, (1 << 62), I64_MAX - 2, I64_MAX - 1, I64_MAX]


def big_val(rng):
    r = rng.random()
    if r < 0.45:
        return rng.choice(BIG)
    if r < 0.75:
        return rng.randint(-6, 6)
    return rng.randint(I64_MIN, I64_MAX)


# ---------------------------------------------------------------------------
# s01: parse a signed decimal with a bound, two distinct error codes
# ---------------------------------------------------------------------------

S01_LIMIT = 10 ** 18
S01_CHARS = "0123456789+- abxe_.\t"


def s01_valid(text):
    return int_list(text) and 1 <= len(text) <= 40 and all(32 <= c <= 126 for c in text)


def s01_brute(text):
    s = "".join(chr(c) for c in text)
    if not re.fullmatch(r"[+-]?[0-9]+", s, flags=re.ASCII):
        return I64_MIN
    v = int(s, 10)
    if v > S01_LIMIT or v < -S01_LIMIT:
        return I64_MAX
    return v


def s01_digits(rng):
    r = rng.random()
    if r < 0.3:
        core = rng.choice(["0", "1", "5", "9", "10", "1000000000000000000", "1000000000000000001",
                           "999999999999999999", "9223372036854775807", "9223372036854775808",
                           "18446744073709551616", "18446744073709551615", "99999999999999999999",
                           "1844674407370955161" + "7", "10000000000000000000"])
    elif r < 0.5:
        core = str(rng.randint(0, 10 ** rng.randint(1, 25)))
    else:
        core = str(rng.randint(0, 10 ** 19))
    return core


def s01_gen_valid(rng):
    sign = rng.choice(["", "", "-", "+", "-"])
    core = s01_digits(rng)
    room = 40 - len(sign) - len(core)
    if room > 0 and rng.random() < 0.35:
        core = "0" * rng.randint(1, room) + core
    s = sign + core
    r = rng.random()
    if r < 0.4:
        # in-spec malformed data
        kind = rng.randrange(9)
        if kind == 0:
            s = rng.choice(["+", "-", "+-1", "-+1", "--5", "++5", "5-", "1+2", "-"])
        elif kind == 1:
            p = rng.randint(0, len(s))
            s = s[:p] + " " + s[p:]
        elif kind == 2:
            p = rng.randint(1, len(s)) if len(s) > 1 else 1
            s = s[:p] + "_" + s[p:]
        elif kind == 3:
            s = s + rng.choice(["a", "e5", ".", ".0", "x", "L"])
        elif kind == 4:
            s = rng.choice(["0x10", "1e3", " 7", "7 ", "1_000", "--0", "+ 1", "- 1", "~1", "(1)"])
        elif kind == 5:
            s = rng.choice(["-", "+"]) + rng.choice(["-", "+"]) + core
        elif kind == 6:
            s = "".join(rng.choice(S01_CHARS[:-1]) for _ in range(rng.randint(1, 10)))
        elif kind == 7:
            s = s + rng.choice(["/", ":"])  # the codes just below '0' and just above '9'
        else:
            s = rng.choice(["", ""]) + " "
    s = s[:40]
    if not s:
        s = "0"
    return [codes(s)]


def s01_gen_invalid(rng):
    kind = rng.randrange(4)
    if kind == 0:
        return [[]]
    if kind == 1:
        # too long, otherwise a perfectly readable number
        n = rng.randint(41, 60)
        core = str(rng.randint(0, 999))
        sign = rng.choice(["", "-", "+"])
        return [codes(sign + ("0" * n + core)[-(n - len(sign)):])]
    # a code outside the printable range, next to otherwise fine text
    s = codes(rng.choice(["12", "-5", "+0", "7", "1000000000000000000", "abc", "1 2"]))
    bad = rng.choice([0, 9, 10, 13, 31, 127, 128, 160, 255, 1632, 65296, -1, -48, 48 + 256, I64_MAX, I64_MIN])
    p = rng.randint(0, len(s))
    s = s[:p] + [bad] + s[p:]
    return [s[:40]]


@task(
    id="s01",
    params=[("text", "[int]")],
    ret="int",
    spec="""
text holds the character codes of a string. Decide whether it is a decimal integer
literal and return its value, with two error codes.

Grammar: an optional single sign character, '+' (43) or '-' (45), followed by one or
more digits '0' (48) to '9' (57). Nothing else is allowed anywhere: no spaces, no
underscores, no second sign, no decimal point, no exponent, no hex prefix, no
characters before or after. Leading zeros are allowed and do not change the value
(so "0000000000000000000000000000000000000007" is 7). "-0" and "+0" are 0.

Return:
- -9223372036854775808 if text does not match the grammar (this check comes first,
  so a malformed text is reported as malformed even if it is also very long).
- 9223372036854775807 if text matches the grammar but its exact mathematical value
  v is outside [-1000000000000000000, 1000000000000000000] (that is, |v| > 10^18).
  This includes literals whose value does not fit in 64 bits at all.
- otherwise the value v itself.

The values -10^18 and 10^18 themselves are in range and are returned as is.

Valid inputs: 1 <= len(text) <= 40, and every element of text is in [32, 126]
(printable ASCII, space included).
""",
    valid=s01_valid,
    gen_valid=s01_gen_valid,
    gen_invalid=s01_gen_invalid,
    edges_valid=[[codes("0")], [codes("-0")], [codes("+7")], [codes("1000000000000000000")],
                 [codes("-1000000000000000000")], [codes("1000000000000000001")],
                 [codes("-1000000000000000001")], [codes("9223372036854775807")],
                 [codes("-9223372036854775808")], [codes("18446744073709551617")],
                 [codes("0" * 39 + "5")], [codes("-" + "0" * 38 + "9")], [codes("9" * 40)],
                 [codes("-")], [codes("+")], [codes(" ")], [codes(" 5")], [codes("5 ")],
                 [codes("1_000")], [codes("--1")], [codes("+-1")], [codes("1e9")],
                 [codes("12a")], [codes(":")], [codes("/1")], [codes("9" * 39 + "x")]],
    edges_invalid=[[[]], [codes("0" * 41)], [codes("0" * 40 + "1")], [codes("12") + [10]],
                   [[9] + codes("5")], [codes("1") + [0]], [codes("7") + [127]],
                   [[1633]], [codes("-") + [-1]]],
    brute=s01_brute,
)
def parse_bounded(text):
    n = len(text)
    i = 0
    neg = False
    if text[0] == 43 or text[0] == 45:
        neg = text[0] == 45
        i = 1
    if i == n:
        return I64_MIN
    v = 0
    over = False
    for j in range(i, n):
        c = text[j]
        if c < 48 or c > 57:
            return I64_MIN
        if not over:
            v = v * 10 + (c - 48)
            if v > S01_LIMIT:
                over = True
    if over:
        return I64_MAX
    return -v if neg else v


# ---------------------------------------------------------------------------
# s02: count of sorted values inside an inclusive range
# ---------------------------------------------------------------------------

def s02_valid(a, lo, hi):
    return (int_list(a) and fits(lo) and fits(hi) and len(a) <= 1000
            and nondecreasing(a) and lo <= hi)


def s02_brute(a, lo, hi):
    return sum(1 for v in a if lo <= v <= hi)


def s02_pick(rng, a):
    r = rng.random()
    if a and r < 0.5:
        v = rng.choice(a) + rng.choice([-1, 0, 0, 1])
        return max(I64_MIN, min(I64_MAX, v))
    return big_val(rng)


def s02_gen_valid(rng):
    r = rng.random()
    if r < 0.4:
        a = sorted(big_val(rng) for _ in range(size(rng, 30)))
    elif r < 0.5:
        a = sorted(rng.randint(I64_MIN, I64_MAX) for _ in range(rng.randint(0, 1000)))
    else:
        a = sorted_arr(rng, 40, I64_MIN, I64_MAX)
    lo, hi = s02_pick(rng, a), s02_pick(rng, a)
    if rng.random() < 0.2:
        hi = lo
    if lo > hi:
        lo, hi = hi, lo
    return [a, lo, hi]


def s02_gen_invalid(rng):
    while True:
        a, lo, hi = s02_gen_valid(rng)
        kind = rng.randrange(3)
        if kind == 0 and len(set(a)) >= 2:
            return [unsort(rng, a), lo, hi]
        if kind == 1:
            if lo == hi:
                if hi == I64_MAX:
                    hi -= 1
                else:
                    lo += 1
            else:
                lo, hi = hi, lo
            return [a, lo, hi]
        if kind == 2:
            b = sorted(rng.choice(BIG + [0, 1, 2]) for _ in range(rng.randint(1001, 1100)))
            return [b, lo, hi]


@task(
    id="s02",
    params=[("a", "[int]"), ("lo", "int"), ("hi", "int")],
    ret="int",
    spec="""
a is sorted in nondecreasing order. Return how many elements v of a satisfy
lo <= v <= hi. Both ends are inclusive. Duplicates are counted once per occurrence.

When lo == hi the result is the number of occurrences of that one value. The answer
is 0 when no element lies in the range, for example when hi < a[0] or lo > the last
element, and always 0 for an empty a.

Examples: a = [1, 2, 2, 3], lo = 2, hi = 2 gives 2; lo = 0, hi = 1 gives 1;
lo = 4, hi = 9 gives 0. lo and hi may be any 64-bit values, including
-9223372036854775808 and 9223372036854775807 (hi = 9223372036854775807 counts every
element >= lo, and a may itself contain both extremes).

Valid inputs: len(a) <= 1000; a is sorted in nondecreasing order
(a[i] <= a[i+1] for every i); lo <= hi.
""",
    valid=s02_valid,
    gen_valid=s02_gen_valid,
    gen_invalid=s02_gen_invalid,
    edges_valid=[[[], 0, 0], [[5], 5, 5], [[I64_MAX], I64_MAX, I64_MAX], [[I64_MIN], I64_MIN, I64_MIN],
                 [[I64_MIN, I64_MAX], I64_MIN, I64_MAX], [[1, 2, 2, 3], 2, 2],
                 [[I64_MAX - 1, I64_MAX, I64_MAX], I64_MAX, I64_MAX],
                 [[I64_MIN, I64_MIN, I64_MIN + 1], I64_MIN, I64_MIN], [[0, 0, 0], 1, I64_MAX],
                 [[-3, -1, 4], -2, 3]],
    edges_invalid=[[[3, 1, 2], 0, 10], [[1, 2, 3], 3, 2], [[2, 1], 1, 2],
                   [[1, 2, 3], I64_MAX, I64_MIN], [[0] * 1001, 0, 0], [[I64_MAX, I64_MIN], I64_MIN, I64_MAX]],
    brute=s02_brute,
)
def count_in_range(a, lo, hi):
    left = bisect.bisect_left(a, lo)
    right = bisect.bisect_right(a, hi)
    return right - left


# ---------------------------------------------------------------------------
# s03: floor-division bucketing with negative offsets
# ---------------------------------------------------------------------------

def s03_valid(a, origin, width, nb):
    return (int_list(a) and fits(origin) and fits(width) and is_int(nb)
            and len(a) <= 1000 and width >= 1 and 1 <= nb <= 64)


def s03_brute(a, origin, width, nb):
    out = [0] * (nb + 2)
    for v in a:
        if v < origin:
            out[0] += 1
            continue
        placed = False
        for i in range(nb):
            if origin + i * width <= v <= origin + (i + 1) * width - 1:
                out[i + 1] += 1
                placed = True
                break
        if not placed:
            out[nb + 1] += 1
    return out


def s03_gen_valid(rng):
    width = rng.choice([1, 1, 2, 3, 7, 10, 1 << 62, I64_MAX, I64_MAX - 1, ival(rng, 1, 100), rng.randint(1, I64_MAX)])
    origin = rng.choice([0, 0, -1, 1, -5, 5, I64_MIN, I64_MAX, -(1 << 62), rng.randint(I64_MIN, I64_MAX)])
    nb = rng.choice([1, 1, 2, 3, 4, 64, ival(rng, 1, 64)])
    n = size(rng, 30)
    a = []
    for _ in range(n):
        r = rng.random()
        if r < 0.45:
            # just around bucket edges, including negative offsets
            i = rng.randint(-2, nb + 1)
            v = origin + i * width + rng.choice([-1, 0, 0, 1, width - 1, width])
        elif r < 0.75:
            v = big_val(rng)
        else:
            v = origin + rng.randint(-3 * width, (nb + 2) * width)
        a.append(max(I64_MIN, min(I64_MAX, v)))
    if rng.random() < 0.03:
        a = [big_val(rng) for _ in range(1000)]
    return [a, origin, width, nb]


def s03_gen_invalid(rng):
    a, origin, width, nb = s03_gen_valid(rng)
    kind = rng.randrange(4)
    if kind == 0:
        width = rng.choice([0, -1, -2, -10, I64_MIN, -I64_MAX, -(1 << 62)])
    elif kind == 1:
        nb = rng.choice([0, 0, -1, -2, I64_MIN])
    elif kind == 2:
        nb = rng.choice([65, 66, 100, 1000])
    else:
        a = [rng.choice(BIG) for _ in range(rng.randint(1001, 1050))]
    return [a, origin, width, nb]


@task(
    id="s03",
    params=[("a", "[int]"), ("origin", "int"), ("width", "int"), ("nb", "int")],
    ret="[int]",
    spec="""
Histogram the values of a into nb buckets of equal width starting at origin.

For each value v, its bucket index is q = floor((v - origin) / width), computed with
exact mathematical integers (v - origin may be outside the 64-bit range) and rounding
toward negative infinity (so v = origin - 1 gives q = -1, never 0). Bucket i therefore
holds exactly the integers origin + i*width .. origin + (i+1)*width - 1, inclusive.

Return a list out of length nb + 2:
- out[0] = number of values with q < 0,
- out[i + 1] = number of values with q == i, for 0 <= i < nb,
- out[nb + 1] = number of values with q >= nb.

Every value of a is counted exactly once, so the entries of out add up to len(a).
For a = [] the result is nb + 2 zeros.

Valid inputs: len(a) <= 1000; width >= 1; 1 <= nb <= 64.
""",
    valid=s03_valid,
    gen_valid=s03_gen_valid,
    gen_invalid=s03_gen_invalid,
    edges_valid=[[[], 0, 1, 1], [[-1, 0, 9, 10, 19, 20], 0, 10, 2], [[-1, -10, -11], 0, 10, 1],
                 [[I64_MIN, I64_MAX], I64_MIN, I64_MAX, 2], [[I64_MAX], I64_MIN, 1, 64],
                 [[I64_MIN], I64_MAX, 1, 1], [[I64_MIN, I64_MAX, 0], 0, I64_MAX, 1],
                 [[-7, -6, -5, -4], -5, 2, 3], [[I64_MAX, I64_MAX - 1], I64_MAX, 1, 1]],
    edges_invalid=[[[1, 2], 0, 0, 1], [[1, 2], 0, -1, 1], [[1, 2], 0, 10, 0], [[5], 0, 1, 65],
                   [[5], 0, 1, -1], [[0] * 1001, 0, 1, 1], [[3], 10, I64_MIN, 2]],
    brute=s03_brute,
)
def bucket_counts(a, origin, width, nb):
    out = [0] * (nb + 2)
    for v in a:
        q = (v - origin) // width
        if q < 0:
            out[0] += 1
        elif q >= nb:
            out[nb + 1] += 1
        else:
            out[q + 1] += 1
    return out


# ---------------------------------------------------------------------------
# s04: best fixed-length window, prefix sums overflow, tie-break
# ---------------------------------------------------------------------------

def s04_windows_fit(a, k):
    s = sum(a[:k])
    if not fits(s):
        return False
    for i in range(k, len(a)):
        s += a[i] - a[i - k]
        if not fits(s):
            return False
    return True


def s04_valid(a, k):
    return (int_list(a) and is_int(k) and len(a) <= 2000 and 1 <= k <= len(a)
            and s04_windows_fit(a, k))


def s04_brute(a, k):
    best = None
    best_i = -1
    for i in range(len(a) - k + 1):
        s = 0
        for j in range(i, i + k):
            s += a[j]
        if best is None or s > best:
            best, best_i = s, i
    q = abs(best) // k
    if best < 0:
        q = -q - (1 if abs(best) % k else 0)
    return [best, best_i, q]


def s04_candidate(rng):
    r = rng.random()
    if r < 0.3:
        # alternating extremes: every even window is ~0, prefix sums run far past 64 bits
        n = rng.randint(1, 40)
        x = rng.choice([I64_MAX, I64_MAX - 1, -I64_MAX, I64_MIN + 1, 1 << 62])
        a = [x if i % 2 == 0 else -x for i in range(n)]
        if rng.random() < 0.5 and n >= 2:
            a = [-v for v in a]
        k = rng.randint(1, n)
    elif r < 0.45:
        # long runs of the same huge sign so prefix sums overflow, k = 1
        n = rng.randint(1, 30)
        a = [rng.choice([I64_MAX, I64_MIN, I64_MAX, I64_MIN, 0, -1]) for _ in range(n)]
        k = 1
    elif r < 0.6:
        # constant arrays: all windows tie
        n = rng.randint(1, 30)
        a = [rng.choice([0, -1, 5, I64_MIN, I64_MAX])] * n
        k = 1 if abs(a[0]) > 10 else rng.randint(1, n)
    elif r < 0.7:
        # pairs that cancel, windows of even length fit
        n = rng.randint(1, 20)
        a = []
        for _ in range(n):
            x = rng.choice([I64_MAX, I64_MIN + 1, (1 << 62) + 5, -(1 << 62)])
            a += [x, -x]
        k = rng.choice([2, 2, 4, len(a)])
        k = min(k, len(a))
    elif r < 0.72:
        n = rng.choice([2000, rng.randint(500, 2000)])
        a = [rng.randint(-10 ** 9, 10 ** 9) for _ in range(n)]
        k = rng.choice([1, n, rng.randint(1, n)])
    else:
        # mostly negative windows with k > 1: floor vs truncation of the mean
        a = arr(rng, 30, -50, rng.choice([50, 3, -1]), nmin=1)
        k = rng.randint(1, len(a)) if rng.random() < 0.5 else min(len(a), rng.choice([2, 3, 4]))
    return a, k


def s04_gen_valid(rng):
    for _ in range(20):
        a, k = s04_candidate(rng)
        if s04_windows_fit(a, k):
            return [a, k]
    return [a, 1]


def s04_gen_invalid(rng):
    kind = rng.randrange(5)
    a, k = s04_gen_valid(rng)
    if kind == 0:
        return [a, rng.choice([0, 0, -1, I64_MIN])]
    if kind == 1:
        return [a, len(a) + rng.choice([1, 1, 2, 100])]
    if kind == 2:
        return [[], rng.choice([0, 1])]
    if kind == 3:
        # a window sum leaves 64 bits (another window may still be the plausible max)
        x = rng.choice([I64_MAX, I64_MAX - 1, 1 << 62, I64_MIN, I64_MIN + 1, -(1 << 62) - 1])
        pad = [rng.randint(-5, 5) for _ in range(rng.randint(0, 4))]
        b = pad + [x, x] + [x, x] * rng.randint(0, 1) + pad
        return [b, 2]
    b = [rng.randint(-9, 9) for _ in range(rng.randint(2001, 2100))]
    return [b, rng.choice([1, 2, 2001])]


@task(
    id="s04",
    params=[("a", "[int]"), ("k", "int")],
    ret="[int]",
    spec="""
Find the window of exactly k consecutive elements of a with the largest sum.

A window starting at index i (0-based) covers a[i], a[i+1], ..., a[i+k-1]; the valid
starts are 0 .. len(a) - k. Return a list of three numbers [best, start, mean]:
best is the largest window sum; start is the smallest starting index whose window sum
equals best (ties go to the earliest window); mean = floor(best / k), the window
average rounded toward negative infinity (best = -7, k = 2 gives mean -4, not -3).

Sums are exact. Individual elements may be as large as 9223372036854775807 or as small
as -9223372036854775808, so a sum of a prefix of a, or a partial sum while moving the
window, may be far outside the 64-bit range even though every window sum is inside it
(for example a = [9223372036854775807, -9223372036854775807, 9223372036854775807],
k = 2 gives [0, 0, 0]).

Valid inputs: 1 <= k <= len(a) <= 2000; for every valid start i, the window sum
a[i] + ... + a[i+k-1] lies in [-9223372036854775808, 9223372036854775807].
""",
    valid=s04_valid,
    gen_valid=s04_gen_valid,
    gen_invalid=s04_gen_invalid,
    edges_valid=[[[5], 1], [[I64_MIN], 1], [[I64_MAX, I64_MAX, I64_MAX], 1],
                 [[I64_MAX, -I64_MAX, I64_MAX], 2], [[I64_MIN, I64_MAX, I64_MIN, I64_MAX], 2],
                 [[I64_MAX, I64_MIN, I64_MAX, I64_MIN + 1], 3], [[0, 0, 0, 0], 2], [[-1, -1, -1], 3],
                 [[3, -1, 3, -1, 3], 1], [[I64_MIN, I64_MIN, I64_MIN], 1], [[-3, -4], 2],
                 [[I64_MIN, 1], 2], [[-1, -1, -1, -2], 3], [[I64_MAX, I64_MIN, I64_MAX, I64_MIN + 1], 3]],
    edges_invalid=[[[1, 2, 3], 0], [[1, 2, 3], 4], [[], 0], [[], 1], [[1, 2], -1],
                   [[I64_MAX, I64_MAX], 2], [[I64_MIN, I64_MIN, 0], 2], [[0] * 2001, 1]],
    brute=s04_brute,
)
def max_window(a, k):
    s = sum(a[:k])
    best, best_i = s, 0
    for i in range(k, len(a)):
        s += a[i] - a[i - k]
        if s > best:
            best, best_i = s, i - k + 1
    q, r = divmod(best, k)
    return [best, best_i, q]


# ---------------------------------------------------------------------------
# s05: insert a closed interval into a normalized interval list
# ---------------------------------------------------------------------------

def s05_valid(iv, ns, ne):
    if not (int_list(iv) and fits(ns) and fits(ne)):
        return False
    if len(iv) % 2 != 0 or len(iv) > 2000 or ns > ne:
        return False
    for i in range(0, len(iv), 2):
        if iv[i] > iv[i + 1]:
            return False
        if i >= 2 and not (iv[i - 1] + 1 < iv[i]):
            return False
    return True


def s05_brute(iv, ns, ne):
    items = [(iv[i], iv[i + 1]) for i in range(0, len(iv), 2)] + [(ns, ne)]
    items.sort()
    merged = []
    for s, e in items:
        if merged and s <= merged[-1][1] + 1:
            merged[-1][1] = max(merged[-1][1], e)
        else:
            merged.append([s, e])
    out = []
    for s, e in merged:
        out += [s, e]
    return out


def s05_build(rng):
    m = rng.choice([0, 1, 1, 2, 3, 4, 5, 8, rng.randint(0, 20)])
    if rng.random() < 0.02:
        m = 1000
    mode = rng.randrange(4)
    small = rng.random() < 0.6 or m > 60

    def gap():
        if small or rng.random() < 0.6:
            return rng.choice([2, 2, 3, 4])
        return rng.randint(2, 1 << 58)

    def length():
        if small or rng.random() < 0.6:
            return rng.choice([0, 0, 1, 2])
        return rng.randint(0, 1 << 58)

    ivs = []
    if mode == 0:  # starts at I64_MIN
        cur = I64_MIN + rng.choice([0, 0, 1, 2])
        for _ in range(m):
            s = cur
            e = s + length()
            ivs.append([s, e])
            cur = e + gap()
    elif mode == 1:  # ends at I64_MAX, built backwards
        cur = I64_MAX - rng.choice([0, 0, 1, 2])
        for _ in range(m):
            e = cur
            s = e - length()
            ivs.append([s, e])
            cur = s - gap()
        ivs.reverse()
    elif mode == 2:  # around zero
        cur = rng.randint(-12, 2)
        for _ in range(m):
            s = cur
            e = s + length()
            ivs.append([s, e])
            cur = e + gap()
    else:  # a few huge intervals spanning most of the range
        want = 2 * min(m, 6)
        pts = set()
        while len(pts) < want:
            pts.add(rng.randint(-(1 << 62), 1 << 62))
        pts = sorted(pts)
        ivs = [[pts[2 * i], pts[2 * i + 1]] for i in range(len(pts) // 2)]
        if ivs and rng.random() < 0.5:
            ivs[0][0] = I64_MIN
        if ivs and rng.random() < 0.5:
            ivs[-1][1] = I64_MAX
    flat = []
    for s, e in ivs:
        flat += [s, e]
    return flat


def s05_point(rng, iv):
    if iv and rng.random() < 0.6:
        v = rng.choice(iv) + rng.choice([-2, -1, -1, 0, 1, 1, 2])
        return max(I64_MIN, min(I64_MAX, v))
    return big_val(rng)


def s05_gen_valid(rng):
    for _ in range(20):
        iv = s05_build(rng)
        if s05_valid(iv, 0, 0):
            break
    else:
        iv = []
    ns, ne = s05_point(rng, iv), s05_point(rng, iv)
    if rng.random() < 0.15:
        ne = ns
    if ns > ne:
        ns, ne = ne, ns
    return [iv, ns, ne]


def s05_gen_invalid(rng):
    for _ in range(100):
        iv, ns, ne = s05_gen_valid(rng)
        kind = rng.randrange(5)
        if kind == 0 and ns != ne:
            return [iv, ne, ns]
        if kind == 1:
            # odd length: a dangling start
            return [iv + [rng.choice([I64_MAX, 0, 5])], ns, ne]
        if kind == 2 and iv:
            j = 2 * rng.randrange(len(iv) // 2)
            b = list(iv)
            if b[j] == b[j + 1]:
                if b[j + 1] > I64_MIN:
                    b[j + 1] -= 1
                else:
                    continue
            else:
                b[j], b[j + 1] = b[j + 1], b[j]
            if not s05_valid(b, ns, ne) and s05_valid(b[:j] + b[j + 2:], ns, ne):
                return [b, ns, ne]
        if kind == 3 and len(iv) >= 4:
            # touching or overlapping neighbours (each interval itself fine)
            j = 2 * rng.randrange(1, len(iv) // 2)
            b = list(iv)
            b[j] = rng.choice([b[j - 1] + 1, b[j - 1], b[j - 2]])
            if b[j] <= b[j + 1]:
                return [b, ns, ne]
        if kind == 4 and len(iv) >= 4:
            # swap two whole intervals: unsorted
            pairs = [iv[i:i + 2] for i in range(0, len(iv), 2)]
            i = rng.randrange(len(pairs) - 1)
            pairs[i], pairs[i + 1] = pairs[i + 1], pairs[i]
            b = [x for p in pairs for x in p]
            return [b, ns, ne]
    return [[1, 3, 5, 7], 4, 2]


@task(
    id="s05",
    params=[("iv", "[int]"), ("ns", "int"), ("ne", "int")],
    ret="[int]",
    spec="""
iv is a flattened list of closed integer intervals [iv[0], iv[1]], [iv[2], iv[3]], ...
(each interval [s, e] contains every integer x with s <= x <= e). The list is
normalized: intervals are in increasing order and there is at least one integer
between consecutive intervals (they neither overlap nor touch).

Insert the closed interval [ns, ne] and return the new list in the same normalized,
flattened form. The new interval merges with every existing interval that overlaps it
or touches it; two closed intervals [s1, e1] and [s2, e2] with e1 < s2 touch when
s2 == e1 + 1 (for example [1, 3] and [4, 6] become [1, 6]; [1, 3] and [5, 6] stay
apart). Merging is transitive: one new interval can absorb many. Intervals that are
not merged are returned unchanged and in order. For iv = [] the result is [ns, ne].

Endpoints may be -9223372036854775808 or 9223372036854775807; expressions such as
e + 1 or s - 1 can leave the 64-bit range there.

Valid inputs: len(iv) is even and len(iv) <= 2000; iv[2j] <= iv[2j+1] for every
interval j; consecutive intervals satisfy iv[2j+1] + 1 < iv[2j+2] (sorted, disjoint,
not touching); ns <= ne.
""",
    valid=s05_valid,
    gen_valid=s05_gen_valid,
    gen_invalid=s05_gen_invalid,
    edges_valid=[[[], 0, 0], [[], I64_MIN, I64_MAX], [[1, 3], 4, 6], [[1, 3], 5, 6], [[4, 6], 1, 3],
                 [[1, 2, 5, 6, 9, 10], 3, 8], [[1, 2, 5, 6, 9, 10], 4, 4],
                 [[I64_MIN, I64_MIN], I64_MIN + 1, I64_MIN + 1], [[I64_MAX, I64_MAX], I64_MAX - 1, I64_MAX - 1],
                 [[I64_MIN, -5, 5, I64_MAX], -4, 4], [[I64_MIN, -5, 5, I64_MAX], -3, 3],
                 [[I64_MAX - 2, I64_MAX], I64_MIN, I64_MIN], [[0, 0], I64_MAX, I64_MAX]],
    edges_invalid=[[[1, 3], 5, 4], [[1, 3, 5], 0, 0], [[3, 1], 0, 0], [[1, 3, 4, 6], 10, 10],
                   [[1, 3, 2, 6], 10, 10], [[5, 6, 1, 2], 10, 10], [[I64_MAX, I64_MIN], 0, 0],
                   [[0, 0] * 1001, 5, 5]],
    brute=s05_brute,
)
def insert_interval(iv, ns, ne):
    out = []
    n = len(iv)
    i = 0
    while i < n and iv[i + 1] + 1 < ns:
        out += [iv[i], iv[i + 1]]
        i += 2
    s, e = ns, ne
    while i < n and iv[i] <= e + 1:
        s = min(s, iv[i])
        e = max(e, iv[i + 1])
        i += 2
    out += [s, e]
    while i < n:
        out += [iv[i], iv[i + 1]]
        i += 2
    return out


# ---------------------------------------------------------------------------
# s06: ledger state machine with a balance cap and freezes
# ---------------------------------------------------------------------------

def s06_valid(n, cap, ops):
    if not (is_int(n) and fits(cap) and int_list(ops)):
        return False
    if not (1 <= n <= 16 and cap >= 0 and len(ops) % 3 == 0 and len(ops) <= 1500):
        return False
    for i in range(0, len(ops), 3):
        op, x, y = ops[i], ops[i + 1], ops[i + 2]
        if not fits(x) or not fits(y) or op not in (1, 2, 3, 4):
            return False
        if not (0 <= x < n):
            return False
        if op in (1, 2) and not (y >= 1):
            return False
        if op == 3 and not (0 <= y < n):
            return False
        if op == 4 and y != 0:
            return False
    return True


def s06_brute(n, cap, ops):
    bal = {i: 0 for i in range(n)}
    frozen = set()
    rej = 0
    triples = [tuple(ops[i:i + 3]) for i in range(0, len(ops), 3)]
    for op, x, y in triples:
        ok = True
        if op == 1:
            ok = x not in frozen and cap - bal[x] >= y
            if ok:
                bal[x] += y
        elif op == 2:
            ok = x not in frozen and bal[x] - y >= 0
            if ok:
                bal[x] -= y
        elif op == 3:
            amt = bal[x] >> 1
            ok = (x != y and not (x in frozen or y in frozen) and amt > 0
                  and cap - bal[y] >= amt)
            if ok:
                bal[x] -= amt
                bal[y] += amt
        else:
            ok = x not in frozen
            if ok:
                frozen.add(x)
        rej += 0 if ok else 1
    return [bal[i] for i in range(n)] + [rej]


def s06_amount(rng, cap):
    choices = [1, 1, 2, 3, cap, cap // 2, cap // 2 + 1, I64_MAX, I64_MAX - 1, rng.randint(1, I64_MAX),
               rng.randint(1, 20)]
    if cap < I64_MAX:
        choices.append(cap + 1)
    v = rng.choice(choices)
    return max(1, v)


def s06_gen_valid(rng):
    n = rng.choice([1, 1, 2, 2, 3, 4, 16, ival(rng, 1, 16)])
    cap = rng.choice([0, 1, 2, 10, 100, I64_MAX, I64_MAX, I64_MAX - 1, (1 << 62), rng.randint(0, I64_MAX)])
    m = rng.choice([0, 1, 2, 3, 5, 8, 12, 20, rng.randint(0, 40)])
    if rng.random() < 0.02:
        m = 500
    ops = []
    for _ in range(m):
        op = rng.choice([1, 1, 1, 2, 2, 3, 3, 4])
        x = rng.randrange(n)
        if op in (1, 2):
            y = s06_amount(rng, cap)
        elif op == 3:
            y = x if rng.random() < 0.2 else rng.randrange(n)
        else:
            y = 0
        ops += [op, x, y]
    return [n, cap, ops]


def s06_gen_invalid(rng):
    for _ in range(100):
        n, cap, ops = s06_gen_valid(rng)
        kind = rng.randrange(9)
        if kind == 0:
            return [rng.choice([0, -1]), cap, []]
        if kind == 1:
            # n too large; account indices stay in [0, 17)
            return [17, cap, ops]
        if kind == 2:
            return [n, rng.choice([-1, -2, I64_MIN, -(1 << 62)]), ops]
        if kind == 3:
            extra = rng.choice([[1], [1, 0], [2, 0]])
            return [n, cap, ops + extra]
        if kind == 4 and ops:
            j = 3 * rng.randrange(len(ops) // 3)
            b = list(ops)
            b[j] = rng.choice([0, 5, -1, 6, 100])
            return [n, cap, b]
        if kind == 5 and ops:
            j = 3 * rng.randrange(len(ops) // 3)
            b = list(ops)
            b[j + 1] = rng.choice([n, -1, n + 1, -n])
            if b[j] == 3 and not (0 <= b[j + 2] < n):
                continue
            return [n, cap, b]
        if kind == 6:
            j = [i for i in range(0, len(ops), 3) if ops[i] in (1, 2)]
            if j:
                b = list(ops)
                b[rng.choice(j) + 2] = rng.choice([0, -1, -5, I64_MIN])
                return [n, cap, b]
        if kind == 7:
            j = [i for i in range(0, len(ops), 3) if ops[i] == 3]
            if j:
                b = list(ops)
                b[rng.choice(j) + 2] = rng.choice([n, -1, n + 3])
                return [n, cap, b]
        if kind == 8:
            j = [i for i in range(0, len(ops), 3) if ops[i] == 4]
            if j:
                b = list(ops)
                b[rng.choice(j) + 2] = rng.choice([1, -1, 5])
                return [n, cap, b]
            if rng.random() < 0.3:
                return [n, cap, [1, 0, 1] * 501]
    return [0, 5, []]


@task(
    id="s06",
    params=[("n", "int"), ("cap", "int"), ("ops", "[int]")],
    ret="[int]",
    spec="""
Simulate a ledger of n accounts numbered 0 .. n-1. Every account starts with balance 0
and not frozen. ops is a flat list of triples (op, x, y) applied in order; an op is
either applied in full or rejected (a rejected op changes nothing except the count).

- op 1, deposit: add y to account x. Rejected if x is frozen or if the new balance
  would exceed cap (balance[x] + y > cap, computed exactly).
- op 2, withdraw: subtract y from account x. Rejected if x is frozen or balance[x] < y.
- op 3, transfer half: amt = floor(balance[x] / 2) is moved from account x to account y.
  Rejected if x == y, if x or y is frozen, if amt == 0, or if balance[y] + amt > cap.
- op 4, freeze: account x becomes frozen for the rest of the run (y is 0).
  Rejected if x is already frozen.

The cap may be as large as 9223372036854775807 and deposit amounts may be just as
large, so balance + y can exceed 64 bits; that case is simply a rejected deposit.

Return a list of n + 1 numbers: the final balances of accounts 0 .. n-1, followed by the
number of rejected ops.

Valid inputs: 1 <= n <= 16; cap >= 0; len(ops) is a multiple of 3 and len(ops) <= 1500;
in every triple (op, x, y): op is 1, 2, 3 or 4; 0 <= x < n; for op 1 and op 2, y >= 1;
for op 3, 0 <= y < n; for op 4, y == 0.
""",
    valid=s06_valid,
    gen_valid=s06_gen_valid,
    gen_invalid=s06_gen_invalid,
    edges_valid=[[1, 0, []], [1, 0, [1, 0, 1]], [1, I64_MAX, [1, 0, I64_MAX, 1, 0, 1, 2, 0, I64_MAX]],
                 [2, I64_MAX, [1, 0, I64_MAX, 3, 0, 1, 3, 0, 1, 3, 1, 1]],
                 [2, 10, [1, 0, 10, 1, 1, 9, 3, 0, 1, 3, 1, 0]], [2, 5, [1, 0, 1, 3, 0, 1]],
                 [2, 100, [1, 0, 50, 4, 0, 0, 4, 0, 0, 2, 0, 1, 3, 0, 1, 1, 1, 7, 3, 1, 0]],
                 [3, I64_MAX - 1, [1, 2, I64_MAX - 1, 1, 2, 1, 2, 2, I64_MAX]]],
    edges_invalid=[[0, 5, []], [17, 5, []], [1, -1, []], [1, 5, [1, 0]], [1, 5, [5, 0, 1]],
                   [2, 5, [1, 2, 1]], [2, 5, [1, -1, 1]], [1, 5, [1, 0, 0]], [1, 5, [2, 0, -3]],
                   [2, 5, [3, 0, 2]], [2, 5, [4, 0, 1]], [1, 5, [1, 0, 1] * 501]],
    brute=s06_brute,
)
def ledger(n, cap, ops):
    bal = [0] * n
    frozen = [False] * n
    rejected = 0
    for i in range(0, len(ops), 3):
        op, x, y = ops[i], ops[i + 1], ops[i + 2]
        if op == 1:
            if frozen[x] or bal[x] + y > cap:
                rejected += 1
            else:
                bal[x] += y
        elif op == 2:
            if frozen[x] or bal[x] < y:
                rejected += 1
            else:
                bal[x] -= y
        elif op == 3:
            amt = bal[x] // 2
            if x == y or frozen[x] or frozen[y] or amt == 0 or bal[y] + amt > cap:
                rejected += 1
            else:
                bal[x] -= amt
                bal[y] += amt
        else:
            if frozen[x]:
                rejected += 1
            else:
                frozen[x] = True
    return bal + [rejected]


# ---------------------------------------------------------------------------
# s07: rank query on distinct values + floor midpoint
# ---------------------------------------------------------------------------

def s07_valid(a, k):
    return (int_list(a) and is_int(k) and len(a) <= 2000 and k >= 0
            and k + 2 <= len(set(a)))


def s07_brute(a, k):
    d = sorted(set(a))
    return (d[k] + d[k + 1]) // 2


def s07_gen_valid(rng):
    r = rng.random()
    if r < 0.35:
        pool = [rng.choice(BIG + [-3, -2, 2, 3]) for _ in range(rng.randint(2, 5))]
        a = [rng.choice(pool) for _ in range(rng.randint(2, 20))]
    elif r < 0.55:
        # negative neighbours with an odd sum: floor vs truncation
        x = rng.randint(-50, 5)
        a = [x, x - rng.choice([1, 3, 5]), x, rng.randint(-60, 60)]
        a = a * rng.randint(1, 3)
    elif r < 0.6:
        a = [rng.randint(I64_MIN, I64_MAX) for _ in range(rng.randint(2, 2000))]
    else:
        a = arr(rng, 25, I64_MIN, I64_MAX, nmin=2)
    d = sorted(set(a))
    while len(d) < 2:
        a = a + [big_val(rng)]
        d = sorted(set(a))
    rng.shuffle(a)
    m = len(d)
    k = rng.choice([0, 0, m - 2, m - 2, rng.randint(0, m - 2)])
    return [a, k]


def s07_gen_invalid(rng):
    kind = rng.randrange(5)
    a, k = s07_gen_valid(rng)
    m = len(set(a))
    if kind == 0:
        return [a, rng.choice([-1, -1, -2, I64_MIN])]
    if kind == 1:
        # one past the last valid rank; duplicates make sorted(a)[k + 1] still exist
        b = a + [rng.choice(a)] * rng.randint(1, 3)
        return [b, m - 1]
    if kind == 2:
        return [a, m + rng.choice([0, 1, 5])]
    if kind == 3:
        v = big_val(rng)
        return [[v] * rng.randint(0, 6), 0]
    b = [rng.randint(-100, 100) for _ in range(rng.randint(2001, 2050))]
    return [b, 0]


@task(
    id="s07",
    params=[("a", "[int]"), ("k", "int")],
    ret="int",
    spec="""
Let d be the list of distinct values of a in increasing order (each value appears once
in d, however many times it appears in a). Return the midpoint of d[k] and d[k+1],
rounded down: floor((d[k] + d[k+1]) / 2), where the sum is computed exactly and the
division rounds toward negative infinity.

Ranks are 0-based and count distinct values only: for a = [5, 1, 5, 3], d = [1, 3, 5],
so k = 0 gives 2 and k = 1 gives 4. Rounding is downward also for negative values:
d[k] = -4, d[k+1] = -1 gives -3 (not -2). Values may be -9223372036854775808 and
9223372036854775807, so d[k] + d[k+1] may leave the 64-bit range even though the
midpoint always fits (for those two values the result is -1).

Valid inputs: len(a) <= 2000; k >= 0; k + 2 <= (number of distinct values in a).
""",
    valid=s07_valid,
    gen_valid=s07_gen_valid,
    gen_invalid=s07_gen_invalid,
    edges_valid=[[[5, 1, 5, 3], 0], [[5, 1, 5, 3], 1], [[-4, -1], 0], [[-1, -4, -1, -4], 0],
                 [[I64_MIN, I64_MAX], 0], [[I64_MAX, I64_MAX - 1], 0], [[I64_MIN, I64_MIN + 1, I64_MIN], 0],
                 [[0, -1], 0], [[3, 3, 3, 4, 4, 9], 1], [[I64_MAX, 0, I64_MAX, I64_MIN], 1]],
    edges_invalid=[[[1, 2, 3], -1], [[1, 2, 3], 2], [[1, 1, 2, 2], 1], [[5, 5, 5], 0], [[], 0],
                   [[7], 0], [[1, 2], 3], [list(range(2001)), 0]],
    brute=s07_brute,
)
def distinct_midpoint(a, k):
    s = sorted(a)
    d = []
    for v in s:
        if not d or d[-1] != v:
            d.append(v)
    x, y = d[k], d[k + 1]
    return x + (y - x) // 2


# ---------------------------------------------------------------------------
# s08: modular exponentiation with a modulus up to 2^62 and negative bases
# ---------------------------------------------------------------------------

S08_MMAX = 1 << 62


def s08_valid(base, exp, m):
    return fits(base) and fits(exp) and fits(m) and exp >= 0 and 1 <= m <= S08_MMAX


def s08_brute(base, exp, m):
    return pow(base, exp, m)


def s08_gen_valid(rng):
    base = rng.choice([I64_MIN, I64_MIN + 1, I64_MAX, -1, 0, 1, 2, -2, -3, rng.randint(I64_MIN, I64_MAX),
                       S08_MMAX - 1, -(S08_MMAX - 1), rng.randint(-10, 10)])
    exp = rng.choice([0, 0, 1, 2, 3, 63, 64, I64_MAX, I64_MAX - 1, rng.randint(0, 100), rng.randint(0, I64_MAX)])
    m = rng.choice([1, 1, 2, 3, S08_MMAX, S08_MMAX - 1, S08_MMAX - 57, (1 << 61) - 1, 1000000007,
                    (1 << 32) + 15, rng.randint(1, S08_MMAX), rng.randint(1, 50)])
    if rng.random() < 0.1:
        base = rng.choice([m, -m, m - 1, -(m - 1), m + 1 if m + 1 <= I64_MAX else m])
    return [base, exp, m]


def s08_gen_invalid(rng):
    base, exp, m = s08_gen_valid(rng)
    kind = rng.randrange(4)
    if kind == 0:
        return [base, rng.choice([-1, -1, -2, -63, I64_MIN]), m]
    if kind == 1:
        return [base, exp, rng.choice([0, 0])]
    if kind == 2:
        return [base, exp, rng.choice([-1, -2, -7, -S08_MMAX, I64_MIN, -1000000007])]
    return [base, exp, rng.choice([S08_MMAX + 1, S08_MMAX + 2, I64_MAX, (1 << 63) - 25, 1 << 62 | 1 << 61])]


@task(
    id="s08",
    params=[("base", "int"), ("exp", "int"), ("m", "int")],
    ret="int",
    spec="""
Return base raised to the power exp, reduced modulo m: the unique integer r with
0 <= r < m such that base^exp - r is a multiple of m (exact mathematics).

Rules:
- The result is never negative, also for a negative base: base = -2, exp = 1, m = 5
  gives 3. Odd powers of a negative base must be reduced the same way.
- base^0 is 1 for every base, including base = 0, so exp = 0 gives 1 mod m, which is 0
  when m = 1. Any base with m = 1 gives 0.
- base may be any 64-bit value, including -9223372036854775808, and m may be as large as
  4611686018427387904 (2^62), so a product of two residues can need up to 124 bits
  before it is reduced; the result is always exact.
- exp may be as large as 9223372036854775807.

Valid inputs: exp >= 0; 1 <= m <= 4611686018427387904.
""",
    valid=s08_valid,
    gen_valid=s08_gen_valid,
    gen_invalid=s08_gen_invalid,
    edges_valid=[[0, 0, 1], [0, 0, 7], [5, 0, 1], [-2, 1, 5], [-1, I64_MAX, 10], [I64_MIN, 1, 7],
                 [I64_MIN, 2, S08_MMAX], [I64_MAX, I64_MAX, S08_MMAX - 1], [S08_MMAX - 1, 2, S08_MMAX],
                 [-(S08_MMAX - 1), 3, S08_MMAX - 1], [2, 62, S08_MMAX], [3, I64_MAX, (1 << 61) - 1]],
    edges_invalid=[[2, -1, 5], [2, 3, 0], [2, 3, -5], [2, 3, S08_MMAX + 1], [2, 3, I64_MAX],
                   [0, I64_MIN, 7], [-3, 3, I64_MIN]],
    brute=s08_brute,
)
def mod_pow(base, exp, m):
    result = 1 % m
    b = base % m
    e = exp
    while e > 0:
        if e & 1:
            result = (result * b) % m
        b = (b * b) % m
        e >>= 1
    return result


# ---------------------------------------------------------------------------
# self-check
# ---------------------------------------------------------------------------

def _arg_fits(args, params):
    for v, (_, t) in zip(args, params):
        if t == "[int]":
            if not int_list(v) or not all(fits(x) for x in v):
                return False
        elif t == "bool":
            if type(v) is not bool:
                return False
        else:
            if not fits(v):
                return False
    return len(args) == len(params)


def _ret_fits(r, t):
    if t == "[int]":
        return int_list(r) and all(fits(x) for x in r)
    if t == "bool":
        return type(r) is bool
    return fits(r)


def self_check(draws=2000, seed=12345):
    import copy
    import random
    ok = True
    ids = [t["id"] for t in TASKS]
    assert len(ids) == len(set(ids)), "duplicate ids"
    for t in TASKS:
        rng = random.Random(seed * 100 + int(t["id"][1:]))
        assert t["spec"].count("Valid inputs:") == 1 and "\nValid inputs:" in t["spec"]
        nv = ni = 0
        mism = 0
        worst = 0.0
        badfit = 0
        valid_inputs = [t["gen_valid"](rng) for _ in range(draws)] + list(t["edges_valid"])
        invalid_inputs = [t["gen_invalid"](rng) for _ in range(draws)] + list(t["edges_invalid"])
        for i, args in enumerate(valid_inputs):
            if not _arg_fits(args, t["params"]):
                badfit += 1
                continue
            if not t["valid"](*args):
                if i >= draws:
                    print(f"  {t['id']}: hand-written valid edge fails valid(): {args!r}"[:300])
                    ok = False
                continue
            nv += i < draws
            a1 = copy.deepcopy(args)
            t0 = time.perf_counter()
            r = t["ref"](*a1)
            dt = time.perf_counter() - t0
            worst = max(worst, dt)
            b = t["brute"](*copy.deepcopy(args))
            if r != b:
                mism += 1
                if mism <= 3:
                    print(f"  {t['id']}: ref {r!r} != brute {b!r} on {args!r}"[:400])
            if not _ret_fits(r, t["ret"]):
                badfit += 1
                print(f"  {t['id']}: result does not fit: {r!r}"[:300])
        for i, args in enumerate(invalid_inputs):
            if not _arg_fits(args, t["params"]):
                badfit += 1
                print(f"  {t['id']}: invalid input does not fit types: {args!r}"[:300])
                continue
            if t["valid"](*args):
                if i >= draws:
                    print(f"  {t['id']}: hand-written invalid edge passes valid(): {args!r}"[:300])
                    ok = False
                continue
            ni += i < draws
        fv, fi = nv / draws, ni / draws
        good = fv >= 0.9 and fi >= 0.9 and mism == 0 and badfit == 0 and worst < 0.05
        ok &= good
        print(f"{t['id']} {t['name']:<20} valid {fv:6.1%}  invalid {fi:6.1%}  "
              f"ref!=brute {mism}  fit-errors {badfit}  worst ref {worst * 1000:5.1f} ms  "
              f"{'OK' if good else 'FAIL'}")
    print("ALL OK" if ok else "SELF-CHECK FAILED")
    return ok


if __name__ == "__main__":
    sys.exit(0 if self_check() else 1)
