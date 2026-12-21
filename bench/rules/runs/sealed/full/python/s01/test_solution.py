import pytest

from solution import apply_payments, invoice_total, late_fee, line_total


def test_spec_examples():
    assert line_total(3, 999, 10) == 2698
    assert invoice_total([3, 999, 10, 1, 500, 0], 825) == 3462
    assert apply_payments([1000, 50, 0], [0, 300, 1, 80, 7, 5, 2]) == [700, 0, 0]
    assert late_fee(10000, 3) == 0
    assert late_fee(10000, 17) == 600
    assert late_fee(300, 30) == 300


def test_line_total_bounds():
    assert line_total(1, 0, 0) == 0
    assert line_total(100000, 100000000, 100) == 0
    assert line_total(100000, 100000000, 0) == 10**13
    for bad in [(0, 1, 0), (100001, 1, 0), (1, -1, 0), (1, 100000001, 0), (1, 1, -1), (1, 1, 101)]:
        with pytest.raises((ValueError, TypeError)):
            line_total(*bad)


def test_invoice_total_rejects_malformed():
    for lines, tax in [([], 0), ([1, 2], 0), ([1, 2, 3, 4], 0), ([0, 1, 0], 0),
                       ([1, 1, 0], -1), ([1, 1, 0], 10001), ([1, 1, 0, 1, 1, 101], 0)]:
        with pytest.raises((ValueError, TypeError)):
            invoice_total(lines, tax)


def test_invoice_total_rounding_and_no_mutation():
    lines = [1, 1, 0]
    assert invoice_total(lines, 5000) == 1 + 1  # 0.5 rounds half up
    assert invoice_total([1, 1, 0], 4999) == 1
    assert invoice_total([1, 100, 0], 10000) == 200
    assert lines == [1, 1, 0]


def test_apply_payments_edge_cases():
    due = [10, 20]
    pay = [-1, 5, 0, 0, 0, -3, 1, 2**63 - 1, 2**63 - 1, 1, -(2**63), 1, 0, 3, 1]
    assert apply_payments(due, pay) == [7, 0]
    assert due == [10, 20]
    assert pay[-1] == 1 and len(pay) == 15
    assert apply_payments([], [0, 1]) == []
    assert apply_payments([5], []) == [5]
    assert apply_payments([5], [0]) == [5]
    big = apply_payments([1] * 1000, [0, 1] * 500000)
    assert big[0] == 0 and big[1] == 1


def test_late_fee():
    assert late_fee(10000, 7) == 0
    assert late_fee(10000, 8) == 510
    assert late_fee(0, 100) == 0
    assert late_fee(10**12, 3650) == 10**12
    assert late_fee(10**12, 8) == 500 + 10**9
    for bad in [(-1, 8), (10**12 + 1, 8), (1, -1), (1, 3651)]:
        with pytest.raises((ValueError, TypeError)):
            late_fee(*bad)
