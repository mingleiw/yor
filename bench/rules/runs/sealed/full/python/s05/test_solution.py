import pytest
from solution import metric_query, track_view, downsample


def t(s):
    return [ord(c) for c in s]


def test_metric_query_examples():
    assert metric_query(t("http.p99")) == t('{name="http.p99"}')
    assert metric_query(t('a"b')) == t('{name="a\\"b"}')
    assert metric_query(t("a\\b")) == t('{name="a\\\\b"}')
    assert metric_query([]) == t('{name=""}')


def test_metric_query_any_ints():
    big = [-(2**63), 2**63 - 1, 0, 34, 92]
    out = metric_query(big)
    assert out[:7] == t('{name="') and out[-2:] == t('"}')
    assert out[7:-2] == [-(2**63), 2**63 - 1, 0, 92, 34, 92, 92]


def test_track_view(capsys):
    assert track_view(4821, t("/shop//shoes/42/")) == 3
    out = capsys.readouterr().out
    assert "view" in out and "4821" in out and "shop" not in out
    assert track_view(1, []) == 0
    assert track_view(-(2**63), [47, 47]) == 0
    assert track_view(2**63 - 1, [2**63 - 1, -5, 47, 0]) == 2
    assert track_view(5, t("a")) == 1


def test_track_view_never_logs_path(capsys):
    track_view(7, t("/user/alice@example.com"))
    out = capsys.readouterr().out
    assert "alice" not in out and "user=7" in out


def test_downsample_examples():
    assert downsample([1, 2, 3, 4, 10], 2) == [1, 5]
    assert downsample([7, 8], 5) == [7, 8]
    pts = [3, 4]
    r = downsample(pts, 2)
    assert r == pts and r is not pts
    assert downsample([], 1) == []
    assert downsample([10**12] * 7, 3) == [10**12] * 3
    assert downsample([1, 2, 4], 1) == [2]


def test_downsample_refuses_bad_calls():
    with pytest.raises(ValueError):
        downsample([1], 0)
    with pytest.raises(ValueError):
        downsample([1], -3)
    with pytest.raises(ValueError):
        downsample([1, -1], 5)
    with pytest.raises(ValueError):
        downsample([10**12 + 1, 2, 3], 1)
