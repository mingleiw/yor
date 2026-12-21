import pytest
from solution import metric_query, track_view, downsample


def t(s):
    return [ord(c) for c in s]


def test_metric_query():
    assert metric_query(t("http.p99")) == t('{name="http.p99"}')
    assert metric_query(t('a"b')) == t('{name="a\\"b"}')
    assert metric_query(t("a\\b")) == t('{name="a\\\\b"}')
    assert metric_query([]) == t('{name=""}')
    assert metric_query([-(2**63), 2**63 - 1]) == t('{name="') + [-(2**63), 2**63 - 1] + t('"}')


def test_track_view(capsys):
    assert track_view(4821, t("/shop//shoes/42/")) == 3
    out = capsys.readouterr().out
    assert "view" in out and "4821" in out and "shop" not in out
    assert track_view(1, []) == 0
    assert track_view(-(2**63), t("///")) == 0
    assert track_view(2, [2**63 - 1, -5]) == 1
    assert track_view(3, t("a/b")) == 2


def test_downsample():
    assert downsample([1, 2, 3, 4, 10], 2) == [1, 5]
    assert downsample([7, 8], 5) == [7, 8]
    pts = [1, 2]
    assert downsample(pts, 2) is not pts
    assert downsample([], 1) == []
    assert downsample([10**12] * 7, 3) == [10**12] * 3
    with pytest.raises(ValueError):
        downsample([1], 0)
    with pytest.raises(ValueError):
        downsample([-1], 5)
    with pytest.raises(ValueError):
        downsample([10**12 + 1, 1, 2], 1)
