"""Shared helpers for task definitions: value generators and integer math."""
import random

I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def floordiv(a, b):
    return a // b  # Python floors


def ival(rng, lo, hi):
    """Integer in [lo, hi], biased toward small values and the ends."""
    r = rng.random()
    if r < 0.15:
        return lo
    if r < 0.30:
        return hi
    if r < 0.40:
        return rng.choice([lo + 1, hi - 1]) if hi - lo >= 2 else lo
    if r < 0.70:
        s = max(lo, -6), min(hi, 6)
        if s[0] <= s[1]:
            return rng.randint(*s)
    return rng.randint(lo, hi)


def size(rng, nmax):
    r = rng.random()
    if r < 0.1:
        return 0
    if r < 0.2:
        return 1
    if r < 0.7:
        return rng.randint(2, min(8, nmax)) if nmax >= 2 else nmax
    return rng.randint(0, nmax)


def arr(rng, nmax, lo, hi, nmin=0):
    n = max(nmin, size(rng, nmax))
    mode = rng.random()
    if mode < 0.2:
        v = ival(rng, lo, hi)
        return [v] * n
    if mode < 0.4:
        small = [ival(rng, lo, hi) for _ in range(3)]
        return [rng.choice(small) for _ in range(n)]
    return [ival(rng, lo, hi) for _ in range(n)]


def sorted_arr(rng, nmax, lo, hi, nmin=0):
    return sorted(arr(rng, nmax, lo, hi, nmin))


def codes(s):
    return [ord(c) for c in s]
