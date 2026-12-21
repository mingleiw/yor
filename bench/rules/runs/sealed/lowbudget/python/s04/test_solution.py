import pytest
from solution import normalize_path, link_ok, accept_uploads

def s(x): return [ord(c) for c in x]

def test_normalize():
    assert normalize_path(s("/a//b/./c/../d/")) == s("/a/b/d")
    assert normalize_path(s("/../x/..")) == s("/")
    assert normalize_path(s("a/b")) == s("/a/b")
    assert normalize_path(s("/...")) == s("/...")
    for bad in ([], s("a b"), [10], [200]):
        with pytest.raises(ValueError):
            normalize_path(bad)
    big = s("/a") * 200000
    assert len(normalize_path(big)) == len(big)

def test_link():
    assert link_ok(s("k3Y"), s("/s/k3Y/report.pdf"))
    assert link_ok(s("k3Y"), s("/s/k3Y"))
    assert not link_ok(s("k3Y"), s("/s/k3y"))
    assert not link_ok(s("k3Y"), s("/s/k3Yz"))
    assert not link_ok(s("k3Y"), s("/s/k3"))
    assert not link_ok(s("k3Y"), [])
    assert not link_ok(s("k3Y"), [2**63, -2**63, 47])
    assert not link_ok(s("k3Y"), s("/s/") + [ord("k"), ord("3"), ord("Y") + 2**32])
    for bad in ([], s("a-b"), [0]):
        with pytest.raises(ValueError) as e:
            link_ok(bad, s("/s/x"))
        assert "a-b" not in str(e.value)

def test_uploads():
    sizes = [5, 0, 7, 3, -2]
    assert accept_uploads(sizes, 9) == [1, 0, 0, 1, 0]
    assert sizes == [5, 0, 7, 3, -2]
    assert accept_uploads([1, 2], -5) == [0, 0]
    assert accept_uploads([2**63 - 1, 2**63 - 1], 2**63 - 1) == [1, 0]
    assert accept_uploads([], 3) == []
