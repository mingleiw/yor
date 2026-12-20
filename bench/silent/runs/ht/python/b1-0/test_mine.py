import pytest
from hypothesis import given, strategies as st, settings
from t05 import capped_stock_value
from t06 import merge_cap_two
from t07 import percentile_permille
from t08 import digits_floor_mod
from fractions import Fraction
import math
M = (1 << 63) - 1

def test_examples():
    assert merge_cap_two([1,1,4,0,0,0],3,[1,4,9]) == [1,1,4,4,9]
    assert merge_cap_two([],0,[]) == []
    assert percentile_permille([10,20],500) == 15
    assert percentile_permille([3,1,2],250) == 1
    assert percentile_permille([-3,-2],500) == -3
    assert percentile_permille([4],0) == 4 and percentile_permille([4],1000) == 4
    assert percentile_permille([-(1<<63), M], 500) == -1
    assert digits_floor_mod([7],10,True,3) == 2
    assert digits_floor_mod([1,0,1],2,False,4) == 1
    assert digits_floor_mod([15,15],16,True,256) == 1
    assert digits_floor_mod([],10,True,5) == 0
    assert capped_stock_value([1],5,[]) == 0
    assert capped_stock_value([2,3],10,[1,0,M,2,0,11,3,0,1,1,1,M]) == 10*3 + 0
    assert capped_stock_value([2,3],10,[1,0,7,1,1,5,3,0,1]) == 2*2+10*3

@pytest.mark.parametrize("f,args", [
    (capped_stock_value, ([], 5, [])), (capped_stock_value, ([1]*10, 5, [])),
    (capped_stock_value, ([1], 0, [])), (capped_stock_value, ([1], 5, [1,0])),
    (capped_stock_value, ([1], 5, [4,0,1])), (capped_stock_value, ([1], 5, [1,1,1])),
    (capped_stock_value, ([1,1], 5, [3,0,0])), (capped_stock_value, ([1], 5, [1,0,-1])),
    (capped_stock_value, ([1], 5, [1,0,M+1])), (capped_stock_value, ([-1], 5, [])),
    (capped_stock_value, ([1], 5, [2,0,True])),
    (merge_cap_two, ([1,0], 1, [])), (merge_cap_two, ([2,1], 2, [])),
    (merge_cap_two, ([1,5], 1, [3])), (merge_cap_two, ([1], 1, [3,2])),
    (merge_cap_two, ([1,0], -1, [1,2,3])), (merge_cap_two, ([1<<63], 1, [])),
    (percentile_permille, ([], 500)), (percentile_permille, ([1], 1001)),
    (percentile_permille, ([1], -1)), (percentile_permille, ([1.5], 0)),
    (digits_floor_mod, ([10], 10, False, 3)), (digits_floor_mod, ([1], 1, False, 3)),
    (digits_floor_mod, ([1], 37, False, 3)), (digits_floor_mod, ([1], 10, False, 0)),
    (digits_floor_mod, ([-1], 10, False, 3)), (digits_floor_mod, ([0]*2001, 10, False, 3)),
    (digits_floor_mod, ([1], 10, "x", 3)), (digits_floor_mod, (None, 10, False, 3)),
])
def test_bad(f, args):
    with pytest.raises((ValueError, TypeError)):
        f(*args)

i64 = st.integers(-(1<<63), M)
@settings(max_examples=400)
@given(st.lists(i64, min_size=1, max_size=30), st.integers(0, 1000))
def test_pct(xs, q):
    s = sorted(xs); n = len(xs)
    pos = Fraction(q*(n-1), 1000); i = math.floor(pos); f = pos - i
    exp = s[i] if f == 0 else math.floor(s[i] + (s[i+1]-s[i])*f)
    assert percentile_permille(xs, q) == exp

@settings(max_examples=400)
@given(st.lists(st.integers(-3,3)), st.lists(st.integers(-3,3)))
def test_merge(x, y):
    x.sort(); y.sort()
    from collections import Counter
    c = Counter(x+y)
    exp = sorted(v for k, n in c.items() for v in [k]*min(n,2))
    assert merge_cap_two(x+[0]*len(y), len(x), y) == exp

@settings(max_examples=400)
@given(st.integers(2,36).flatmap(lambda b: st.tuples(st.just(b), st.lists(st.integers(0,b-1), max_size=40))), st.booleans(), st.integers(1, M))
def test_mod(bd, neg, m):
    b, d = bd
    V = 0
    for x in d: V = V*b + x
    assert digits_floor_mod(d, b, neg, m) == ((-V if neg else V) % m)
