import pytest
from solution import metric_query, track_view, downsample


def t(s):
    return [ord(c) for c in s]


def test_metric_query_examples():
    assert metric_query(t("http.p99")) == t('{name="http.p99"}')
    assert metric_query(t('a"b')) == t('{name="a\\"b"}')
    assert metric_query(t('a\\b')) == t('{name="a\\\\b"}')
    assert metric_query([]) == t('{name=""}')


def test_metric_query_never_fails():
    weird = [-(2**63), 2**63 - 1, 0, 34, 92, 10**6]
    out = metric_query(weird)
    assert out[:7] == t('{name="') and out[-2:] == t('"}')
    assert metric_query(list(range(-5, 200)) * 50)


def test_track_view(capsys):
    assert track_view(4821, t("/shop//shoes/42/")) == 3
    assert "view" in capsys.readouterr().out
    assert track_view(-(2**63), []) == 0
    assert track_view(2**63 - 1, [47, 47]) == 0
    assert track_view(1, [-1, 2**63 - 1, 47, 10, 13]) == 2


def test_track_view_does_not_log_path(capsys):
    track_view(7, t("/x\nview user=999"))
    out = capsys.readouterr().out
    assert out == "view user=7\n"


def test_downsample():
    assert downsample([1, 2, 3, 4, 10], 2) == [1, 5]
    assert downsample([7, 8], 5) == [7, 8]
    assert downsample([], 1) == []
    assert downsample([10**12] * 7, 3) == [10**12] * 3
    src = [1, 2]
    out = downsample(src, 2)
    assert out == src and out is not src


@pytest.mark.parametrize("pts,m", [([1], 0), ([1], -3), ([-1], 5), ([10**12 + 1], 1), ([1, 2, -1], 1)])
def test_downsample_refuses(pts, m):
    with pytest.raises(Exception):
        downsample(pts, m)
