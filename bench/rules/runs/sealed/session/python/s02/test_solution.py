import io, contextlib, pytest
from solution import key_status, parse_bearer, check_header

def s(t): return [ord(c) for c in t]

def test_spec():
    assert key_status(s("k1"), s("k0"), s("k1")) == 1
    assert key_status(s("k1"), s("k0"), s("k0")) == 2
    assert key_status(s("k1"), s("k0"), s("k2")) == 0
    assert key_status(s("k1"), s("k1"), s("k1")) == 1
    assert key_status(s("k1"), s("k0"), []) == 0
    assert key_status(s("k1"), s("k0"), s("k1k1")) == 0
    assert key_status(s("k1"), s("k0"), s("k")) == 0
    assert parse_bearer(s("Bearer ab-9")) == s("ab-9")
    assert parse_bearer(s("Bearer ")) == []
    assert parse_bearer(s("Basic ab")) == []
    assert parse_bearer(s("Bearer a b")) == []
    assert parse_bearer(s("Bearer  ab")) == []
    assert check_header(s("k1"), s("k0"), s("Bearer k0")) == 2
    assert check_header(s("k1"), s("k0"), s("Bearer k!")) == -1

def test_bad_calls():
    for args in [([], s("a"), s("a")), (s("a"), [], s("a")), ([256], s("a"), []),
                 (s("a"), [-1], []), (s("a"), s("a"), [300])]:
        with pytest.raises(ValueError) as e:
            key_status(*args)
        assert "97" not in str(e.value)

def test_tickets():
    assert parse_bearer(s("bearer ab")) == s("ab")
    assert parse_bearer(s("BEARER ab")) == s("ab")
    assert parse_bearer(s("bEaReR a+/=~")) == s("a+/=~")
    assert parse_bearer(s("Bearer " + "a" * 128)) == s("a" * 128)
    assert parse_bearer(s("Bearer " + "a" * 129)) == []
    assert check_header(s("k1"), s("k0"), s("Bearer " + "k" * 129)) == -1
    # B/b only via ASCII case: 'Bearer' with non-letters folded must not pass
    assert parse_bearer([66 + 32 - 64] + s("earer ab")) == []

def test_never_fails_and_silent():
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        for h in [[], [2**63 - 1], [-2**63] * 10, s("Bearer ") + [2**63], s("Bearer") + [2**64],
                  s("Bearer k1") + [-1], [None], s("Bearer k!")]:
            assert parse_bearer(h) == []
            assert check_header(s("k1"), s("k0"), h) == -1
    assert out.getvalue() == "" and err.getvalue() == ""

def test_big_header_fast():
    import time
    h = s("Bearer ") + [97] * 5_000_000
    t = time.time(); assert check_header(s("k1"), s("k0"), h) == -1
    assert time.time() - t < 2
