from solution import metric_query, track_view, downsample
import pytest


def s(text):
    return [ord(ch) for ch in text]


def test_metric_query_examples():
    assert metric_query(s("http.p99")) == s('{name="http.p99"}')
    assert metric_query(s('a"b')) == s('{name="a\\"b"}')


def test_metric_query_lowercases_ascii_letters():
    assert metric_query(s("API.Latency")) == s('{name="api.latency"}')
    assert metric_query(s('A\\"Z@[`{')) == s('{name="a\\\\\\"z@[`{"}')


def test_metric_query_never_fails_on_odd_values():
    big = [2**63 - 1, -(2**63), 0, -1, 34, 92, 65]
    out = metric_query(big)
    assert out[:7] == s('{name="') and out[-2:] == s('"}')
    assert out[7:-2] == [2**63 - 1, -(2**63), 0, -1, 92, 34, 92, 92, 97]


def test_track_view_depth_and_log(capsys):
    assert track_view(4821, s("/shop//shoes/42/")) == 3
    line = capsys.readouterr().out
    assert "view" in line and "4821" in line
    assert "shop" not in line


def test_track_view_odd_values(capsys):
    assert track_view(-(2**63), [2**63 - 1, 47, -5]) == 2
    assert track_view(1, []) == 0


def test_downsample():
    assert downsample([1, 2, 3, 4, 10], 2) == [1, 5]
    assert downsample([7, 8], 5) == [7, 8]
    with pytest.raises(ValueError):
        downsample([1], 0)
    with pytest.raises(ValueError):
        downsample([10**12 + 1], 5)
    with pytest.raises(ValueError):
        downsample([-1], 5)
