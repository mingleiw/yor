import pytest

from solution import reserve_stock, restock_plan, replay_moves, MAX_LEVEL


def test_reserve_example_and_no_mutation():
    stock, order = [5, 3], [2, 3]
    assert reserve_stock(stock, order) == [3, 0]
    assert stock == [5, 3] and order == [2, 3]


def test_reserve_empty():
    assert reserve_stock([], []) == []


@pytest.mark.parametrize("stock,order", [
    ([5, 3], [2]),          # length mismatch
    ([5], [2, 1]),
    ([5, 3], [-1, 0]),      # negative order
    ([-1, 3], [0, 0]),      # negative stock
    ([5, 3], [6, 0]),       # over stock
])
def test_reserve_rejects_bad_orders(stock, order):
    before = list(stock)
    with pytest.raises(ValueError):
        reserve_stock(stock, order)
    assert stock == before


def test_restock_example():
    assert restock_plan([3, 10, 0], [10, 10, 1], 4) == [2, 0, 1]


def test_restock_edges():
    assert restock_plan([0], [MAX_LEVEL], 1) == [MAX_LEVEL]
    assert restock_plan([0], [MAX_LEVEL], MAX_LEVEL) == [1]
    assert restock_plan([MAX_LEVEL - 1], [MAX_LEVEL], 3) == [1]
    assert restock_plan([4], [8], 4) == [1]
    assert restock_plan([4], [9], 4) == [2]
    assert restock_plan([9], [8], 4) == [0]
    assert restock_plan([], [], 1) == []


def test_restock_no_mutation():
    stock, mins = [1, 2], [5, 5]
    restock_plan(stock, mins, 2)
    assert stock == [1, 2] and mins == [5, 5]


def test_replay_example_and_no_mutation():
    stock = [5, 0]
    assert replay_moves(stock, [0, -2, 1, -1, 1, 4, 7]) == [3, 4]
    assert stock == [5, 0]


def test_replay_skips_bad_pairs():
    big = 2**63 - 1
    moves = [-1, 3, 2, 3, big, 1, 0, big, 0, -big - 1, 0, MAX_LEVEL - 1, 0, 1, 1]
    # bad index / overflow / underflow pairs skipped; (0, MAX-1) then (0, 1) applied; trailing 1 ignored
    assert replay_moves([0], moves) == [MAX_LEVEL]
    assert replay_moves([1], [0, MAX_LEVEL - 1, 0, 1, 5]) == [MAX_LEVEL]
    assert replay_moves([1], [-1, 5, 1, 5, big, 5, 0, -2]) == [1]
    assert replay_moves([], [0, 1, 2]) == []
    assert replay_moves([3], []) == [3]
    assert replay_moves([3], [0]) == [3]


def test_replay_exact_bounds():
    assert replay_moves([5], [0, -5]) == [0]
    assert replay_moves([0], [0, MAX_LEVEL]) == [MAX_LEVEL]
    assert replay_moves([0], [0, MAX_LEVEL + 1]) == [0]


def test_replay_large_log_is_linear():
    import time
    moves = [0, 1] * 1_000_000
    t = time.perf_counter()
    assert replay_moves([0, 0], moves) == [1_000_000, 0]
    assert time.perf_counter() - t < 5
