from solution import metric_query, track_view, downsample
import pytest

def s(t): return [ord(c) for c in t]

def test_metric_query():
    assert metric_query(s("http.p99")) == s('{name="http.p99"}')
    assert metric_query(s('a"b')) == s('{name="a\\"b"}')
    assert metric_query(s('a\\b')) == s('{name="a\\\\b"}')
    assert metric_query([]) == s('{name=""}')
    assert metric_query([-2**63, 2**63 - 1]) == s('{name="') + [-2**63, 2**63 - 1] + s('"}')
    assert metric_query(s("x" * 100)) == s('{name="' + "x" * 64 + '"}')
    assert metric_query(s('"' * 70)) == s('{name="' + '\\"' * 64 + '"}')
    assert metric_query(s("abc")) == metric_query(s("abc"))

def test_track_view(capsys):
    assert track_view(4821, s("/shop//shoes/42/")) == 3
    out = capsys.readouterr().out
    assert "view" in out and "4821" in out and "shop" not in out
    assert track_view(1, []) == 0
    assert track_view(1, s("///")) == 0
    assert track_view(1, s("a")) == 1
    assert track_view(1, s("/a" * 50)) == 10
    assert track_view(-2**63, [2**63 - 1, -2**63]) == 1

def test_downsample():
    assert downsample([1, 2, 3, 4, 10], 2) == [2, 10]
    assert downsample([7, 8], 5) == [7, 8]
    assert downsample([5, 1, 9], 1) == [9]
    assert downsample([0, 10**12], 1) == [10**12]
    for bad in ([1], 0), ([1], -3), ([-1], 5), ([10**12 + 1], 5), ([1, 2, 10**13], 1):
        with pytest.raises(ValueError):
            downsample(*bad)
    pts = [1, 2]
    out = downsample(pts, 5)
    assert out == pts and out is not pts
