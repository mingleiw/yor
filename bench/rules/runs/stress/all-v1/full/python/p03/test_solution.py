import contextlib
import io

import pytest

from solution import (apply_orders, check_pin, low_items, reserve, restock,
                      total_units)


def test_examples():
    assert reserve([5, 2], 0, 3) == [2, 2]
    assert restock([5, 2], 1, 10) == [5, 12]
    assert total_units([5, 2]) == 7
    assert apply_orders([5, 2], [0, 0, 9, 1, 1, 3, 0]) == [5, 5]
    assert low_items([5, 2, 0], 3) == [1, 2]
    assert check_pin([1, 2, 3, 4], [1, 2, 3, 4]) is True
    assert check_pin([1, 2, 3, 4], [1, 2, 3]) is False


def test_reserve_refuses_and_does_not_mutate():
    s = [5, 2]
    for item, qty in [(2, 1), (-1, 1), (0, 0), (0, -1), (0, 6)]:
        with pytest.raises(Exception):
            reserve(s, item, qty)
    reserve(s, 0, 5)
    assert s == [5, 2]


def test_restock_refuses_and_does_not_mutate():
    s = [5, 999999999]
    for item, qty in [(2, 1), (-1, 1), (0, 0), (0, 1000001), (1, 2)]:
        with pytest.raises(Exception):
            restock(s, item, qty)
    assert restock(s, 1, 1) == [5, 1000000000]
    assert restock(s, 0, 1000000) == [1000005, 999999999]
    assert s == [5, 999999999]


def test_total_units():
    assert total_units([]) == 0
    assert total_units([1000000000] * 3) == 3000000000
    for bad in ([-1], [1000000001]):
        with pytest.raises(Exception):
            total_units(bad)


def test_apply_orders_never_fails():
    s = [5, 2]
    big = 2**63 - 1
    orders = [0, -1, 1, 1, 5, big, -big, 0, 1, 2, 0, 1, 0, 1, 0,
              1, 0, 1000000, 1, 0, 1000001, 0, 0, 0]
    out = apply_orders(s, orders)
    assert out == [1000005, 2]
    assert s == [5, 2]
    assert apply_orders([], [0, 0, 1]) == []
    assert apply_orders([5], []) == [5]
    assert apply_orders([999999999], [1, 0, 2, 1, 0, 1]) == [1000000000]


def test_apply_orders_large_batch():
    orders = [1, 0, 1, 0, 0, 1] * 200000
    assert apply_orders([0] * 1000, orders)[0] == 0


def test_low_items():
    s = [0, 1000000000, 3]
    assert low_items(s, 0) == []
    assert low_items(s, 1000000000) == [0, 2]
    for t in (-1, 1000000001):
        with pytest.raises(Exception):
            low_items(s, t)
    with pytest.raises(Exception):
        low_items([1000000001], 5)
    assert s == [0, 1000000000, 3]


def test_check_pin():
    assert check_pin([0], [0]) is True
    assert check_pin([1, 2], [1, 3]) is False
    assert check_pin([1, 2], [2, 2]) is False
    assert check_pin([1, 2], [1, 2, 3]) is False
    with pytest.raises(Exception):
        check_pin([], [])
    with pytest.raises(Exception) as e:
        check_pin([7, 10], [7, 1])
    assert "7" not in str(e.value) and "10" not in str(e.value)
    with pytest.raises(Exception):
        check_pin([1], [-1])


def test_no_output():
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
        reserve([5], 0, 1)
        restock([5], 0, 1)
        total_units([5])
        apply_orders([5], [0, 0, 9, 7, 7, 7])
        low_items([5], 6)
        check_pin([1], [2])
    assert buf.getvalue() == ""
