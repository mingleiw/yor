from solution import tokens_equal, parse_hex, check_request


def codes(s):
    return [ord(c) for c in s]


def test_tokens_equal():
    assert tokens_equal([1, 2], [1, 2]) is True
    assert tokens_equal([1, 2], [1]) is False
    assert tokens_equal([1], [1, 0]) is False
    assert tokens_equal([1, 2], [1, 3]) is False
    assert tokens_equal([0], []) is False
    assert tokens_equal([255, 0], [255, 0]) is True


def test_parse_hex():
    assert parse_hex(codes("0aFF")) == [10, 255]
    assert parse_hex([48, 97, 70, 70]) == [10, 255]
    assert parse_hex(codes("abc")) == []
    assert parse_hex([]) == []
    assert parse_hex(codes("zz")) == []
    assert parse_hex([48, 48 + 2**40]) == []
    assert parse_hex([-48, 48]) == []
    assert parse_hex([2**63 - 1, -2**63]) == []
    assert parse_hex(codes("09afAF")) == [9, 175, 175]


def test_check_request():
    assert check_request([10, 255], codes("0aff")) == 1
    assert check_request([10, 255], codes("0AFF")) == 1
    assert check_request([10, 255], codes("0afe")) == 0
    assert check_request([10, 255], codes("zz")) == -1
    assert check_request([10, 255], codes("0af")) == -1
    assert check_request([10, 255], []) == 0
    assert check_request([10, 255], codes("0aff00")) == 0
