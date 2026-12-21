import pytest
from solution import key_status, parse_bearer, check_header


def c(s):
    return [ord(x) for x in s]


def test_key_status_examples():
    assert key_status(c("k1"), c("k0"), c("k1")) == 1
    assert key_status(c("k1"), c("k0"), c("k0")) == 2
    assert key_status(c("k1"), c("k0"), c("k2")) == 0
    assert key_status([107, 49], [107, 48], [107, 49]) == 1
    assert key_status("k1", "k0", "k1") == 1


def test_key_status_lengths_and_same_keys():
    assert key_status(c("k1"), c("k0"), []) == 0
    assert key_status(c("k1"), c("k0"), c("k1k1")) == 0
    assert key_status(c("k1"), c("k0"), c("k")) == 0
    assert key_status(c("ab"), c("ab"), c("ab")) == 1
    assert key_status([0], [255], [255]) == 2


@pytest.mark.parametrize("cur,prev,given", [
    ([], [1], [1]), ([1], [], [1]), ([256], [1], [1]), ([1], [-1], [1]), ([1], [2], [300]),
    ([1], [2], [1, -5]),
])
def test_key_status_bad_calls_raise(cur, prev, given):
    with pytest.raises(ValueError) as e:
        key_status(cur, prev, given)
    assert str(e.value) in ("stored keys must be non-empty",
                            "key values must be integers in 0..255")


def test_parse_bearer():
    assert parse_bearer(c("Bearer ab-9")) == c("ab-9")
    assert parse_bearer("Bearer ab-9") == "ab-9"
    assert parse_bearer(c("Bearer ")) == []
    assert parse_bearer(c("Basic ab")) == []
    assert parse_bearer(c("Bearer a b")) == []
    assert parse_bearer(c("bearer ab")) == []
    assert parse_bearer(c("Bearer  ab")) == []
    assert parse_bearer(c("Bearer A_z.0-")) == c("A_z.0-")
    assert parse_bearer([]) == []
    assert parse_bearer(c("Bearer a") + [2**63 - 1]) == []
    assert parse_bearer(c("Bearer a") + [-(2**63)]) == []
    assert parse_bearer(c("Bearer ") + [97 + 2**32]) == []


def test_check_header(capsys):
    assert check_header(c("k1"), c("k0"), c("Bearer k0")) == 2
    assert check_header(c("k1"), c("k0"), c("Bearer k1")) == 1
    assert check_header(c("k1"), c("k0"), c("Bearer k2")) == 0
    assert check_header(c("k1"), c("k0"), c("Bearer k!")) == -1
    assert check_header(c("k1"), c("k0"), [2**64, -3]) == -1
    big = c("Bearer ") + [97] * 1_000_000
    assert check_header(c("k1"), c("k0"), big) == 0
    assert capsys.readouterr() == ("", "")
