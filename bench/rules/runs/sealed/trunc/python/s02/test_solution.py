import pytest

from solution import check_header, key_status, parse_bearer


def c(s):
    return [ord(ch) for ch in s]


def test_key_status_examples():
    assert key_status(c("k1"), c("k0"), c("k1")) == 1
    assert key_status(c("k1"), c("k0"), c("k0")) == 2
    assert key_status(c("k1"), c("k0"), c("k2")) == 0
    assert key_status([107, 49], [107, 48], [107, 49]) == 1


def test_key_status_lengths_and_empty_given():
    assert key_status(c("k1"), c("k0"), []) == 0
    assert key_status(c("k1"), c("k0"), c("k1x")) == 0
    assert key_status(c("k1"), c("k0"), c("k")) == 0
    assert key_status(c("same"), c("same"), c("same")) == 1


@pytest.mark.parametrize(
    "cur,prev,given",
    [
        ([], [1], [1]),
        ([1], [], [1]),
        ([256], [1], [1]),
        ([1], [-1], [1]),
        ([1], [2], [300]),
        ([1], [2], [-5]),
        ([1], [2], [2**63]),
    ],
)
def test_key_status_rejects_bad_calls(cur, prev, given):
    with pytest.raises(Exception):
        key_status(cur, prev, given)


def test_parse_bearer_examples():
    assert parse_bearer(c("Bearer ab-9")) == c("ab-9")
    assert parse_bearer(c("Bearer ")) == []
    assert parse_bearer(c("Basic ab")) == []
    assert parse_bearer(c("Bearer a b")) == []
    assert parse_bearer(c("Bearer A_z.0-")) == c("A_z.0-")


@pytest.mark.parametrize(
    "header",
    [
        [],
        c("Bearer"),
        c("bearer ab"),
        c("Bearer  ab"),
        c("Bearer ab "),
        c("Bearer ab\n"),
        c("Bearer ") + [2**63 - 1],
        c("Bearer ") + [-(2**63)],
        c("Bearer ") + [ord("a") + 2**32],
        [2**63 - 1] * 100,
        c("Bearer ") + [0x100 + ord("a")],
    ],
)
def test_parse_bearer_malformed_never_fails(header):
    assert parse_bearer(header) == []
    assert check_header(c("k1"), c("k0"), header) == -1


def test_check_header_examples():
    assert check_header(c("k1"), c("k0"), c("Bearer k0")) == 2
    assert check_header(c("k1"), c("k0"), c("Bearer k1")) == 1
    assert check_header(c("k1"), c("k0"), c("Bearer k2")) == 0
    assert check_header(c("k1"), c("k0"), c("Bearer k!")) == -1


def test_no_output(capsys):
    key_status(c("k1"), c("k0"), c("k1"))
    parse_bearer(c("Bearer x"))
    check_header(c("k1"), c("k0"), c("Bearer x"))
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""
