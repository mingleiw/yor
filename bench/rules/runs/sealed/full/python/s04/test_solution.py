import pytest

from solution import accept_uploads, link_ok, normalize_path


def t(s):
    return [ord(c) for c in s]


def s(codes):
    return "".join(chr(c) for c in codes)


@pytest.mark.parametrize("inp,out", [
    ("/a//b/./c/../d/", "/a/b/d"),
    ("/../x/..", "/"),
    ("a/b", "/a/b"),
    ("/", "/"),
    (".", "/"),
    ("..", "/"),
    ("/a/b/../../../c", "/c"),
    ("/...", "/..."),
    ("/.a/..b", "/.a/..b"),
    ("x", "/x"),
])
def test_normalize_examples(inp, out):
    assert s(normalize_path(t(inp))) == out


@pytest.mark.parametrize("bad", [[], t("/a b"), [47, 10], [47, 127], [47, 200], [47, 32], [47, "a"]])
def test_normalize_rejects(bad):
    with pytest.raises(Exception):
        normalize_path(bad)


def test_normalize_does_not_mutate_and_is_linear():
    p = t("/a/./b")
    copy = list(p)
    normalize_path(p)
    assert p == copy
    long = t("/a" * 200000 + "/.." * 100000)
    assert s(normalize_path(long)) == "/a" * 100000


def test_link_examples():
    k = t("k3Y")
    assert link_ok(k, t("/s/k3Y/report.pdf")) is True
    assert link_ok(k, t("/s/k3Y")) is True
    assert link_ok(k, t("/s/k3y")) is False
    assert link_ok(k, t("/s/k3Yz")) is False
    assert link_ok(k, t("/s/k3")) is False
    assert link_ok(k, t("/s/")) is False
    assert link_ok(k, t("/x/k3Y")) is False
    assert link_ok(k, t("s/k3Y")) is False
    assert link_ok(k, []) is False
    assert link_ok(k, t("/s//k3Y")) is False


def test_link_any_ints():
    k = t("ab")
    assert link_ok(k, [47, 115, 47, 2**63 - 1, -2**63]) is False
    assert link_ok(k, [-1, 2**64, 3]) is False
    assert link_ok(k, [47, 115, 47, 97, 98, 47, -5, 2**63]) is True


@pytest.mark.parametrize("bad", [[], t("a b"), t("a-b"), t("é"), [0], [-1], [2**63]])
def test_link_rejects_bad_key_without_revealing(bad):
    with pytest.raises(Exception) as e:
        link_ok(bad, t("/s/x"))
    msg = str(e.value)
    if bad and all(isinstance(c, int) and 0 <= c < 0x110000 for c in bad):
        assert s(bad) not in msg or s(bad) == ""


def test_accept_examples():
    sizes = [5, 0, 7, 3, -2]
    copy = list(sizes)
    assert accept_uploads(sizes, 9) == [1, 0, 0, 1, 0]
    assert sizes == copy


def test_accept_edges():
    assert accept_uploads([], 10) == []
    assert accept_uploads([1, 2], -1) == [0, 0]
    assert accept_uploads([1, 2], 0) == [0, 0]
    big = 2**63 - 1
    assert accept_uploads([big, big, 1], big) == [1, 0, 0]
    assert accept_uploads([-2**63, big], big) == [0, 1]
    assert accept_uploads([1] * 300000, 10**9) == [1] * 300000
