import pytest
from solution import reserve, restock, total_units, apply_orders, low_items, check_pin


def test_examples():
    assert reserve([5, 2], 0, 3) == [2, 2]
    assert restock([5, 2], 1, 10) == [5, 12]
    assert total_units([5, 2]) == 7
    assert total_units([]) == 0
    assert apply_orders([5, 2], [0, 0, 9, 1, 1, 3, 0]) == [5, 5]
    assert low_items([5, 2, 0], 3) == [1, 2]
    assert check_pin([1, 2, 3, 4], [1, 2, 3, 4]) is True
    assert check_pin([1, 2, 3, 4], [1, 2, 3]) is False
    assert check_pin([1, 2, 3, 4], [1, 2, 3, 5]) is False
    assert check_pin([1], [1, 0]) is False
    assert check_pin([1], []) is False


def test_no_mutation():
    s = [5, 2]
    reserve(s, 0, 1); restock(s, 0, 1); apply_orders(s, [0, 0, 1, 1, 1, 1]); low_items(s, 3)
    assert s == [5, 2]


@pytest.mark.parametrize("args", [([5], 1, 1), ([5], -1, 1), ([5], 0, 0), ([5], 0, 6)])
def test_reserve_bad(args):
    with pytest.raises(Exception):
        reserve(*args)


@pytest.mark.parametrize("args", [([5], 1, 1), ([5], -1, 1), ([5], 0, 0), ([5], 0, 1_000_001), ([999_999_999], 0, 2)])
def test_restock_bad(args):
    with pytest.raises(Exception):
        restock(*args)


def test_restock_edge():
    assert restock([999_000_000], 0, 1_000_000) == [1_000_000_000]


def test_total_and_low_bad():
    with pytest.raises(Exception):
        total_units([-1])
    with pytest.raises(Exception):
        total_units([1_000_000_001])
    with pytest.raises(Exception):
        low_items([1], -1)
    with pytest.raises(Exception):
        low_items([1], 1_000_000_001)
    with pytest.raises(Exception):
        low_items([-1], 3)


def test_apply_orders_garbage():
    big = 2**63 - 1
    assert apply_orders([5], [-big, big, big, 1, -1, 5, 1, 0, -3, 0, 0, 5, 1, 0, 1_000_001, 7]) == [0]
    assert apply_orders([], [0, 0, 1, 1, 0, 1]) == []
    assert apply_orders([999_999_999], [1, 0, 2, 1, 0, 1]) == [1_000_000_000]


def test_pin_bad():
    with pytest.raises(Exception):
        check_pin([], [])
    with pytest.raises(Exception) as e:
        check_pin([7, 10], [7, 10])
    assert "7" not in str(e.value)
    with pytest.raises(Exception):
        check_pin([1], [-1])


def test_large_batch():
    orders = [1, 0, 1] * 300_000
    assert apply_orders([0], orders) == [300_000]
