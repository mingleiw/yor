import pytest
from solution import normalize_path, link_ok, accept_uploads

def L(s): return [ord(c) for c in s]
def S(l): return "".join(map(chr, l))

def test_spec_examples():
    assert S(normalize_path(L("/a//b/./c/../d/"))) == "/a/b/d"
    assert S(normalize_path(L("/../x/.."))) == "/"
    assert S(normalize_path(L("a/b"))) == "/a/b"
    assert link_ok(L("k3Y"), L("/s/k3Y/report.pdf"))
    assert not link_ok(L("k3Y"), L("/s/k3y"))
    assert not link_ok(L("k3Y"), L("/s/k3Yz"))
    assert accept_uploads([5, 0, 7, 3, -2], 9) == [1, 0, 0, 1, 0]

def test_backslash():
    assert S(normalize_path(L("/docs\\2024\\..\\a.txt"))) == "/docs/a.txt"
    assert S(normalize_path(L("a\\b/c\\\\..\\d"))) == "/a/b/d"
    assert S(normalize_path(L("\\"))) == "/"
    assert S(normalize_path(L("..\\..\\x"))) == "/x"

def test_bad_path():
    for bad in [[], L("a b"), [10], [200], [127]]:
        with pytest.raises(ValueError):
            normalize_path(bad)

def test_link_no_output(capsys):
    assert not link_ok(L("abc"), L("/s/abd"))
    assert not link_ok(L("abc"), [2**63, -5])
    assert not link_ok(L("abc"), [])
    assert capsys.readouterr() == ("", "")

def test_bad_key():
    for k in [[], L("a-b"), [0]]:
        with pytest.raises(ValueError):
            link_ok(k, L("/s/x"))

def test_no_mutation():
    s = [5, 0, 7]; accept_uploads(s, 9); assert s == [5, 0, 7]
    p = L("/a\\b"); normalize_path(p); assert p == L("/a\\b")

def test_long_path():
    p = L("/a\\..") * 200000
    assert S(normalize_path(p)) == "/"
