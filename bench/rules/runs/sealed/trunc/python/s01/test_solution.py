import pytest

from solution import apply_payments, invoice_total, late_fee, line_total


def test_line_total_examples():
    assert line_total(3, 999, 10) == 2698
    assert line_total(1, 0, 0) == 0
    assert line_total(100000, 100000000, 100) == 0
    assert line_total(100000, 100000000, 0) == 10**13


@pytest.mark.parametrize("args", [(0, 1, 0), (100001, 1, 0), (1, -1, 0), (1, 100000001, 0),
                                  (1, 1, -1), (1, 1, 101), (True, 1, 0), (1.0, 1, 0)])
def test_line_total_refuses(args):
    with pytest.raises((ValueError, TypeError)):
        line_total(*args)


def test_invoice_total_example():
    assert invoice_total([3, 999, 10, 1, 500, 0], 825) == 3462
    assert invoice_total([1, 100, 0], 0) == 100
    assert invoice_total([1, 1, 0], 5000) == 2  # 0.5 rounds up


@pytest.mark.parametrize("lines,tax", [([], 0), ([1, 2], 0), ([1, 1, 0, 1], 0),
                                       ([1, 1, 0, 0, 1, 0], 0), ([1, 1, 0], -1), ([1, 1, 0], 10001)])
def test_invoice_total_refuses(lines, tax):
    with pytest.raises((ValueError, TypeError)):
        invoice_total(lines, tax)


def test_invoice_total_does_not_mutate():
    lines = [3, 999, 10]
    invoice_total(lines, 825)
    assert lines == [3, 999, 10]


def test_apply_payments_example():
    due = [1000, 50, 0]
    payments = [0, 300, 1, 80, 7, 5, 2]
    assert apply_payments(due, payments) == [700, 0, 0]
    assert due == [1000, 50, 0]
    assert payments == [0, 300, 1, 80, 7, 5, 2]


def test_apply_payments_skips_bad_pairs():
    big = 2**63 - 1
    small = -(2**63)
    assert apply_payments([10, 20], [-1, 5, 0, 0, 1, -3, big, 1, small, 1, 0, big]) == [0, 20]
    assert apply_payments([], [0, 1]) == []
    assert apply_payments([5], []) == [5]
    assert apply_payments([5], [0]) == [5]


def test_apply_payments_returns_new_list():
    due = [5]
    out = apply_payments(due, [])
    assert out == [5] and out is not due


def test_late_fee_examples():
    assert late_fee(10000, 3) == 0
    assert late_fee(10000, 7) == 0
    assert late_fee(10000, 17) == 600
    assert late_fee(300, 30) == 300
    assert late_fee(0, 100) == 0
    assert late_fee(10**12, 3650) == 10**12


@pytest.mark.parametrize("args", [(-1, 10), (10**12 + 1, 10), (100, -1), (100, 3651)])
def test_late_fee_refuses(args):
    with pytest.raises(ValueError):
        late_fee(*args)


def test_no_output(capsys):
    line_total(3, 999, 10)
    invoice_total([3, 999, 10], 825)
    apply_payments([1], [0, 1])
    late_fee(10000, 17)
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""
