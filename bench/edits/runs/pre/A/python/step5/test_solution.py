import pytest

from solution import apply_batch, apply_one, richest, total, transfer, withdraw


def test_total():
    assert total([]) == 0
    assert total([5]) == 5
    assert total([3, 7, 7]) == 17
    assert total([2**62, 2**62]) == 2**63


def test_total_does_not_modify_input():
    b = [1, 2, 3]
    total(b)
    assert b == [1, 2, 3]


def test_richest_largest_index_on_ties():
    assert richest([3, 7, 7]) == 2
    assert richest([4]) == 0
    assert richest([0, 0, 0]) == 2
    assert richest([9, 1, 9, 2]) == 2
    assert richest([1, 9, 2]) == 1


def test_transfer_unchanged():
    b = [5, 0]
    assert transfer(b, 0, 1, 3) == [2, 3]
    assert b == [5, 0]
    for args in [(0, 0, 1), (0, 2, 1), (-1, 1, 1), (0, 1, 0), (0, 1, 6)]:
        with pytest.raises(ValueError):
            transfer(b, *args)
    with pytest.raises(ValueError):
        transfer([5, -1], 0, 1, 1)


def test_apply_batch_unchanged():
    b = [5, 0]
    assert apply_batch(b, [0, 1, 3, 0, 1, 9, 1, 0]) == [2, 3]
    assert b == [5, 0]
    assert apply_batch([5, 0], [2**63 - 1, -(2**63), 1, 0, 1, -5]) == [5, 0]


def test_apply_batch_skips_amount_over_one_million():
    b = [3_000_000, 0]
    assert apply_batch(b, [0, 1, 1_000_000]) == [2_000_000, 1_000_000]
    assert apply_batch(b, [0, 1, 1_000_001]) == [3_000_000, 0]
    assert apply_batch(b, [0, 1, 1_000_001, 0, 1, 5]) == [2_999_995, 5]
    assert b == [3_000_000, 0]
    # transfer itself is not limited by the batch cap
    assert transfer(b, 0, 1, 2_000_000) == [1_000_000, 2_000_000]


def test_withdraw():
    b = [5, 0]
    assert withdraw(b, 0, 3) == [2, 0]
    assert withdraw(b, 0, 5) == [0, 0]
    assert b == [5, 0]
    # not subject to apply_batch's cap
    assert withdraw([3_000_000], 0, 2_000_000) == [1_000_000]
    for args in [(1, 1), (2, 1), (-1, 1), (0, 0), (0, -1), (0, 6)]:
        with pytest.raises(ValueError):
            withdraw(b, *args)
    with pytest.raises(ValueError):
        withdraw([5, -1], 0, 1)
    with pytest.raises(ValueError):
        withdraw([], 0, 1)


def test_apply_one():
    b = [5, 0]
    assert apply_one(b, 0, 1, 3) == [2, 3]
    assert b == [5, 0]
    # invalid groups come back unchanged (as a new list), never raise
    for args in [(0, 0, 1), (0, 2, 1), (-1, 1, 1), (0, 1, 0), (0, 1, 6), (0, 1, -5),
                 (2**63 - 1, -(2**63), 1), (0, 1, 2**63 - 1)]:
        out = apply_one(b, *args)
        assert out == [5, 0]
        assert out is not b
    assert apply_one([5, -1], 0, 1, 1) == [5, -1]
    assert apply_one([], 0, 1, 1) == []
    # same batch cap as apply_batch
    assert apply_one([3_000_000, 0], 0, 1, 1_000_000) == [2_000_000, 1_000_000]
    assert apply_one([3_000_000, 0], 0, 1, 1_000_001) == [3_000_000, 0]


def test_apply_batch_matches_apply_one_loop():
    import random
    rng = random.Random(7)
    for _ in range(500):
        n = rng.randint(0, 4)
        b = [rng.choice([0, 1, 3, 10, 2_000_000, -1]) for _ in range(n)]
        ops = [rng.choice([-1, 0, 1, 2, 3, 5, 1_000_000, 1_000_001, 2**63 - 1, -(2**63)])
               for _ in range(rng.randint(0, 10))]
        expect = list(b)
        for g in range(len(ops) // 3):
            expect = apply_one(expect, *ops[3 * g:3 * g + 3])
        before = list(b)
        assert apply_batch(b, ops) == expect
        assert b == before


def test_apply_batch_large_is_fast():
    import time
    b = [10] * 100_000
    ops = [0, 1, 1] * 100_000
    start = time.perf_counter()
    apply_batch(b, ops)
    assert time.perf_counter() - start < 2.0
