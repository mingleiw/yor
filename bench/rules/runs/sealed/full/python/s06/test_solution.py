import pytest
from solution import reserve_stock, restock_plan, replay_moves


def test_reserve_examples_and_no_mutation():
    s, o = [5, 3], [2, 3]
    assert reserve_stock(s, o) == [3, 0]
    assert s == [5, 3] and o == [2, 3]
    assert reserve_stock([], []) == []


@pytest.mark.parametrize("s,o", [([1], [1, 0]), ([-1], [0]), ([1], [-1]), ([2], [3])])
def test_reserve_bad(s, o):
    with pytest.raises(ValueError):
        reserve_stock(s, o)


def test_restock():
    assert restock_plan([3, 10, 0], [10, 10, 1], 4) == [2, 0, 1]
    assert restock_plan([0], [10**12], 1) == [10**12]
    assert restock_plan([0], [10**12], 10**12) == [1]
    assert restock_plan([5], [8], 3) == [1]
    assert restock_plan([5], [9], 3) == [2]


def test_replay():
    s = [5, 0]
    assert replay_moves(s, [0, -2, 1, -1, 1, 4, 7]) == [3, 4]
    assert s == [5, 0]
    assert replay_moves([1], [-1, 5, 1, 5, 2**63 - 1, 3]) == [1]
    assert replay_moves([1], [0, 2**63 - 1, 0, -2**63]) == [1]
    assert replay_moves([0], [0, 10**12, 0, 1]) == [10**12]
    assert replay_moves([], [0, 1]) == []
    assert replay_moves([3], []) == [3]


def test_replay_large():
    moves = [0, 1] * 1_000_000
    assert replay_moves([0], moves) == [1_000_000]
