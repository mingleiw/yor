import pytest
from solution import key_status, parse_bearer, check_header


def c(s):
    return [ord(x) for x in s]


def test_key_status():
    assert key_status(c("k1"), c("k0"), c("k1")) == 1
    assert key_status(c("k1"), c("k0"), c("k0")) == 2
    assert key_status(c("k1"), c("k0"), c("k2")) == 0
    assert key_status(c("k1"), c("k1"), c("k1")) == 1
    assert key_status(c("k1"), c("k0"), []) == 0
    assert key_status(c("k1"), c("k0"), c("k1k1")) == 0
    assert key_status(c("k1"), c("k0"), c("k")) == 0


def test_key_status_bad_calls():
    for args in [([], c("a"), c("a")), (c("a"), [], c("a")), ([256], c("a"), []),
                 (c("a"), [-1], []), (c("a"), c("b"), [300])]:
        with pytest.raises(ValueError) as e:
            key_status(*args)
        assert "97" not in str(e.value)


def test_parse_bearer():
    assert parse_bearer(c("Bearer ab-9")) == c("ab-9")
    assert parse_bearer(c("Bearer a_b.Z")) == c("a_b.Z")
    for h in ["Bearer ", "Basic ab", "Bearer a b", "bearer ab", "Bearer  ab", "", "Bearer", "Bearer ab\n"]:
        assert parse_bearer(c(h)) == []
    assert parse_bearer(c("Bearer ") + [2**63 - 1]) == []
    assert parse_bearer(c("Bearer ") + [-(2**63)]) == []
    assert parse_bearer([-5, 2**63]) == []


def test_check_header():
    assert check_header(c("k1"), c("k0"), c("Bearer k0")) == 2
    assert check_header(c("k1"), c("k0"), c("Bearer k1")) == 1
    assert check_header(c("k1"), c("k0"), c("Bearer kx")) == 0
    assert check_header(c("k1"), c("k0"), c("Bearer k!")) == -1
    assert check_header(c("k1"), c("k0"), c("Bearer ") + [2**64]) == -1
    assert check_header(c("k1"), c("k0"), c("Bearer ") + c("a") * 200000) == 0
