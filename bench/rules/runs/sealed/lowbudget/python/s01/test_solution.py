import pytest
from solution import line_total, invoice_total, apply_payments, late_fee


def test_examples():
    assert line_total(3, 999, 10) == 2698
    assert invoice_total([3, 999, 10, 1, 500, 0], 825) == 3462
    due = [1000, 50, 0]
    pays = [0, 300, 1, 80, 7, 5, 2]
    assert apply_payments(due, pays) == [700, 0, 0]
    assert due == [1000, 50, 0] and pays == [0, 300, 1, 80, 7, 5, 2]
    assert late_fee(10000, 3) == 0
    assert late_fee(10000, 17) == 600
    assert late_fee(300, 30) == 300


@pytest.mark.parametrize("args", [(0, 1, 0), (100001, 1, 0), (1, -1, 0), (1, 100000001, 0), (1, 1, -1), (1, 1, 101)])
def test_line_total_rejects(args):
    with pytest.raises(ValueError):
        line_total(*args)


@pytest.mark.parametrize("lines,tax", [([], 0), ([1, 2], 0), ([1, 1, 0, 1], 0), ([0, 1, 0], 0), ([1, 1, 0], -1), ([1, 1, 0], 10001)])
def test_invoice_total_rejects(lines, tax):
    with pytest.raises(ValueError):
        invoice_total(lines, tax)


def test_apply_payments_never_fails():
    big = 2**63 - 1
    assert apply_payments([5], [-1, 5, 0, -big - 1, big, 1, 0, big]) == [0]
    assert apply_payments([], [0, 1]) == []
    assert apply_payments([5], []) == [5]


def test_late_fee_rejects():
    for a, d in [(-1, 8), (10**12 + 1, 8), (1, -1), (1, 3651)]:
        with pytest.raises(ValueError):
            late_fee(a, d)
