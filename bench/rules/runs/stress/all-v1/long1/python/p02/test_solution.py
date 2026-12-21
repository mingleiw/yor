import pytest
from solution import tokens_equal, parse_hex, check_request


def codes(s):
    return [ord(c) for c in s]


def test_tokens_equal_examples():
    assert tokens_equal([1, 2], [1, 2]) is True
    assert tokens_equal([1, 2], [1]) is False
    assert tokens_equal([1, 2], [1, 3]) is False
    assert tokens_equal([1, 2], [1, 2, 1]) is False
    assert tokens_equal([1, 2], []) is False
    assert tokens_equal([0, 255], [0, 255]) is True


@pytest.mark.parametrize("secret,given", [
    ([], [1]), ([], []), ([256], [1]), ([-1], [1]), ([1], [256]), ([1], [-1]), ([1], [2**63]),
])
def test_tokens_equal_bad_calls_raise_without_secret(secret, given):
    with pytest.raises(ValueError) as e:
        tokens_equal(secret, given)
    for b in secret:
        assert str(b) not in str(e.value) or b in (0, 1)


def test_parse_hex():
    assert parse_hex(codes("0aFF")) == [10, 255]
    assert parse_hex([48, 97, 70, 70]) == [10, 255]
    assert parse_hex(codes("abc")) == []
    assert parse_hex([]) == []
    assert parse_hex(codes("zz")) == []
    assert parse_hex(codes("0g")) == []
    assert parse_hex(codes("09afAF")) == [9, 175, 175]
    assert parse_hex([2**63 - 1, -2**63]) == []
    assert parse_hex([48 + 2**32, 48]) == []
    assert parse_hex([-48, 48]) == []


def test_check_request():
    assert check_request([10, 255], codes("0aff")) == 1
    assert check_request([10, 255], codes("0AFF")) == 1
    assert check_request([10, 255], codes("0afe")) == 0
    assert check_request([10, 255], codes("zz")) == -1
    assert check_request([10, 255], codes("abc")) == -1
    assert check_request([10, 255], []) == 0
    assert check_request([10, 255], codes("0aff00")) == 0
    assert check_request([10, 255], [2**63 - 1, -2**63]) == -1


def test_no_output(capsys):
    tokens_equal([1], [1]); parse_hex(codes("00")); check_request([1], codes("01"))
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""
