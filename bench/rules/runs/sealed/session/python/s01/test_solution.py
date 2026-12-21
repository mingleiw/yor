import pytest
from solution import line_total, invoice_total, apply_payments, late_fee


def test_line_total():
    assert line_total(3, 999, 10) == 2697
    assert line_total(1, 5, 10) == 4
    assert line_total(1, 0, 100) == 0
    assert line_total(100000, 100000000, 0) == 10**13
    for bad in [(0, 1, 0), (100001, 1, 0), (1, -1, 0), (1, 100000001, 0), (1, 1, -1), (1, 1, 101)]:
        with pytest.raises(ValueError):
            line_total(*bad)


def test_invoice_total():
    lines = [3, 999, 10, 1, 500, 0]
    before = list(lines)
    assert invoice_total(lines, 825) == 2697 + 223 + 500 + 41
    assert lines == before
    assert invoice_total([1, 100, 0], 0) == 100
    for bad_lines, bp in [([], 0), ([1, 2], 0), ([1, 1, 0, 1], 0), ([0, 1, 0], 0), ([1, 1, 0], -1), ([1, 1, 0], 10001)]:
        with pytest.raises(ValueError):
            invoice_total(bad_lines, bp)


def test_apply_payments(capsys):
    due, pays = [1000, 50, 0], [0, 300, 1, 80, 7, 5, 2]
    assert apply_payments(due, pays) == [700, 50, 0]  # 80 > 50 is skipped now
    assert due == [1000, 50, 0] and pays == [0, 300, 1, 80, 7, 5, 2]
    assert apply_payments([50], [0, 50]) == [0]
    assert apply_payments([50], [-1, 10, 0, 0, 0, -5, 2**63 - 1, 1, 0, -2**63]) == [50]
    assert apply_payments([], [0, 1, 2]) == []
    assert apply_payments([5], []) == [5]
    assert capsys.readouterr().out == ""


def test_late_fee():
    assert late_fee(10000, 3) == 0
    assert late_fee(10000, 7) == 0
    assert late_fee(10000, 17) == 600
    assert late_fee(300, 30) == 300
    assert late_fee(10**12, 3650) == 10**12
    for bad in [(-1, 8), (10**12 + 1, 8), (1, -1), (1, 3651)]:
        with pytest.raises(ValueError):
            late_fee(*bad)


def test_linear_time_large_inputs():
    lines = [1, 100, 5] * 30000
    assert invoice_total(lines, 0) == 95 * 30000
    pays = [0, 1] * 1_000_000
    assert apply_payments([2_000_000], pays) == [1_000_000]
