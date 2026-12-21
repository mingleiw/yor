import pytest

from solution import accept_uploads, link_ok, normalize_path


def s(text):
    return [ord(c) for c in text]


def test_normalize_examples():
    assert normalize_path(s("/a//b/./c/../d/")) == s("/a/b/d")
    assert normalize_path(s("/../x/..")) == s("/")
    assert normalize_path(s("a/b")) == s("/a/b")
    assert normalize_path(s("/")) == s("/")
    assert normalize_path(s("...")) == s("/...")
    assert normalize_path(s("a/.b/..c")) == s("/a/.b/..c")


def test_normalize_rejects_bad_paths():
    for bad in ([], s("a b"), [10], [127], [200], [-1]):
        with pytest.raises(ValueError):
            normalize_path(bad)


def test_normalize_does_not_mutate_and_is_linear():
    p = s("/a/../b")
    copy = list(p)
    normalize_path(p)
    assert p == copy
    long_path = s("/a") * 200_000 + s("/..") * 100_000
    assert normalize_path(long_path) == s("/a") * 100_000


def test_link_ok():
    assert link_ok(s("k3Y"), s("/s/k3Y/report.pdf"))
    assert link_ok(s("k3Y"), s("/s/k3Y"))
    assert link_ok(s("k3Y"), s("/s/k3Y/"))
    assert not link_ok(s("k3Y"), s("/s/k3y"))
    assert not link_ok(s("k3Y"), s("/s/k3Yz"))
    assert not link_ok(s("k3Y"), s("/s/k3"))
    assert not link_ok(s("k3Y"), s("/s/"))
    assert not link_ok(s("k3Y"), s("/t/k3Y"))
    assert not link_ok(s("k3Y"), [])
    assert not link_ok(s("k3Y"), s("/s/") + [ord("k") + 2**64, ord("3"), ord("Y")])
    assert not link_ok(s("A"), s("/s/") + [-2**63])


def test_accept_uploads():
    sizes = [5, 0, 7, 3, -2]
    assert accept_uploads(sizes, 9) == [1, 0, 0, 1, 0]
    assert sizes == [5, 0, 7, 3, -2]
    assert accept_uploads([1, 2], -1) == [0, 0]
    assert accept_uploads([], 5) == []
    assert accept_uploads([2**62, 2**62, 1], 2**63 - 1) == [1, 0, 1]
    assert accept_uploads([3], 3) == [1]
