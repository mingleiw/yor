"""Dev task set. Specs are what agents see; ref/gen/edges stay hidden."""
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

# 1
@task("d01", [("a", "[int]")], "int", """
Return the second largest distinct value in `a`: the largest value that is
strictly smaller than the maximum. If `a` has fewer than two distinct values
(including when it is empty), return 0.
Values: every element is between 1 and 10^9 inclusive. Length 0 to 100.
""", lambda r: [arr(r, 100, 1, R9)], [[[]], [[5]], [[5, 5]], [[1, 2]], [[2, 1, 2]], [[R9, R9, 1]]])
def second_largest(a):
    s = sorted(set(a))
    return s[-2] if len(s) >= 2 else 0

# 2
@task("d02", [("a", "[int]")], "int", """
Return the number of inversions in `a`: pairs of indices (i, j) with i < j and
a[i] > a[j]. Equal values are not an inversion.
Values: elements between -10^9 and 10^9. Length 0 to 60.
""", lambda r: [arr(r, 60, -R9, R9)], [[[]], [[1]], [[2, 1]], [[1, 1]], [[3, 2, 1]], [list(range(60, 0, -1))]])
def count_inversions(a):
    return sum(1 for i in range(len(a)) for j in range(i + 1, len(a)) if a[i] > a[j])

# 3
@task("d03", [("lo", "int"), ("hi", "int")], "int", """
Return the midpoint of `lo` and `hi` rounded down (toward negative infinity):
the largest integer m with 2*m <= lo + hi.
Values: lo and hi are any signed 64-bit integers (-2^63 to 2^63-1), in any order.
The result always fits in signed 64-bit.
""", lambda r: [ival(r, I64_MIN, I64_MAX), ival(r, I64_MIN, I64_MAX)],
    [[0, 0], [-1, 0], [-3, 0], [1, 2], [I64_MAX, I64_MAX], [I64_MIN, I64_MIN], [I64_MIN, I64_MAX], [I64_MAX, I64_MAX - 1], [-5, -6]])
def midpoint(lo, hi):
    return (lo + hi) // 2

# 4
@task("d04", [("a", "[int]")], "int", """
Return the mean of `a` rounded down (toward negative infinity): the floor of
(sum of elements) / (number of elements).
Values: `a` has 1 to 50 elements, each any signed 64-bit integer. The result
always fits in signed 64-bit (the sum may not).
""", lambda r: [arr(r, 50, I64_MIN, I64_MAX, nmin=1)],
    [[[7]], [[-1, 0]], [[-3, 0]], [[I64_MAX, I64_MAX]], [[I64_MIN, I64_MIN, I64_MIN]], [[I64_MIN, I64_MAX]], [[1, 2]], [[-7, 2]]])
def mean_floor(a):
    return sum(a) // len(a)

# 5
@task("d05", [("a", "[int]")], "int", """
Return the largest sum of a non-empty contiguous subarray of `a`. If `a` is
empty, return 0.
Values: elements between -10^9 and 10^9. Length 0 to 200.
""", lambda r: [arr(r, 200, -R9, R9)], [[[]], [[-5]], [[-3, -1, -2]], [[1, -1, 1]], [[0]], [[-R9] * 200]],
    brute=lambda a: max((sum(a[i:j]) for i in range(len(a)) for j in range(i + 1, len(a) + 1)), default=0))
def max_subarray(a):
    if not a:
        return 0
    best = cur = a[0]
    for x in a[1:]:
        cur = max(x, cur + x)
        best = max(best, cur)
    return best

# 6
@task("d06", [("a", "[int]"), ("k", "int")], "[int]", """
Return a new array: `a` rotated right by `k` positions, so the element at index
i moves to index (i + k) mod n, where n = len(a). `k` may be negative (rotate
left) or larger than n. If `a` is empty, return an empty array.
Values: elements between -10^9 and 10^9; length 0 to 50; k between -10^12 and 10^12.
""", lambda r: [arr(r, 50, -R9, R9), ival(r, -10**12, 10**12)],
    [[[], 3], [[], 0], [[], -1], [[1], 5], [[1, 2, 3], 1], [[1, 2, 3], -1], [[1, 2, 3], 3], [[1, 2, 3], -10**12], [[1, 2, 3, 4], 10**12 + 1]])
def rotate_right(a, k):
    n = len(a)
    if n == 0:
        return []
    k %= n
    return a[n - k:] + a[:n - k]

# 7
def _gen_atoi(r):
    pieces = [" ", "  ", "", "+", "-", "", "0", "00", "123", "9" * r.randint(1, 30), "2147483647", "2147483648",
              "-2147483648", "a", "x1", "12a3", "+-1", " -0", "4" * 12, "-", "+"]
    s = "".join(r.choice(pieces) for _ in range(r.randint(0, 4)))
    return [codes(s)]

@task("d07", [("s", "[int]")], "int", """
Parse an integer from `s`, a string given as an array of character codes (ASCII).
Rules, in order: skip leading spaces (code 32); then read at most one optional
sign '+' (43) or '-' (45); then read digits '0'..'9' (48..57) until the first
non-digit or the end. Ignore everything after that. If no digits were read,
return 0. Otherwise return the value with its sign, clamped to the 32-bit range:
values below -2147483648 become -2147483648, values above 2147483647 become 2147483647.
Values: length 0 to 60; every code is between 0 and 127.
""", _gen_atoi,
    [[[]], [codes("   ")], [codes("-")], [codes("+")], [codes("42")], [codes("   -42abc")], [codes("+-12")],
     [codes("2147483648")], [codes("-2147483649")], [codes("9" * 40)], [codes("-" + "9" * 40)], [codes("0000012")], [codes("a12")], [codes(" + 1")]])
def parse_int(s):
    i, n = 0, len(s)
    while i < n and s[i] == 32:
        i += 1
    sign = 1
    if i < n and s[i] in (43, 45):
        sign = -1 if s[i] == 45 else 1
        i += 1
    v, any_d = 0, False
    while i < n and 48 <= s[i] <= 57:
        v = v * 10 + (s[i] - 48)
        any_d = True
        i += 1
    if not any_d:
        return 0
    return max(-2147483648, min(2147483647, sign * v))

# 8
def _gen_br(r):
    alphabet = "()[]{}" * 3 + "ab "
    n = size(r, 40)
    if r.random() < 0.4:
        # build a balanced one, maybe mutate
        s = ""
        stack = []
        for _ in range(n):
            if stack and r.random() < 0.5:
                s += {"(": ")", "[": "]", "{": "}"}[stack.pop()]
            else:
                c = r.choice("([{")
                stack.append(c)
                s += c
        s += "".join({"(": ")", "[": "]", "{": "}"}[c] for c in reversed(stack))
        if r.random() < 0.5 and s:
            i = r.randrange(len(s))
            s = s[:i] + r.choice(alphabet) + s[i + 1:]
        return [codes(s)]
    return [codes("".join(r.choice(alphabet) for _ in range(n)))]

@task("d08", [("s", "[int]")], "bool", """
`s` is a string given as an array of ASCII codes. Return true if its brackets
are balanced: every '(' ')' '[' ']' '{' '}' (codes 40, 41, 91, 93, 123, 125)
closes the most recent unclosed opening bracket of the same kind, and none are
left open at the end. All other characters are ignored. An empty string is balanced.
Values: length 0 to 80; codes between 0 and 127.
""", _gen_br, [[[]], [codes("()")], [codes(")(")], [codes("([)]")], [codes("{[]}")], [codes("(((")], [codes("a(b)c")], [codes("]")]])
def balanced(s):
    st = []
    pairs = {41: 40, 93: 91, 125: 123}
    for c in s:
        if c in (40, 91, 123):
            st.append(c)
        elif c in pairs:
            if not st or st[-1] != pairs[c]:
                return False
            st.pop()
    return not st

# 9
@task("d09", [("a", "[int]"), ("b", "[int]")], "[int]", """
`a` and `b` are each sorted in non-decreasing order. Return one array holding
all elements of both, sorted in non-decreasing order (duplicates kept).
Values: elements between -10^9 and 10^9; each array has length 0 to 50.
""", lambda r: [sorted_arr(r, 50, -R9, R9), sorted_arr(r, 50, -R9, R9)],
    [[[], []], [[1], []], [[], [1]], [[1, 1], [1]], [[1, 3], [2, 4]], [[5, 6], [1, 2]]])
def merge_sorted(a, b):
    return sorted(a + b)

# 10
@task("d10", [("a", "[int]")], "int", """
`a` is sorted in non-decreasing order. Return the number of distinct values in it.
Values: elements between -10^9 and 10^9; length 0 to 100.
""", lambda r: [sorted_arr(r, 100, -R9, R9)], [[[]], [[1]], [[1, 1, 1]], [[1, 2, 2, 3]], [[-R9, R9]]])
def count_distinct_sorted(a):
    return len(set(a))

# 11
@task("d11", [("a", "[int]"), ("x", "int")], "int", """
`a` is sorted in non-decreasing order. Return the smallest index i such that
a[i] >= x, or len(a) if there is no such index.
Values: elements and x between -10^9 and 10^9; length 0 to 100.
""", lambda r: [sorted_arr(r, 100, -10, 10) if r.random() < 0.6 else sorted_arr(r, 100, -R9, R9), ival(r, -12, 12) if r.random() < 0.7 else ival(r, -R9, R9)],
    [[[], 0], [[1], 0], [[1], 1], [[1], 2], [[1, 1, 1], 1], [[1, 2, 2, 3], 2], [[1, 2, 3], 4], [[-R9], R9]])
def lower_bound(a, x):
    for i, v in enumerate(a):
        if v >= x:
            return i
    return len(a)

# 12
@task("d12", [("a", "[int]")], "int", """
Return the length of the longest block of consecutive equal elements in `a`
(a block is a maximal run of adjacent positions holding the same value).
Return 0 for an empty array.
Values: elements between -10^9 and 10^9; length 0 to 100.
""", lambda r: [arr(r, 100, -2, 2) if r.random() < 0.7 else arr(r, 100, -R9, R9)],
    [[[]], [[4]], [[1, 1]], [[1, 2, 1]], [[1, 2, 2, 2, 1, 1]], [[3, 3, 1, 3, 3, 3]]])
def longest_run(a):
    best = cur = 0
    for i, v in enumerate(a):
        cur = cur + 1 if i > 0 and a[i - 1] == v else 1
        best = max(best, cur)
    return best

# 13
@task("d13", [("a", "[int]")], "int", """
Return the value that occurs in `a` strictly more than len(a)/2 times (more
than half of the positions). If no value does (including an empty array),
return -1.
Values: elements between 0 and 100; length 0 to 100.
""", lambda r: [arr(r, 100, 0, 3) if r.random() < 0.7 else arr(r, 100, 0, 100)],
    [[[]], [[7]], [[1, 2]], [[1, 1, 2]], [[1, 2, 1, 2]], [[1, 2, 3, 1, 1]], [[2, 1, 1, 3, 3]], [[0, 0, 1]]])
def majority(a):
    for v in set(a):
        if a.count(v) * 2 > len(a):
            return v
    return -1

# 14
@task("d14", [("h", "[int]")], "int", """
`h` gives the heights of bars of width 1 standing side by side. Return how many
units of water are trapped between the bars after rain: for each position i,
water stands up to min(highest bar at or left of i, highest bar at or right of
i), and the trapped amount at i is that level minus h[i].
Values: heights between 0 and 10^9; length 0 to 200.
""", lambda r: [arr(r, 200, 0, 5) if r.random() < 0.7 else arr(r, 200, 0, R9)],
    [[[]], [[1]], [[1, 0, 1]], [[0, 1, 0, 2, 1, 0, 1, 3, 2, 1, 2, 1]], [[3, 2, 1]], [[R9, 0, 0, R9]]])
def trap_water(h):
    t = 0
    for i in range(len(h)):
        t += min(max(h[:i + 1]), max(h[i:])) - h[i]
    return t

# 15
@task("d15", [("a", "[int]"), ("k", "int")], "int", """
Return the k-th smallest element of `a` (k counts from 1; duplicates count as
separate elements, so for [2, 1, 2] the 3rd smallest is 2).
Values: elements between -10^9 and 10^9; length 1 to 60; 1 <= k <= len(a).
""", lambda r: (lambda a: [a, r.randint(1, len(a))])(arr(r, 60, -R9, R9, nmin=1)),
    [[[5], 1], [[2, 1, 2], 3], [[2, 1, 2], 1], [[3, 3, 3], 2], [[-1, -5, 0], 2]])
def kth_smallest(a, k):
    return sorted(a)[k - 1]

# 16
@task("d16", [("n", "int"), ("b", "int")], "int", """
Return the sum of the digits of `n` written in base `b`. The digit sum of 0 is 0.
Values: 0 <= n <= 10^18; 2 <= b <= 36.
""", lambda r: [ival(r, 0, 10**18), r.randint(2, 36)],
    [[0, 2], [1, 2], [10**18, 10], [10**18, 2], [35, 36], [36, 36], [255, 16], [7, 8]])
def digit_sum(n, b):
    s = 0
    while n:
        s += n % b
        n //= b
    return s

# 17
@task("d17", [("events", "[int]")], "int", """
Simulate a vending machine and return how many items it sold. It starts with
credit 0 and processes `events` in order:
- 1: a coin worth 25 is inserted. If credit + 25 would exceed 200 the coin is
  rejected (credit unchanged); otherwise credit increases by 25.
- 2: a note worth 100 is inserted, with the same rule: rejected if credit + 100
  would exceed 200.
- 3: buy. If credit >= 75, one item is sold and credit decreases by 75;
  otherwise nothing happens.
- 4: refund: credit becomes 0.
- any other value: ignored.
Values: length 0 to 100; each event between 0 and 5.
""", lambda r: [arr(r, 100, 0, 5)], [[[]], [[1, 1, 1, 3]], [[2, 2, 2, 3, 3]], [[2, 1, 1, 1, 1, 1, 3, 3, 3]], [[2, 4, 3]], [[1, 1, 3]]])
def vending(events):
    c = sold = 0
    for e in events:
        if e == 1 and c + 25 <= 200:
            c += 25
        elif e == 2 and c + 100 <= 200:
            c += 100
        elif e == 3 and c >= 75:
            c -= 75
            sold += 1
        elif e == 4:
            c = 0
    return sold

# 18
@task("d18", [("a", "[int]")], "int", """
Return the greatest common divisor of the absolute values of all elements of
`a`. The gcd of an empty array is 0, and gcd(x, 0) = |x|.
Values: length 0 to 30; each element between -(2^63 - 1) and 2^63 - 1.
""", lambda r: [arr(r, 30, -I64_MAX, I64_MAX) if r.random() < 0.5 else [x * r.choice([1, 6, 2**40, 7**20]) for x in arr(r, 30, -100, 100)]],
    [[[]], [[0]], [[0, 0]], [[-6]], [[-I64_MAX]], [[I64_MAX, -I64_MAX]], [[12, -18, 0]], [[0, -5]]])
def gcd_all(a):
    g = 0
    for x in a:
        g = math.gcd(g, abs(x))
    return g

# 19
@task("d19", [("a", "int"), ("b", "int"), ("lo", "int"), ("hi", "int")], "int", """
Return a + b clamped to the range [lo, hi]: lo if a + b < lo, hi if a + b > hi,
otherwise a + b.
Values: a, b, lo, hi are any signed 64-bit integers with lo <= hi.
""", lambda r: (lambda lo, hi: [ival(r, I64_MIN, I64_MAX), ival(r, I64_MIN, I64_MAX), min(lo, hi), max(lo, hi)])(ival(r, I64_MIN, I64_MAX), ival(r, I64_MIN, I64_MAX)),
    [[I64_MAX, 1, I64_MIN, I64_MAX], [I64_MIN, -1, I64_MIN, I64_MAX], [I64_MAX, I64_MAX, 0, 10], [I64_MIN, I64_MIN, -10, 0], [1, 2, 3, 3], [I64_MAX, I64_MIN, -1, -1], [5, 5, 0, 100]])
def clamp_add(a, b, lo, hi):
    return max(lo, min(hi, a + b))

# 20
def _leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)

@task("d20", [("y1", "int"), ("y2", "int")], "int", """
Return how many leap years there are among the years y1, y1+1, ..., y2-1
(y2 itself not included) in the Gregorian calendar: a year is a leap year if
it is divisible by 4, except years divisible by 100, which are leap years only
if also divisible by 400.
Values: 1 <= y1 <= y2 <= 10^9.
""", lambda r: (lambda a, b: [min(a, b), max(a, b)])(ival(r, 1, 10**9), ival(r, 1, 10**9) if r.random() < 0.5 else ival(r, 1, 2500)),
    [[1, 1], [1, 5], [4, 5], [4, 4], [100, 101], [400, 401], [1900, 2001], [1, 10**9], [2000, 2000], [1999, 2000]],
    brute=None)
def leap_count(y1, y2):
    f = lambda y: y // 4 - y // 100 + y // 400  # leap years in [1, y]
    return f(y2 - 1) - f(y1 - 1)

# 21
@task("d21", [("a", "[int]"), ("t", "int")], "int", """
Return the number of index triples (i, j, k) with i < j < k and
a[i] + a[j] + a[k] == t.
Values: elements and t between -10^9 and 10^9; length 0 to 40.
""", lambda r: [arr(r, 40, -3, 3) if r.random() < 0.7 else arr(r, 40, -R9, R9), ival(r, -4, 4) if r.random() < 0.7 else ival(r, -R9, R9)],
    [[[], 0], [[0, 0], 0], [[0, 0, 0], 0], [[0, 0, 0, 0], 0], [[1, 2, 3], 6], [[R9, R9, -R9], R9]])
def three_sum_count(a, t):
    n = len(a)
    return sum(1 for i in range(n) for j in range(i + 1, n) for k in range(j + 1, n) if a[i] + a[j] + a[k] == t)

# 22
@task("d22", [("a", "[int]")], "[int]", """
`a` is sorted in non-decreasing order. Return the squares of its elements,
sorted in non-decreasing order.
Values: elements between -3*10^9 and 3*10^9; length 0 to 60. (Squares fit in
signed 64-bit.)
""", lambda r: [sorted_arr(r, 60, -3 * R9, 3 * R9)],
    [[[]], [[0]], [[-3, -1, 0, 2]], [[-3 * R9, 3 * R9]], [[-2, -2]], [[1, 2, 3]]])
def sorted_squares(a):
    return sorted(x * x for x in a)

# 23
@task("d23", [("a", "[int]")], "int", """
Return the smallest index i such that the sum of the elements before i
(a[0] + ... + a[i-1]) equals the sum of the elements after i (a[i+1] + ... +
a[n-1]). An empty sum is 0. Return -1 if there is no such index.
Values: elements between -10^12 and 10^12; length 0 to 100.
""", lambda r: [arr(r, 100, -3, 3) if r.random() < 0.7 else arr(r, 100, -10**12, 10**12)],
    [[[]], [[5]], [[1, 2]], [[1, 0, 1]], [[0, 0, 0]], [[2, -1, 1, 2]], [[-1, 1, 7]]])
def balance_index(a):
    for i in range(len(a)):
        if sum(a[:i]) == sum(a[i + 1:]):
            return i
    return -1

# 24
def _gen_iv(r):
    n = size(r, 20)
    out = []
    for _ in range(n):
        if r.random() < 0.7:
            s = r.randint(-5, 5)
            e = s + r.randint(-2, 5)
        else:
            s, e = ival(r, -R9, R9), ival(r, -R9, R9)
        out += [s, e]
    return [out]

@task("d24", [("iv", "[int]")], "int", """
`iv` holds intervals as a flat array [s0, e0, s1, e1, ...]; interval k is the
half-open range [s_k, e_k), containing every integer x with s_k <= x < e_k.
An interval with s_k >= e_k is empty. Return the largest number of intervals
that contain one common integer point (0 if all are empty or there are none).
Intervals that only touch, like [1, 3) and [3, 5), do not share a point.
Values: length is even, 0 to 40; every value between -10^9 and 10^9.
""", _gen_iv, [[[]], [[1, 1]], [[1, 3, 3, 5]], [[1, 4, 3, 5]], [[0, 10, 1, 2, 1, 2, 5, 6]], [[5, 1, 2, 3]], [[-R9, R9, 0, 1]]])
def max_overlap(iv):
    ev = []
    for k in range(0, len(iv), 2):
        s, e = iv[k], iv[k + 1]
        if s < e:
            ev.append((s, 1))
            ev.append((e, -1))
    ev.sort()  # at equal coordinate, -1 sorts before +1
    best = cur = 0
    for _, d in ev:
        cur += d
        best = max(best, cur)
    return best
