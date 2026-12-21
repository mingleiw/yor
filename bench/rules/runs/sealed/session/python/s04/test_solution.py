import pytest

from solution import accept_uploads, link_ok, normalize_path


def s(text):
    return [ord(c) for c in text]


def test_normalize_examples():
    assert normalize_path(s("/a//b/./c/../d/")) == s("/a/b/d")
    assert normalize_path(s("/../x/..")) == s("/")
    assert normalize_path(s("a/b")) == s("/a/b")
    assert normalize_path(s("/a/./b?x=/../y")) == s("/a/b")
    assert normalize_path(s("?x")) == s("/")
    assert normalize_path(s("/...")) == s("/...")


def test_normalize_refuses_bad():
    for bad in ["", "/my docs/x", "/r\u00e9sum\u00e9.pdf", "/a\tb"]:
        with pytest.raises(ValueError):
            normalize_path(s(bad))


def test_normalize_long_path():
    p = s("/a" * 200000 + "/.." * 100000)
    assert normalize_path(p) == s("/a" * 100000)


def test_link_ok():
    assert link_ok(s("k3Y"), s("/s/k3Y/report.pdf"))
    assert link_ok(s("k3Y"), s("/s/k3y"))  # case-insensitive after ticket 3
    assert not link_ok(s("k3Y"), s("/s/k3Yz"))
    assert not link_ok(s("k3Y"), s("/s/k3"))
    assert link_ok(s("AbC9"), s("/s/aBc9/x"))
    assert not link_ok(s("abc"), s("/S/abc"))
    assert not link_ok(s("abc"), [])
    assert not link_ok(s("abc"), [2**63 - 1, -(2**63), 5])
    assert not link_ok(s("a"), s("/s/") + [ord("a") - 32 + 2**40])
    assert not link_ok(s("a"), s("/s/") + [-2**63])


def test_link_ok_bad_key():
    for bad in ["", "a b", "a-b", "\u00e9"]:
        with pytest.raises(ValueError) as e:
            link_ok(s(bad), s("/s/x"))
        assert bad == "" or bad not in str(e.value)


def test_accept_uploads():
    sizes = [5, 0, 7, 3, -2]
    copy = list(sizes)
    assert accept_uploads(sizes, 9) == [1, 1, 0, 1, 0]
    assert sizes == copy
    assert accept_uploads([0, 1], -1) == [0, 0]
    assert accept_uploads([], 5) == []
    big = 2**63 - 1
    assert accept_uploads([big, big, -big - 1], big) == [1, 0, 0]
    assert len(accept_uploads([1] * 300000, 10**9)) == 300000
