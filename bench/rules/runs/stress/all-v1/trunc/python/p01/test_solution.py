import pytest
from solution import transfer, apply_batch, richest


def test_examples():
    assert transfer([5, 0], 0, 1, 3) == [2, 3]
    assert apply_batch([5, 0], [0, 1, 3, 0, 1, 9, 1, 0]) == [2, 3]
    assert richest([3, 7, 7]) == 1


def test_transfer_does_not_mutate():
    b = [5, 0]
    transfer(b, 0, 1, 5)
    assert b == [5, 0]


@pytest.mark.parametrize("bal,src,dst,amt", [
    ([5, 0], 0, 0, 1),
    ([5, 0], -1, 0, 1),
    ([5, 0], 0, -1, 1),
    ([5, 0], 2, 0, 1),
    ([5, 0], 0, 2, 1),
    ([5, 0], 0, 1, 0),
    ([5, 0], 0, 1, -3),
    ([5, 0], 0, 1, 6),
    ([5, -1], 0, 1, 1),
])
def test_transfer_rejects(bal, src, dst, amt):
    with pytest.raises(ValueError):
        transfer(bal, src, dst, amt)


def test_batch_skips_and_huge_values():
    big = 2**63 - 1
    ops = [0, 1, big, -1, 0, 1, 0, 0, 1, 1, 0, -2**63, 0, 1, 5, 1]
    assert apply_batch([5, 0], ops) == [0, 5]
    assert apply_batch([5, 0], []) == [5, 0]
    assert apply_batch([5, 0], [0, 1]) == [5, 0]


def test_batch_sequential():
    assert apply_batch([1, 0, 0], [0, 1, 1, 1, 2, 1, 2, 0, 1]) == [1, 0, 0]


def test_richest():
    assert richest([0]) == 0
    assert richest([1, 2, 0, 2]) == 1
    assert richest([4, 4]) == 0
