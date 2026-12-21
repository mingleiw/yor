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


def test_hex_prefix():
    assert parse_hex(codes("0x0aff")) == [10, 255]
    assert parse_hex(codes("0X0AFF")) == [10, 255]
    assert parse_hex(codes("0x")) == []
    assert parse_hex(codes("0x0")) == []
    assert parse_hex(codes("0xzz")) == []
    assert parse_hex(codes("x0aff")) == []
    assert parse_hex(codes("0x0x00")) == []
    assert parse_hex([48, 2**63 - 1, 48, 48]) == []
    assert check_request([10, 255], codes("0x0aff")) == 1
    assert check_request([10, 255], codes("0X0afe")) == 0
    assert check_request([10, 255], codes("0x")) == 0
    assert check_request([10, 255], codes("0xabc")) == -1
    assert check_request([10, 255], codes("0x0x")) == -1


def test_error_message_names_given_position_and_value_but_not_secret():
    with pytest.raises(ValueError) as e:
        tokens_equal([171, 205], [1, 300])
    msg = str(e.value)
    assert "given" in msg and "position 1" in msg and "300" in msg and "[1, 300]" in msg
    assert "171" not in msg and "205" not in msg
    with pytest.raises(ValueError) as e:
        tokens_equal([171, 999], [1, 2])
    msg = str(e.value)
    assert "secret" in msg and "171" not in msg and "999" not in msg


def test_long_tokens():
    s = list(range(256)) * 40
    assert tokens_equal(s, list(s)) is True
    assert tokens_equal(s, s[:-1] + [0]) is False
    assert tokens_equal(s, [1] + s[1:]) is False
