import math
from collections import Counter
from fractions import Fraction
from hypothesis import given, settings, strategies as st
from t05 import capped_stock_value
from t06 import merge_cap_two
from t07 import percentile_permille
from t08 import digits_floor_mod

I64 = st.integers(-2**63, 2**63 - 1)

def test_examples():
    assert merge_cap_two([1, 1, 4, 0, 0, 0], 3, [1, 4, 9]) == [1, 1, 4, 4, 9]
    assert merge_cap_two([], 0, []) == []
    assert percentile_permille([10, 20], 500) == 15
    assert percentile_permille([3, 1, 2], 250) == 1
    assert percentile_permille([-3, -2], 500) == -3
    assert percentile_permille([4], 1000) == 4
    assert percentile_permille([-2**63, 2**63-1], 500) == -1
    assert digits_floor_mod([7], 10, True, 3) == 2
    assert digits_floor_mod([1, 0, 1], 2, False, 4) == 1
    assert digits_floor_mod([15, 15], 16, True, 256) == 1
    assert digits_floor_mod([], 10, True, 5) == 0
    assert digits_floor_mod([5], 10, True, 1) == 0
    assert capped_stock_value([1], 5, []) == 0
    assert capped_stock_value([2], 5, [1, 0, 2**63 - 1, 2, 0, 2**63 - 1]) == 10
    assert capped_stock_value([2, 3], 5, [1, 0, 4, 1, 1, 3, 3, 0, 1, 2, 0, 1]) == 2*1 + 3*5

@settings(max_examples=400)
@given(st.lists(I64, max_size=30), st.lists(I64, max_size=30))
def test_merge(xa, xb):
    xa.sort(); xb.sort()
    a = xa + [0] * len(xb)
    c = Counter(xa + xb)
    exp = sorted(v for v, k in c.items() for _ in range(min(k, 2)))
    assert merge_cap_two(a, len(xa), xb) == exp

@settings(max_examples=400)
@given(st.lists(I64, min_size=1, max_size=30), st.integers(0, 1000))
def test_pct(xs, q):
    s = sorted(xs); n = len(s)
    pos = Fraction(q * (n - 1), 1000)
    i = math.floor(pos); f = pos - i
    exp = s[i] if f == 0 else math.floor(s[i] + (s[i+1] - s[i]) * f)
    r = percentile_permille(xs, q)
    assert r == exp and -2**63 <= r < 2**63

@settings(max_examples=400)
@given(st.integers(2, 36).flatmap(lambda b: st.tuples(st.just(b), st.lists(st.integers(0, b - 1), max_size=60))),
       st.booleans(), st.one_of(st.integers(1, 1000), st.integers(2**62, 2**63 - 1)))
def test_mod(bd, neg, m):
    base, d = bd
    v = 0
    for x in d: v = v * base + x
    w = -v if neg else v
    assert digits_floor_mod(d, base, neg, m) == w % m

@settings(max_examples=400)
@given(st.integers(1, 4).flatmap(lambda k: st.tuples(
    st.lists(st.integers(0, 10**9), min_size=k, max_size=k), st.integers(1, 20),
    st.lists(st.tuples(st.integers(1, 3), st.integers(0, k - 1), st.integers(0, 30), st.integers(0, k-1)), max_size=40))))
def test_stock(args):
    prices, cap, raw = args
    k = len(prices)
    ops = []
    stock = [0] * k
    for code, x, y, z in raw:
        if code == 3:
            if k == 1: continue
            y = z if z != x else (x + 1) % k
            mv = min(stock[x], cap - stock[y]); stock[x] -= mv; stock[y] += mv
        elif code == 1:
            stock[x] = min(cap, stock[x] + y)
        else:
            if stock[x] >= y: stock[x] -= y
        ops += [code, x, y]
    assert capped_stock_value(prices, cap, ops) == sum(s * p for s, p in zip(stock, prices))
