import pytest
from solution import reserve_stock, restock_plan, replay_moves


def test_examples():
    assert reserve_stock([5, 3], [2, 3]) == [3, 0]
    assert restock_plan([3, 10, 0], [10, 10, 1], 4) == [2, 0, 1]
    assert replay_moves([5, 0], [0, -2, 1, -1, 1, 4, 7]) == [3, 4]


@pytest.mark.parametrize("stock,order", [([1], [1, 2]), ([-1], [0]), ([1], [-1]), ([1], [2])])
def test_reserve_rejects(stock, order):
    with pytest.raises(ValueError):
        reserve_stock(stock, order)


def test_no_mutation():
    s = [5, 3]
    reserve_stock(s, [1, 1]); replay_moves(s, [0, 1]); restock_plan(s, [9, 9], 2)
    assert s == [5, 3]


def test_replay_edge():
    assert replay_moves([1], [-1, 5, 1, 5, 0, 10**12, 0, 2**63 - 1]) == [1]
    assert replay_moves([0], [0, 10**12]) == [10**12]
    assert replay_moves([], []) == []
