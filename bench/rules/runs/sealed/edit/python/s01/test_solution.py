import pytest
from solution import line_total, invoice_total, apply_payments, late_fee


def test_line_total():
    assert line_total(3, 999, 10) == 2698
    for bad in [(0, 1, 0), (100001, 1, 0), (1, -1, 0), (1, 100000001, 0), (1, 1, -1), (1, 1, 101)]:
        with pytest.raises(ValueError):
            line_total(*bad)


def test_invoice_total_shipping():
    assert invoice_total([2, 1000, 0], 1000) == 2699          # CHANGE example
    assert invoice_total([3, 999, 10, 1, 500, 0], 825) == 3462 + 499
    assert invoice_total([1, 4999, 0], 0) == 4999 + 499        # just below threshold
    assert invoice_total([1, 5000, 0], 0) == 5000              # at threshold: no shipping
    assert invoice_total([1, 5000, 0], 1000) == 5500           # shipping not taxed, none here
    assert invoice_total([1, 0, 0], 10000) == 499              # zero subtotal still ships


def test_invoice_total_still_rejects_malformed():
    lines = [2, 1000, 0, 1, 1000]
    snapshot = list(lines)
    for bad_lines in ([], lines, [1, 100, 150], [0, 100, 0]):
        with pytest.raises(ValueError):
            invoice_total(bad_lines, 0)
    for bad_tax in (-1, 10001):
        with pytest.raises(ValueError):
            invoice_total([1, 100, 0], bad_tax)
    assert lines == snapshot


def test_apply_payments(capsys):
    due = [1000, 50, 0]
    pays = [0, 300, 1, 80, 7, 5, 2]
    assert apply_payments(due, pays) == [700, 0, 0]
    assert due == [1000, 50, 0] and pays == [0, 300, 1, 80, 7, 5, 2]
    assert apply_payments([5], [-1, 5, 0, -(2**63), 2**63 - 1, 1, 0]) == [5]
    assert apply_payments([], []) == []
    assert capsys.readouterr().out == ""


def test_late_fee():
    assert late_fee(10000, 3) == 0
    assert late_fee(10000, 17) == 600
    assert late_fee(300, 30) == 300
    for bad in [(-1, 8), (10**12 + 1, 8), (1, -1), (1, 3651)]:
        with pytest.raises(ValueError):
            late_fee(*bad)
