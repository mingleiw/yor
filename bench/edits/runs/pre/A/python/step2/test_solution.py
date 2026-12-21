import pytest

from solution import apply_batch, richest, total, transfer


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
