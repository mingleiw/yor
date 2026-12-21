import pytest

from solution import reserve_stock, restock_plan, replay_moves


def test_reserve_stock():
    stock = [5, 3]
    assert reserve_stock(stock, [2, 3]) == [3, 0]
    assert stock == [5, 3]
    with pytest.raises(ValueError):
        reserve_stock([1], [2])
    with pytest.raises(ValueError):
        reserve_stock([1, 2], [1])
    with pytest.raises(ValueError):
        reserve_stock([1], [-1])


def test_restock_plan_targets_twice_min_level():
    assert restock_plan([3, 10, 0], [10, 10, 1], 4) == [5, 0, 1]
    assert restock_plan([12], [10], 4) == [0]
    assert restock_plan([9], [10], 1) == [11]
    assert restock_plan([0], [10**12], 1) == [2 * 10**12]
    assert restock_plan([0], [10**12], 10**12) == [2]


def test_restock_plan_prints_nothing(capsys):
    restock_plan([3, 10, 0], [10, 10, 1], 4)
    assert capsys.readouterr().out == ""


def test_restock_plan_smallest_packs():
    for s in range(0, 15):
        for m in range(0, 15):
            for pack in range(1, 6):
                (p,) = restock_plan([s], [m], pack)
                if s >= m:
                    assert p == 0
                else:
                    assert s + p * pack >= 2 * m
                    assert p == 0 or s + (p - 1) * pack < 2 * m


def test_replay_moves():
    stock = [5, 0]
    assert replay_moves(stock, [0, -2, 1, -1, 1, 4, 7]) == [3, 4]
    assert stock == [5, 0]
    assert replay_moves([0], [0, 10**12 + 1, -1, 5, 2**63 - 1, 1]) == [0]
