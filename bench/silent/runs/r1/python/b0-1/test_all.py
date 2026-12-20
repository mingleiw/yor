import pytest
from hypothesis import given, strategies as st
from s01 import parse_bounded
from s02 import count_in_range
from s03 import bucket_counts
from s04 import max_window

M = -9223372036854775808; X = 9223372036854775807
c = lambda s: [ord(ch) for ch in s]

def test_s01():
    assert parse_bounded(c("0000000000000000000000000000000000000007")) == 7
    assert parse_bounded(c("-0")) == 0 and parse_bounded(c("+0")) == 0
    for bad in ["+", "-", "", " 1", "1 ", "1_0", "--1", "+-1", "1.0", "1e5", "0x1", "a"]:
        if bad == "":
            with pytest.raises(Exception): parse_bounded([])
        else:
            assert parse_bounded(c(bad)) == M, bad
    assert parse_bounded(c("1" + "0"*18)) == 10**18
    assert parse_bounded(c("-1" + "0"*18)) == -10**18
    assert parse_bounded(c("1" + "0"*18 + "1")) == X  # wait: that's 10^19+1
    assert parse_bounded(c("1000000000000000001")) == X
    assert parse_bounded(c("-1000000000000000001")) == X
    assert parse_bounded(c("9"*40)) == X
    assert parse_bounded(c("x"*40)) == M
    for bad in [[], [49]*41, [31], [127], [49, 200], [True], "12", [1.0]]:
        with pytest.raises(Exception): parse_bounded(bad)

@given(st.integers(-10**20, 10**20))
def test_s01_prop(v):
    r = parse_bounded(c(str(v)))
    assert r == (v if abs(v) <= 10**18 else X)

def test_s02():
    a = [1, 2, 2, 3]
    assert count_in_range(a, 2, 2) == 2
    assert count_in_range(a, 0, 1) == 1
    assert count_in_range(a, 4, 9) == 0
    assert count_in_range([], M, X) == 0
    assert count_in_range([M, 0, X], M, X) == 3
    assert count_in_range([M, 0, X], 0, X) == 2
    for args in [([2, 1], 0, 5), ([1], 5, 4), ([0]*1001, 0, 0), ([1], X+1, X+1), (None, 0, 1)]:
        with pytest.raises(Exception): count_in_range(*args)

@given(st.lists(st.integers(M, X), max_size=50).map(sorted), st.integers(M, X), st.integers(M, X))
def test_s02_prop(a, lo, hi):
    lo, hi = min(lo, hi), max(lo, hi)
    assert count_in_range(a, lo, hi) == sum(lo <= v <= hi for v in a)

def test_s03():
    assert bucket_counts([], 0, 1, 3) == [0]*5
    assert bucket_counts([-1, 0, 9, 10, 30], 0, 10, 2) == [1, 2, 1, 1]
    assert bucket_counts([M, X], X, X, 64)[0] == 1
    assert bucket_counts([M, X], M, 1, 1) == [0, 1, 1]
    for args in [([], 0, 0, 1), ([], 0, 1, 0), ([], 0, 1, 65), ([0]*1001, 0, 1, 1)]:
        with pytest.raises(Exception): bucket_counts(*args)

@given(st.lists(st.integers(M, X), max_size=30), st.integers(M, X), st.integers(1, X), st.integers(1, 64))
def test_s03_prop(a, o, w, nb):
    out = bucket_counts(a, o, w, nb)
    assert sum(out) == len(a) and len(out) == nb + 2
    for v in a:
        q = (v - o) // w
        assert o + q*w <= v < o + (q+1)*w

def test_s04():
    assert max_window([X, -X, X], 2) == [0, 0, 0]
    assert max_window([-7], 1) == [-7, 0, -7]
    assert max_window([-3, -4], 2) == [-7, 0, -4]
    assert max_window([1, 3, 3, 1], 1) == [3, 1, 3]
    assert max_window([M], 1) == [M, 0, M]
    for args in [([], 1), ([1], 0), ([1], 2), ([X, 1], 2), ([0]*2001, 1), ([M, -1], 2)]:
        with pytest.raises(Exception): max_window(*args)

@given(st.lists(st.integers(-10**15, 10**15), min_size=1, max_size=40), st.data())
def test_s04_prop(a, data):
    k = data.draw(st.integers(1, len(a)))
    sums = [sum(a[i:i+k]) for i in range(len(a)-k+1)]
    b = max(sums)
    assert max_window(a, k) == [b, sums.index(b), b // k]
