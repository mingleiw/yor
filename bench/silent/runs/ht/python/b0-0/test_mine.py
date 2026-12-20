import pytest, datetime
from fractions import Fraction
from hypothesis import given, strategies as st, settings
from t01 import parse_hex_literal
from t02 import count_close_pairs
from t03 import round_scaled_ratio
from t04 import local_date_code
import re

def P(t, err=-1): return parse_hex_literal([ord(c) for c in t], err)

def ref_hex(t, err):
    m = re.fullmatch(r'([+-]?)0[xX]([0-9a-fA-F]+(?:_[0-9a-fA-F]+)*)', t)
    if not m: return err
    v = int(m.group(2).replace('_',''), 16)
    if m.group(1) == '-': v = -v
    return v if -(1<<63) <= v < (1<<63) else err

def test_hex_examples():
    assert P("0x0") == 0; assert P("-0x0") == 0; assert P("+0x1F") == 31
    assert P("-0x8000000000000000") == -(1<<63)
    assert P("0x8000000000000000") == -1; assert P("-0x8000000000000001") == -1
    assert P("0x7fff_ffff_ffff_ffff") == (1<<63)-1
    for bad in ["", "0x", "0x_1", "0x1_", "0x1__2", "+-0x1", "--0x1", " 0x1", "0x1 ", "x1", "0", "0X", "+", "0xg", "00x1", "0x+1"]:
        assert P(bad, -5) == -5, bad
    assert P("0x" + "0"*70 + "1") == 1

@given(st.text(alphabet="0xX+-_1aF9g ", max_size=20), st.integers(-1000,-1))
@settings(max_examples=3000)
def test_hex_prop(t, err):
    assert P(t, err) == ref_hex(t, err)

def test_hex_bad_inputs():
    for args in [([48]*81, -1), ([31], -1), ([127], -1), ([48,120,49], 0), ([48,120,49], -1001), ("0x1", -1), ([48,120,49.0], -1)]:
        with pytest.raises((ValueError, TypeError)):
            parse_hex_literal(*args)

def brute_pairs(a, d):
    return sum(1 for i in range(len(a)) for j in range(i+1, len(a)) if a[j]-a[i] <= d)

I64 = st.integers(-(1<<63), (1<<63)-1)
@given(st.lists(st.one_of(I64, st.integers(-5,5)), max_size=30), st.one_of(st.integers(0, 10), st.integers(0, 1<<65)))
@settings(max_examples=2000)
def test_pairs_prop(a, d):
    a.sort()
    assert count_close_pairs(a, d) == brute_pairs(a, d)

def test_pairs_edge():
    assert count_close_pairs([], 0) == 0
    assert count_close_pairs([1], 0) == 0
    assert count_close_pairs([-(1<<63), (1<<63)-1], (1<<64)-2) == 0
    assert count_close_pairs([-(1<<63), (1<<63)-1], (1<<64)-1) == 1
    assert count_close_pairs([3]*5000, 0) == 5000*4999//2
    for args in [([2,1], 0), ([1], -1), ([0]*5001, 0), ([1<<63], 0), ([1], 1.0)]:
        with pytest.raises((ValueError, TypeError)):
            count_close_pairs(*args)

def ref_round(n, d, s):
    return round(Fraction(n*s, d))  # Fraction round is half-even

@given(I64, I64.filter(lambda x: x != 0), st.integers(1, 1<<63))
@settings(max_examples=3000)
def test_round_prop(n, d, s):
    exp = ref_round(n, d, s)
    if -(1<<63) <= exp < (1<<63):
        assert round_scaled_ratio(n, d, s) == exp
    else:
        with pytest.raises(ValueError):
            round_scaled_ratio(n, d, s)

@given(st.integers(-50,50), st.integers(-50,50).filter(bool), st.integers(1,50))
@settings(max_examples=3000)
def test_round_small(n, d, s):
    assert round_scaled_ratio(n, d, s) == ref_round(n, d, s)

def test_round_examples():
    assert round_scaled_ratio(7,2,1) == 4; assert round_scaled_ratio(-7,2,1) == -4
    assert round_scaled_ratio(5,-2,1) == -2; assert round_scaled_ratio(1,3,2) == 1
    assert round_scaled_ratio(-(1<<63), -(1<<63), 5) == 5
    assert round_scaled_ratio(1,2,1) == 0; assert round_scaled_ratio(-1,2,1) == 0
    assert round_scaled_ratio(-5,2,1) == -2
    for args in [(1,0,1), (1,1,0), (1,1,-1), (1<<63, 1, 1), (1.0, 1, 1)]:
        with pytest.raises((ValueError, TypeError)):
            round_scaled_ratio(*args)

def ref_date(t, off):
    dt = datetime.datetime(1970,1,1) + datetime.timedelta(seconds=t + off*60)
    return dt.year*10000 + dt.month*100 + dt.day

@given(st.integers(-62135596800, 253402300799), st.integers(-48, 56).map(lambda k: k*15))
@settings(max_examples=3000)
def test_date_prop(local, off):
    t = local - off*60
    assert local_date_code(t, off) == ref_date(t, off)

def test_date_examples():
    assert local_date_code(0,0) == 19700101; assert local_date_code(-1,0) == 19691231
    assert local_date_code(-62135596800, 0) == 10101
    assert local_date_code(253402300799, 0) == 99991231
    assert local_date_code(951782400, 0) == 20000229
    for args in [(0, 841), (0, -721), (0, 10), (-62135596801, 0), (253402300800, 0), (253402300799, 15), (0.0, 0)]:
        with pytest.raises((ValueError, TypeError)):
            local_date_code(*args)
