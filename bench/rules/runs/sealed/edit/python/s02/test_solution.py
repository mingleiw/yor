import pytest
from solution import key_status, parse_bearer, check_header

c = lambda s: list(s.encode())


def test_spec_examples():
    assert key_status(c("k1"), c("k0"), c("k1")) == 1
    assert key_status(c("k1"), c("k0"), c("k0")) == 2
    assert key_status(c("k1"), c("k0"), c("k2")) == 0
    assert key_status(c("k1"), c("k0"), []) == 0
    assert parse_bearer(c("Bearer ab-9")) == c("ab-9")
    assert parse_bearer(c("Bearer ")) == []
    assert parse_bearer(c("Basic ab")) == []
    assert parse_bearer(c("Bearer a b")) == []
    assert check_header(c("k1"), c("k0"), c("Bearer k0")) == 2
    assert check_header(c("k1"), c("k0"), c("Bearer k!")) == -1


def test_scheme_case():
    assert parse_bearer(c("bearer ab")) == c("ab")
    assert parse_bearer(c("BEARER ab")) == c("ab")
    assert parse_bearer(c("bEaReR ab")) == c("ab")
    assert parse_bearer(c("bearer  ab")) == []
    assert parse_bearer(c("bearerab")) == []
    assert parse_bearer(c("Bearer\tab")) == []
    assert check_header(c("k1"), c("k0"), c("BEARER k1")) == 1
    # non-ASCII values must not fold into letters
    assert parse_bearer([66 + 2**40, *c("earer ab")]) == []
    assert parse_bearer([-1, 2**63 - 1, -(2**63)] * 5) == []
    assert check_header(c("k1"), c("k0"), [2**63] * 20) == -1


def test_errors_name_argument_and_position_without_stored_bytes():
    with pytest.raises(ValueError, match="current key is empty"):
        key_status([], c("k0"), c("k"))
    with pytest.raises(ValueError, match="previous key is empty"):
        key_status(c("k1"), [], c("k"))
    with pytest.raises(ValueError) as e:
        key_status([107, 999], c("k0"), c("k"))
    assert "current" in str(e.value) and "position 1" in str(e.value)
    assert "107" not in str(e.value) and "999" not in str(e.value)
    with pytest.raises(ValueError) as e:
        key_status(c("k1"), [107, 48, -5], c("k"))
    assert "previous" in str(e.value) and "position 2" in str(e.value) and "-5" not in str(e.value)
    with pytest.raises(ValueError) as e:
        key_status(c("k1"), c("k0"), [1, 300])
    assert "given" in str(e.value) and "position 1" in str(e.value) and "300" in str(e.value)
    assert "107" not in str(e.value)
