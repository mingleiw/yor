import pytest

from solution import check_header, check_request, normalize, parse_hex, tokens_equal


def codes(s: str) -> list[int]:
    return [ord(c) for c in s]


def test_tokens_equal_examples():
    assert tokens_equal([1, 2], [1, 2]) is True
    assert tokens_equal([1, 2], [1]) is False
    assert tokens_equal([1, 2], [1, 2, 0]) is False
    assert tokens_equal([1, 2], []) is False


@pytest.mark.parametrize("secret,given", [([], []), ([256], [1]), ([-1], [1])])
def test_tokens_equal_refuses_bad_calls(secret, given):
    with pytest.raises(ValueError):
        tokens_equal(secret, given)


def test_bad_call_message_has_no_secret_bytes():
    with pytest.raises(ValueError) as e:
        tokens_equal([171, 999], [1])
    assert "171" not in str(e.value) and "999" not in str(e.value)


def test_parse_hex_spec_examples():
    assert parse_hex(codes("0aFF")) == [10, 255]
    assert parse_hex(codes("abc")) == []
    assert parse_hex([]) == []


def test_parse_hex_prefix():
    assert parse_hex(codes("0x0aff")) == [10, 255]
    assert parse_hex(codes("0X0aFF")) == [10, 255]
    assert parse_hex(codes("0x")) == []
    assert parse_hex(codes("0xabc")) == []
    assert parse_hex(codes("0x0x")) == []
    assert parse_hex(codes("x0ab")) == []
    assert parse_hex(codes("00")) == [0]


def test_parse_hex_never_fails_on_odd_values():
    big = 2**63 - 1
    assert parse_hex([big, -big - 1]) == []
    assert parse_hex([48, 120, big, 48]) == []
    assert parse_hex([48]) == []


def test_check_request_spec_examples():
    s = [10, 255]
    assert check_request(s, codes("0aff")) == 1
    assert check_request(s, codes("0afe")) == 0
    assert check_request(s, codes("zz")) == -1
    assert check_request(s, []) == 0


def test_check_request_prefix():
    s = [10, 255]
    assert check_request(s, codes("0x0aff")) == 1
    assert check_request(s, codes("0X0AFF")) == 1
    assert check_request(s, codes("0x0afe")) == 0
    assert check_request(s, codes("0x")) == 0
    assert check_request(s, codes("0xzz")) == -1
    assert check_request(s, codes("0x0af")) == -1
    assert check_request(s, [48, 120, 2**63 - 1, 1]) == -1


def test_check_request_ignores_outer_spaces():
    s = [10, 255]
    assert check_request(s, codes("  0aff ")) == 1
    assert check_request(s, codes(" 0x0afe  ")) == 0
    assert check_request(s, codes("   ")) == 0
    assert check_request(s, codes("0a ff")) == -1
    assert check_request(s, [32, 2**63 - 1, 32]) == -1


def test_out_of_range_given_is_false():
    assert tokens_equal([1], [300]) is False
    assert tokens_equal([1], [-5]) is False
    assert tokens_equal([171, 172], [1, 300]) is False
    assert tokens_equal([1, 2], [1, 2 + 256]) is False
    assert tokens_equal([1], [2**63 - 1]) is False


def test_tokens_equal_logs_one_line_per_call(capsys):
    tokens_equal([1, 2], [1, 2])
    tokens_equal([1, 2], [1])
    tokens_equal([1, 2], [1, 300, 7])
    tokens_equal([171, 172], [])
    out = capsys.readouterr().out
    assert out == (
        "token check len=2 ok=true\n"
        "token check len=1 ok=false\n"
        "token check len=3 ok=false\n"
        "token check len=0 ok=false\n"
    )
    assert "171" not in out and "172" not in out


def test_check_request_logs_via_tokens_equal(capsys):
    assert check_request([10, 255], codes("0aff")) == 1
    assert check_request([10, 255], codes("zz")) == -1
    assert capsys.readouterr().out == "token check len=2 ok=true\n"


def test_bad_secret_still_refused_without_log(capsys):
    with pytest.raises(ValueError):
        tokens_equal([256], [1])
    assert capsys.readouterr().out == ""


def test_check_header():
    s = [10, 255]
    assert check_header(s, codes("Bearer 0aff")) == 1
    assert check_header(s, codes("Bearer 0x0AFF")) == 1
    assert check_header(s, codes("Bearer 0afe")) == 0
    assert check_header(s, codes("Bearer zz")) == -1
    assert check_header(s, codes("Bearer ")) == 0
    assert check_header(s, codes("Bearer  0aff ")) == 1
    assert check_header(s, codes("bearer 0aff")) == -1
    assert check_header(s, codes("Bearer0aff")) == -1
    assert check_header(s, codes("Basic 0aff")) == -1
    assert check_header(s, codes("Bearer")) == -1
    assert check_header(s, []) == -1
    assert check_header(s, [2**63 - 1, -(2**63)]) == -1
    assert check_header(s, codes("Bearer ") + [2**63 - 1]) == -1


def test_normalize():
    assert normalize(codes("  0x0aff ")) == codes("0aff")
    assert normalize(codes("0X0AFF")) == codes("0AFF")
    assert normalize(codes("0aff")) == codes("0aff")
    assert normalize(codes("   ")) == []
    assert normalize(codes(" 0x ")) == []
    assert normalize(codes("0x0x12")) == codes("0x12")
    assert normalize(codes("0x  12")) == codes("  12")
    assert normalize(codes("zz q")) == codes("zz q")
    assert normalize([]) == []
    big = 2**63 - 1
    assert normalize([32, big, -big - 1, 32]) == [big, -big - 1]
    assert normalize([48, 120, big]) == [big]


def test_check_request_no_double_prefix():
    s = [10, 255]
    assert check_request(s, codes("0x0x0aff")) == -1
    assert check_request(s, codes("0x0x")) == -1
    assert check_request(s, codes(" 0x ")) == 0
    assert check_request(s, codes("0x 0aff")) == -1
    assert check_header(s, codes("Bearer 0x0x")) == -1
