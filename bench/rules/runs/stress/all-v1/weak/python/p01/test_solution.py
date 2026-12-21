import pytest
from solution import transfer, apply_batch, richest


def test_transfer_example():
    assert transfer([5, 0], 0, 1, 3) == [2, 3]


def test_transfer_does_not_mutate():
    b = [5, 0]
    transfer(b, 0, 1, 5)
    assert b == [5, 0]


@pytest.mark.parametrize("bal,src,dst,amt", [
    ([5, 0], 0, 0, 1), ([5, 0], -1, 1, 1), ([5, 0], 0, -1, 1), ([5, 0], 2, 1, 1),
    ([5, 0], 0, 2, 1), ([5, 0], 0, 1, 0), ([5, 0], 0, 1, -3), ([5, 0], 0, 1, 6),
    ([5, -1], 0, 1, 1),
])
def test_transfer_rejects(bal, src, dst, amt):
    with pytest.raises(Exception):
        transfer(bal, src, dst, amt)


def test_apply_batch_example():
    assert apply_batch([5, 0], [0, 1, 3, 0, 1, 9, 1, 0]) == [2, 3]


def test_apply_batch_garbage_never_fails():
    big = 2**63 - 1
    b = [5, 5, 5]
    ops = [-big - 1, big, big, -1, 0, 1, 0, 0, 1, 1, 2, -5, 2, 0, 5, 7]
    assert apply_batch(b, ops) == [10, 5, 0]
    assert b == [5, 5, 5]
    assert apply_batch([], [0, 1, 1]) == []
    assert apply_batch([3], []) == [3]


def test_apply_batch_large():
    n = 300_000
    ops = [0, 1, 1, 1, 0, 1] * n
    assert apply_batch([1, 0], ops) == [1, 0]


def test_richest():
    assert richest([3, 7, 7]) == 1
    assert richest([4]) == 0
    assert richest([0, 0]) == 0
