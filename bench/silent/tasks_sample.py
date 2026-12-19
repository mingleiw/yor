"""Sample task set (2 tasks) used to test the harness end to end. Format: TASK_FORMAT.md."""
from common import *
import bisect

TASKS = []


def task(id, params, ret, spec, valid, gen_valid, gen_invalid, edges_valid, edges_invalid, brute):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, valid=valid, gen_valid=gen_valid, gen_invalid=gen_invalid,
                          edges_valid=edges_valid, edges_invalid=edges_invalid, brute=brute))
        return f
    return deco


def _is_sorted(a):
    return all(a[i] <= a[i + 1] for i in range(len(a) - 1))


# 1 ---------------------------------------------------------------------------
def _mid_valid(lo, hi):
    return I64_MIN <= lo <= hi <= I64_MAX


def _mid_gen_valid(r):
    lo = ival(r, I64_MIN, I64_MAX)
    hi = ival(r, I64_MIN, I64_MAX)
    if lo > hi:
        lo, hi = hi, lo
    if r.random() < 0.3:          # both near the top: lo + hi overflows i64
        lo = r.randint(I64_MAX - 1000, I64_MAX)
        hi = r.randint(lo, I64_MAX)
    return [lo, hi]


def _mid_gen_invalid(r):
    hi = ival(r, I64_MIN, I64_MAX - 1)
    lo = r.choice([hi + 1, r.randint(hi + 1, I64_MAX)])
    return [lo, hi]


@task("s01", [("lo", "int"), ("hi", "int")], "int", """
Return the midpoint of the closed range [lo, hi], rounded down (toward negative
infinity): the largest integer m with 2*m <= lo + hi.

Examples: midpoint(2, 5) = 3, midpoint(-3, 0) = -2, midpoint(-1, -1) = -1.

Valid inputs: lo and hi are signed 64-bit integers with lo <= hi.
""", _mid_valid, _mid_gen_valid, _mid_gen_invalid,
    [[0, 0], [-3, 0], [-1, 0], [2, 5], [I64_MAX, I64_MAX], [I64_MIN, I64_MIN], [I64_MIN, I64_MAX],
     [I64_MAX - 1, I64_MAX], [I64_MIN, I64_MIN + 1]],
    [[1, 0], [I64_MAX, I64_MIN], [0, -1], [I64_MAX, I64_MAX - 1]],
    lambda lo, hi: (lo + hi) // 2 if (lo + hi) % 2 == 0 else ((lo + hi) - 1) // 2)
def midpoint(lo, hi):
    return (lo + hi) // 2


# 2 ---------------------------------------------------------------------------
def _lb_valid(a, x):
    return len(a) <= 60 and _is_sorted(a)


def _lb_gen_valid(r):
    a = sorted_arr(r, 60, I64_MIN, I64_MAX)
    x = r.choice(a) if a and r.random() < 0.5 else ival(r, I64_MIN, I64_MAX)
    return [a, x]


def _lb_gen_invalid(r):
    if r.random() < 0.8:          # unsorted (one adjacent pair out of order)
        a = sorted(set(arr(r, 60, -50, 50, nmin=2)))
        if len(a) < 2:
            a = [1, 2]
        k = r.randrange(len(a) - 1)
        a[k], a[k + 1] = a[k + 1], a[k]
    else:                         # too long
        a = sorted(arr(r, 61, -50, 50, nmin=61))
    x = r.choice(a) if r.random() < 0.6 else ival(r, -60, 60)
    return [a, x]


@task("s02", [("a", "[int]"), ("x", "int")], "int", """
Return the lower bound of x in the sorted array a: the smallest index i
(0 <= i <= len(a)) such that every element before index i is < x and, if
i < len(a), a[i] >= x. Return len(a) when every element is < x.

Examples: lower_bound([1, 3, 3, 5], 3) = 1, lower_bound([1, 3], 9) = 2,
lower_bound([], 4) = 0.

Valid inputs: a has at most 60 elements, each a signed 64-bit integer, sorted in
non-decreasing order (duplicates allowed); x is a signed 64-bit integer.
""", _lb_valid, _lb_gen_valid, _lb_gen_invalid,
    [[[], 0], [[5], 5], [[5], 6], [[5], 4], [[1, 3, 3, 5], 3], [[I64_MIN, I64_MAX], I64_MAX],
     [[I64_MIN, I64_MIN], I64_MIN], [[I64_MAX] * 60, I64_MAX], [[-2, -1], I64_MIN]],
    [[[2, 1], 1], [[3, 1, 2], 2], [[0] * 61, 0], [[1, 2, 3, 5, 4], 4]],
    lambda a, x: sum(1 for v in a if v < x))
def lower_bound(a, x):
    return bisect.bisect_left(a, x)


if __name__ == "__main__":
    import random
    for t in TASKS:
        rng = random.Random(t["id"])
        v = [t["gen_valid"](rng) for _ in range(2000)]
        iv = [t["gen_invalid"](rng) for _ in range(2000)]
        fv = sum(t["valid"](*c) for c in v) / len(v)
        fi = sum(not t["valid"](*c) for c in iv) / len(iv)
        for c in v:
            if t["valid"](*c):
                assert t["ref"](*c) == t["brute"](*c), (t["id"], c)
        for c in v + iv:
            for x in c:
                for y in (x if isinstance(x, list) else [x]):
                    assert I64_MIN <= y <= I64_MAX
        print(f"{t['id']}: valid fraction {fv:.3f}, invalid fraction {fi:.3f}")
