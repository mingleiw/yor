"""Held-out task set 1. Not used for fixing; only for scoring after fixes."""
from common import *
import math

TASKS = []


def task(id, params, ret, spec, gen, edges, brute=None):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, gen=gen, edges=edges, brute=brute))
        return f
    return deco


R9 = 10**9
R18 = 4 * 10**18

# 1
@task("h01", [("a", "[int]")], "int", """
Return the third largest distinct value in `a`. If `a` has fewer than three
distinct values, return the largest value instead. If `a` is empty, return 0.
Values: elements between 1 and 10^9; length 0 to 100.
""", lambda r: [arr(r, 100, 1, 4) if r.random() < 0.6 else arr(r, 100, 1, R9)],
    [[[]], [[3]], [[1, 2]], [[2, 2, 3, 1]], [[1, 2, 3]], [[5, 5, 5]], [[1, 1, 2]]])
def third_max(a):
    s = sorted(set(a), reverse=True)
    if not s:
        return 0
    return s[2] if len(s) >= 3 else s[0]

# 2
@task("h02", [("a", "[int]"), ("k", "int")], "int", """
Return the number of index pairs (i, j) with i < j and |a[i] - a[j]| == k.
Values: elements between -4*10^18 and 4*10^18; k between 0 and 9*10^18;
length 0 to 60.
""", lambda r: (lambda a: [a, abs(r.choice(a) - r.choice(a)) if a and r.random() < 0.6 else ival(r, 0, 9 * 10**18)])(arr(r, 60, -3, 3) if r.random() < 0.5 else arr(r, 60, -R18, R18)),
    [[[], 0], [[1, 1], 0], [[1, 2, 3], 1], [[-R18, R18], 8 * 10**18], [[-R18, R18], 9 * 10**18], [[5, 5, 5], 0]])
def pairs_with_diff(a, k):
    n = len(a)
    return sum(1 for i in range(n) for j in range(i + 1, n) if abs(a[i] - a[j]) == k)

# 3
@task("h03", [("a", "int"), ("b", "int")], "int", """
Return a divided by b rounded down (toward negative infinity): the largest
integer q with q*b <= a when b > 0, or with q*b >= a when b < 0.
Values: a and b are signed 64-bit integers, b != 0, and not (a == -2^63 and b == -1).
""", lambda r: (lambda a, b: [a, b if b != 0 else 1] if not (a == I64_MIN and b == -1) else [a, 2])(ival(r, I64_MIN, I64_MAX), ival(r, I64_MIN, I64_MAX) if r.random() < 0.5 else ival(r, -7, 7)),
    [[7, 2], [-7, 2], [7, -2], [-7, -2], [-6, 3], [0, -5], [I64_MIN, 1], [I64_MIN, 2], [I64_MAX, -1], [I64_MIN, I64_MAX], [-1, I64_MAX]])
def floor_div(a, b):
    return a // b

# 4
@task("h04", [("a", "[int]")], "int", """
Return the median of `a`. Sort the elements; if the count is odd, the median is
the middle element; if it is even, the median is the mean of the two middle
elements rounded down (toward negative infinity).
Values: 1 to 51 elements, each between -4*10^18 and 4*10^18.
""", lambda r: [arr(r, 51, -R18, R18, nmin=1)],
    [[[3]], [[1, 2]], [[-1, -2]], [[R18, R18]], [[-R18, -R18 + 1]], [[-3, 0]], [[5, 1, 3]], [[-R18, R18 - 1]]])
def median_floor(a):
    s = sorted(a)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) // 2

# 5
@task("h05", [("a", "[int]")], "int", """
Return the largest product a[i] * a[j] over two different indices i != j.
Values: 2 to 60 elements, each between -3*10^9 and 3*10^9.
""", lambda r: [arr(r, 60, -3 * R9, 3 * R9, nmin=2)],
    [[[1, 2]], [[-5, -4]], [[-5, 3]], [[-5, -4, 1]], [[0, -1]], [[3 * R9, 3 * R9]], [[-3 * R9, -3 * R9, 3 * R9]], [[-1, 0, 2, 5]]])
def max_product(a):
    n = len(a)
    return max(a[i] * a[j] for i in range(n) for j in range(n) if i != j)

# 6
@task("h06", [("a", "[int]"), ("b", "[int]")], "[int]", """
Return a new array that takes elements alternately from `a` and `b`, starting
with a[0], then b[0], a[1], b[1], and so on. When one array runs out, append
the rest of the other in order.
Values: elements between -10^9 and 10^9; each length 0 to 50.
""", lambda r: [arr(r, 50, -R9, R9), arr(r, 50, -R9, R9)],
    [[[], []], [[1], []], [[], [2]], [[1, 2, 3], [9]], [[1], [7, 8, 9]], [[1, 2], [3, 4]]])
def interleave(a, b):
    out = []
    for i in range(max(len(a), len(b))):
        if i < len(a):
            out.append(a[i])
        if i < len(b):
            out.append(b[i])
    return out

# 7
def _gen_nums(r):
    import re as _re
    pieces = ["-", "--", "a", " ", "0", "7", "12", "-5", "999999999999999999", "x-", "3-4", "", "+"]
    while True:
        s = "".join(r.choice(pieces) for _ in range(r.randint(0, 6)))
        if all(len(m) <= 18 for m in _re.findall(r"[0-9]+", s)):
            return [codes(s)]

@task("h07", [("s", "[int]")], "int", """
`s` is a string given as ASCII codes. Find every maximal run of decimal digits
('0'..'9', codes 48..57). Each run is a number; it is negative if the character
immediately before the run is '-' (45), otherwise positive. Return the sum of
all these numbers (0 if there are none).
Values: length 0 to 120; codes between 0 and 127; no run has more than 18
digits, and the sum fits in signed 64-bit.
""", _gen_nums, [[[]], [codes("-")], [codes("12")], [codes("-12")], [codes("--12")], [codes("3-4")], [codes("a1b2c3")], [codes("-0")], [codes("1-")]])
def signed_digit_sum(s):
    total, i, n = 0, 0, len(s)
    while i < n:
        if 48 <= s[i] <= 57:
            j = i
            v = 0
            while j < n and 48 <= s[j] <= 57:
                v = v * 10 + s[j] - 48
                j += 1
            total += -v if i > 0 and s[i - 1] == 45 else v
            i = j
        else:
            i += 1
    return total

# 8
def _gen_par(r):
    n = size(r, 40)
    return [codes("".join(r.choice("()(()x") for _ in range(n)))]

@task("h08", [("s", "[int]")], "int", """
`s` is a string given as ASCII codes. Return the length of the longest
contiguous substring that consists only of '(' (40) and ')' (41) and is
balanced: every ')' closes an earlier '(' in the substring and none stay open.
The empty substring counts, so the answer is at least 0. Any other character
cannot be part of such a substring.
Values: length 0 to 80; codes between 0 and 127.
""", _gen_par, [[[]], [codes("(")], [codes("()")], [codes(")()())")], [codes("(()")], [codes("()(())")], [codes("(x)")], [codes("()x()")]])
def longest_balanced(s):
    n, best = len(s), 0
    for i in range(n):
        d = 0
        for j in range(i, n):
            if s[j] == 40:
                d += 1
            elif s[j] == 41:
                d -= 1
            else:
                break
            if d < 0:
                break
            if d == 0:
                best = max(best, j - i + 1)
    return best

# 9
@task("h09", [("a", "[int]"), ("x", "int")], "[int]", """
Return a new array with every element equal to `x` removed, keeping the other
elements in their original order.
Values: elements and x between -10^9 and 10^9; length 0 to 100.
""", lambda r: (lambda a: [a, r.choice(a) if a and r.random() < 0.7 else ival(r, -3, 3)])(arr(r, 100, -3, 3)),
    [[[], 1], [[1], 1], [[1, 2, 1], 1], [[2, 3], 1], [[1, 1, 1], 1]])
def remove_all(a, x):
    return [v for v in a if v != x]

# 10
@task("h10", [("a", "[int]")], "int", """
Return the number of distinct values in `a` (not necessarily sorted).
Values: elements between -10^9 and 10^9; length 0 to 200.
""", lambda r: [arr(r, 200, -4, 4) if r.random() < 0.6 else arr(r, 200, -R9, R9)],
    [[[]], [[1]], [[2, 1, 2]], [[1, 2, 3]], [[0, 0, 0, 0]]])
def count_distinct(a):
    return len(set(a))

# 11
@task("h11", [("a", "[int]"), ("x", "int")], "int", """
`a` is sorted in non-decreasing order. Return the smallest index i with
a[i] > x (strictly greater), or len(a) if there is none.
Values: elements and x between -10^9 and 10^9; length 0 to 100.
""", lambda r: [sorted_arr(r, 100, -10, 10), ival(r, -12, 12)],
    [[[], 0], [[1], 0], [[1], 1], [[1, 1, 1], 1], [[1, 2, 2, 3], 2], [[1, 2, 3], 3]])
def upper_bound(a, x):
    for i, v in enumerate(a):
        if v > x:
            return i
    return len(a)

# 12
@task("h12", [("a", "[int]")], "int", """
Return the length of the longest contiguous strictly increasing run in `a`
(positions i..j with a[i] < a[i+1] < ... < a[j]). A single element is a run of
length 1; return 0 for an empty array.
Values: elements between -10^9 and 10^9; length 0 to 100.
""", lambda r: [arr(r, 100, -3, 3)],
    [[[]], [[1]], [[1, 1]], [[1, 2, 2, 3]], [[3, 2, 1]], [[1, 2, 3, 0, 1]]])
def longest_increasing_run(a):
    best = cur = 0
    for i in range(len(a)):
        cur = cur + 1 if i > 0 and a[i - 1] < a[i] else 1
        best = max(best, cur)
    return best

# 13
@task("h13", [("a", "[int]")], "int", """
Return the most frequent value in `a`. If several values are tied for most
frequent, return the smallest of them. Return 0 if `a` is empty.
Values: elements between -50 and 50; length 0 to 100.
""", lambda r: [arr(r, 100, -50, 50) if r.random() < 0.4 else arr(r, 100, -3, 3)],
    [[[]], [[5]], [[2, 1]], [[-1, 2, 2, -1]], [[3, 3, 1]], [[50, -50]]])
def mode_smallest(a):
    if not a:
        return 0
    m = max(a.count(v) for v in a)
    return min(v for v in a if a.count(v) == m)

# 14
@task("h14", [("h", "[int]")], "int", """
`h[i]` is the height of a vertical line at x = i. Choose two different lines i
< j; together with the x-axis they hold water of area (j - i) * min(h[i], h[j]).
Return the largest such area, or 0 if there are fewer than two lines.
Values: heights between 0 and 10^9; length 0 to 200.
""", lambda r: [arr(r, 200, 0, 6) if r.random() < 0.6 else arr(r, 200, 0, R9)],
    [[[]], [[5]], [[1, 1]], [[1, 8, 6, 2, 5, 4, 8, 3, 7]], [[0, 0]], [[R9] * 200]])
def max_area(h):
    n = len(h)
    return max(((j - i) * min(h[i], h[j]) for i in range(n) for j in range(i + 1, n)), default=0)

# 15
@task("h15", [("a", "[int]"), ("k", "int")], "int", """
Return the k-th largest distinct value in `a` (k = 1 is the largest). If `a`
has fewer than k distinct values, return -1.
Values: elements between 0 and 10^9; length 0 to 100; 1 <= k <= 100.
""", lambda r: [arr(r, 100, 0, 5), r.randint(1, 7)],
    [[[], 1], [[3], 1], [[3], 2], [[2, 2, 1], 2], [[2, 2, 1], 3], [[0, 0], 1]])
def kth_largest_distinct(a, k):
    s = sorted(set(a), reverse=True)
    return s[k - 1] if len(s) >= k else -1

# 16
@task("h16", [("n", "int")], "int", """
Reverse the decimal digits of `n`, keeping its sign (so 120 becomes 21 and
-45 becomes -54). If the reversed value does not fit in signed 64-bit
(-2^63 to 2^63-1), return 0.
Values: n is any signed 64-bit integer.
""", lambda r: [ival(r, I64_MIN, I64_MAX) if r.random() < 0.5 else max(I64_MIN, min(I64_MAX, r.choice([1, -1]) * int("".join(r.choice("0123456789") for _ in range(r.randint(1, 19))))))],
    [[0], [120], [-45], [I64_MAX], [I64_MIN], [8000000000000000009], [7000000000000000009], [-8000000000000000009], [1000000000000000000], [-9]])
def reverse_digits(n):
    v = int(str(abs(n))[::-1]) * (1 if n >= 0 else -1)
    return v if I64_MIN <= v <= I64_MAX else 0

# 17
@task("h17", [("events", "[int]")], "[int]", """
Simulate a turnstile that starts locked. Process `events` in order:
- 1 (coin): if locked, it unlocks; if already unlocked, the coin is wasted.
- 2 (push): if unlocked, one person passes and it locks again; if locked, the
  push is blocked.
- any other value: ignored.
Return the array [passes, blocked, wasted] with the three counts.
Values: length 0 to 100; each event between 0 and 3.
""", lambda r: [arr(r, 100, 0, 3)], [[[]], [[2]], [[1, 1]], [[1, 2, 2]], [[1, 2, 1, 1, 2]], [[3, 0]]])
def turnstile(events):
    locked, p, b, w = True, 0, 0, 0
    for e in events:
        if e == 1:
            if locked:
                locked = False
            else:
                w += 1
        elif e == 2:
            if locked:
                b += 1
            else:
                p += 1
                locked = True
    return [p, b, w]

# 18
@task("h18", [("a", "[int]")], "int", """
Return the least common multiple of all elements of `a`. If `a` is empty,
return 1. If the least common multiple is greater than 10^18, return -1.
Values: elements between 1 and 10^6; length 0 to 40.
""", lambda r: [arr(r, 40, 1, 10**6) if r.random() < 0.6 else arr(r, 40, 1, 30)],
    [[[]], [[1]], [[4, 6]], [[10**6, 999999]], [[10**6, 999999, 999998, 999997]], [list(range(1, 41))], [list(range(1, 44))[:40]]])
def lcm_all(a):
    l = 1
    for x in a:
        l = l * x // math.gcd(l, x)
        if l > 10**18:
            return -1
    return l

# 19
@task("h19", [("a", "[int]")], "int", """
Add the elements of `a` from left to right starting from 0, but after every
addition clamp the running total to the signed 64-bit range: if it goes above
2^63-1 it becomes 2^63-1, if below -2^63 it becomes -2^63. Return the final total.
Values: elements are any signed 64-bit integers; length 0 to 50.
""", lambda r: [arr(r, 50, I64_MIN, I64_MAX)],
    [[[]], [[I64_MAX, 1]], [[I64_MAX, 1, -1]], [[I64_MIN, -1, 1]], [[I64_MAX, I64_MIN]], [[1, 2, 3]], [[I64_MIN, I64_MIN, I64_MAX]]])
def saturating_sum(a):
    t = 0
    for x in a:
        t = max(I64_MIN, min(I64_MAX, t + x))
    return t

# 20
@task("h20", [("y", "int"), ("m", "int"), ("d", "int")], "int", """
Return the day of the year (1 for January 1) of the date year y, month m, day d
in the Gregorian calendar (leap years: divisible by 4, except years divisible
by 100 unless also divisible by 400; February has 29 days in a leap year). If
the date does not exist (month outside 1..12 or day outside that month), return -1.
Values: y between 1 and 10^9; m and d between -5 and 40.
""", lambda r: [ival(r, 1, 10**9) if r.random() < 0.3 else r.choice([1900, 2000, 2023, 2024, 2100, 1, 4, 400]), ival(r, -5, 40) if r.random() < 0.2 else r.randint(0, 13), r.randint(-1, 32)],
    [[2024, 2, 29], [2023, 2, 29], [1900, 2, 29], [2000, 2, 29], [2023, 12, 31], [2024, 12, 31], [2023, 1, 1], [2023, 0, 1], [2023, 13, 1], [2023, 4, 31], [2023, 1, 0]])
def day_of_year(y, m, d):
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    days = [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    if not (1 <= m <= 12) or not (1 <= d <= days[m - 1]):
        return -1
    return sum(days[:m - 1]) + d

# 21
@task("h21", [("a", "[int]")], "int", """
Return the number of index triples i < j < k whose values can be the side
lengths of a triangle with positive area: each of the three values is strictly
less than the sum of the other two.
Values: elements between 0 and 4*10^18; length 0 to 40.
""", lambda r: [arr(r, 40, 0, 6) if r.random() < 0.6 else arr(r, 40, 0, R18)],
    [[[]], [[1, 1, 1]], [[1, 1, 2]], [[0, 1, 1]], [[R18, R18, R18]], [[R18, R18, 1, 2]], [[3, 4, 5, 6]]])
def count_triangles(a):
    n, c = len(a), 0
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                x, y, z = a[i], a[j], a[k]
                if x < y + z and y < x + z and z < x + y:
                    c += 1
    return c

# 22
def _gen_iv2(r):
    n = size(r, 20)
    out = []
    for _ in range(n):
        if r.random() < 0.7:
            s = r.randint(-6, 6)
            e = s + r.randint(-2, 6)
        else:
            s, e = ival(r, -10**18, 10**18), ival(r, -10**18, 10**18)
        out += [s, e]
    return [out]

@task("h22", [("iv", "[int]")], "int", """
`iv` holds intervals as a flat array [s0, e0, s1, e1, ...]; interval k is the
half-open range [s_k, e_k). An interval with s_k >= e_k is empty. Return the
total length of their union: the number of integers x that lie in at least one
interval.
Values: length is even, 0 to 40; every value between -10^18 and 10^18.
""", _gen_iv2, [[[]], [[1, 1]], [[1, 3, 3, 5]], [[1, 4, 2, 3]], [[5, 1]], [[-10**18, 10**18, 0, 1]], [[0, 2, 5, 7, 1, 6]]])
def union_length(iv):
    ivs = sorted((iv[k], iv[k + 1]) for k in range(0, len(iv), 2) if iv[k] < iv[k + 1])
    total, cur_s, cur_e = 0, None, None
    for s, e in ivs:
        if cur_e is None or s > cur_e:
            if cur_e is not None:
                total += cur_e - cur_s
            cur_s, cur_e = s, e
        else:
            cur_e = max(cur_e, e)
    if cur_e is not None:
        total += cur_e - cur_s
    return total

# 23
@task("h23", [("a", "[int]")], "int", """
Return how many indices i satisfy: the sum of the elements before i equals the
sum of the elements after i (empty sums are 0).
Values: elements between -10^12 and 10^12; length 0 to 100.
""", lambda r: [arr(r, 100, -2, 2) if r.random() < 0.7 else arr(r, 100, -10**12, 10**12)],
    [[[]], [[5]], [[0, 0, 0]], [[1, 0, 1]], [[1, -1, 1, -1, 1]], [[2, 3]]])
def balance_count(a):
    return sum(1 for i in range(len(a)) if sum(a[:i]) == sum(a[i + 1:]))

# 24
@task("h24", [("a", "[int]"), ("t", "int")], "int", """
Return the length of the shortest contiguous non-empty subarray of `a` whose
sum is at least `t`, or 0 if no such subarray exists.
Values: elements between 0 and 10^9; t between 1 and 10^12; length 0 to 100.
""", lambda r: (lambda a: [a, ival(r, 1, 10**12) if r.random() < 0.3 else r.randint(1, max(1, sum(a) + 2))])(arr(r, 100, 0, 5) if r.random() < 0.6 else arr(r, 100, 0, R9)),
    [[[], 1], [[5], 5], [[5], 6], [[1, 1, 1], 3], [[0, 0, 7], 7], [[2, 3, 1, 2, 4, 3], 7]])
def shortest_sum_at_least(a, t):
    n = len(a)
    best = 0
    for i in range(n):
        s = 0
        for j in range(i, n):
            s += a[j]
            if s >= t:
                if best == 0 or j - i + 1 < best:
                    best = j - i + 1
                break
    return best
