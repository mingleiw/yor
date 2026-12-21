import pytest
from solution import tokens_equal, parse_hex, check_request

def codes(s): return [ord(c) for c in s]

def test_examples():
    assert tokens_equal([1, 2], [1, 2]) is True
    assert tokens_equal([1, 2], [1]) is False
    assert parse_hex(codes("0aFF")) == [10, 255]
    assert parse_hex(codes("abc")) == []
    assert parse_hex([]) == []
    assert check_request([10, 255], codes("0aff")) == 1
    assert check_request([10, 255], codes("0afe")) == 0
    assert check_request([10, 255], codes("zz")) == -1

def test_lengths_and_edges():
    assert tokens_equal([1, 2], [1, 2, 0]) is False
    assert tokens_equal([0], []) is False
    assert check_request([10], []) == 0
    assert parse_hex([2**63 - 1, -2**63]) == []
    assert check_request([1], [2**63 - 1, 48]) == -1
    assert parse_hex(codes("gg")) == []

def test_loud_failures_without_secret_leak():
    with pytest.raises(ValueError):
        tokens_equal([], [1])
    with pytest.raises(ValueError) as e:
        tokens_equal([200, 256], [1])
    assert "200" not in str(e.value) and "256" not in str(e.value)
    with pytest.raises(ValueError):
        tokens_equal([1], [-1])
    with pytest.raises(ValueError):
        tokens_equal([1], [300])
