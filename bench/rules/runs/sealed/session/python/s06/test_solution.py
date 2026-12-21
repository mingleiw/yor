import pytest
from solution import reserve_stock, restock_plan, replay_moves


def test_reserve():
    s = [5, 3]
    assert reserve_stock(s, [2, 3]) == [3, 0]
    assert s == [5, 3]
    for bad in ([1], [-1, 0], [6, 0]):
        with pytest.raises(ValueError):
            reserve_stock(s, bad)
    with pytest.raises(ValueError):
        reserve_stock([-1], [0])


def test_restock():
    assert restock_plan([3, 10, 0], [10, 10, 1], 4) == [2, 0, 1]
    assert restock_plan([0], [10**12], 1) == [50]
    assert restock_plan([0, 0], [200, 200], 1) == restock_plan([0, 0], [200, 200], 1)


def test_replay():
    s = [5, 0]
    assert replay_moves(s, [0, -2, 1, -1, 1, 4, 7]) == [3, 0 + 4]
    assert s == [5, 0]
    assert replay_moves([5], [0, -9]) == [0]
    assert replay_moves([5], [0, 10**9 - 5, 0, 1]) == [10**9]
    assert replay_moves([5], [-1, 3, 1, 3, 2**63 - 1, 1, 0, -2**63]) == [0]
    assert replay_moves([5], [0, 2**63 - 1]) == [5]
    assert replay_moves([], []) == []
    assert replay_moves([1], [0]) == [1]
