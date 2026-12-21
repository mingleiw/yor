import time

import pytest

from solution import apply_batch, richest, transfer


def test_transfer_example():
    assert transfer([5, 0], 0, 1, 3) == [2, 3]


def test_transfer_full_balance():
    assert transfer([5, 0], 0, 1, 5) == [0, 5]


def test_transfer_does_not_mutate():
    b = [5, 0]
    transfer(b, 0, 1, 3)
    assert b == [5, 0]


@pytest.mark.parametrize(
    "balances,src,dst,amount",
    [
        ([5, 0], 0, 0, 1),     # src == dst
        ([5, 0], -1, 1, 1),    # negative index
        ([5, 0], 0, 2, 1),     # dst out of range
        ([5, 0], 2, 0, 1),     # src out of range
        ([5, 0], 0, 1, 0),     # amount < 1
        ([5, 0], 0, 1, -3),    # negative amount
        ([5, 0], 0, 1, 6),     # amount > balance
        ([5, -1], 0, 1, 1),    # negative balance anywhere
        ([5, 0, -2], 0, 1, 1), # negative balance not involved
    ],
)
def test_transfer_rejects(balances, src, dst, amount):
    before = list(balances)
    with pytest.raises(ValueError):
        transfer(balances, src, dst, amount)
    assert balances == before


def test_transfer_is_silent(capsys):
    transfer([5, 0], 0, 1, 3)
    richest([1, 2])
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def test_apply_batch_example():
    assert apply_batch([5, 0], [0, 1, 3, 0, 1, 9, 1, 0]) == [2, 3]


def test_apply_batch_does_not_mutate():
    b = [5, 0]
    ops = [0, 1, 3]
    apply_batch(b, ops)
    assert b == [5, 0] and ops == [0, 1, 3]


def test_apply_batch_returns_new_list_when_nothing_applies():
    b = [5, 0]
    out = apply_batch(b, [])
    assert out == b and out is not b


@pytest.mark.parametrize(
    "ops",
    [
        [],
        [0],
        [0, 1],
        [-1, 1, 1],
        [0, -1, 1],
        [2**63 - 1, 0, 1],
        [-(2**63), 0, 1],
        [0, 1, 2**63 - 1],
        [0, 1, -(2**63)],
        [0, 1, 0],
        [0, 0, 1],
        [1, 0, 1],  # account 1 has 0
    ],
)
def test_apply_batch_skips_invalid(ops):
    assert apply_batch([5, 0], ops) == [5, 0]


def test_apply_batch_matches_sequential_transfers():
    import random

    rng = random.Random(1)
    for _ in range(300):
        n = rng.randint(1, 5)
        bal = [rng.randint(0, 10) for _ in range(n)]
        ops = [rng.randint(-2, 12) for _ in range(rng.randint(0, 20))]
        expected = list(bal)
        for i in range(0, len(ops) - 2, 3):
            try:
                expected = transfer(expected, ops[i], ops[i + 1], ops[i + 2])
            except ValueError:
                pass
        assert apply_batch(bal, ops) == expected
        assert all(x >= 0 for x in expected)


def test_apply_batch_negative_input_balance_never_fails():
    assert apply_batch([5, -1], [0, 1, 3]) == [5, -1]


def test_apply_batch_linear_time():
    bal = [10] * 200_000
    ops = [0, 1, 1] * 300_000
    start = time.perf_counter()
    out = apply_batch(bal, ops)
    assert time.perf_counter() - start < 5
    assert out[0] == 0 and out[1] == 20


def test_richest():
    assert richest([3, 7, 7]) == 1
    assert richest([4]) == 0
    assert richest([0, 0, 0]) == 0
    assert richest([1, 2, 9]) == 2
