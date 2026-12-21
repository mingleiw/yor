import pytest
from solution import audit_record, chain, log_event


def s(text):
    return [ord(c) for c in text]


def test_audit_record_examples():
    assert audit_record(15, 7, s("ok")) == s("15|007|ok")
    assert audit_record(15, 7, s("ok|done")) == s("15|007|ok/done")
    assert audit_record(15, 7, s("a\nb")) == s("15|007|a?b")
    assert audit_record(1, 999, [127, 0, 31, 32, 0x1F600]) == s("1|999|???") + [32, 0x1F600]


def test_audit_record_truncates_before_replacing():
    rec = audit_record(2, 42, [124] * 200)
    assert rec == s("2|042|") + [47] * 120
    assert rec.count(124) == 2


@pytest.mark.parametrize("a,b", [(0, 1), (-1, 5), (1, 0), (1, 1000), (1, -3)])
def test_audit_record_rejects_bad_calls(a, b):
    with pytest.raises(ValueError):
        audit_record(a, b, s("x"))


def test_audit_record_pure(capsys):
    audit_record(3, 3, s("secret"))
    chain(0, s("secret"))
    assert capsys.readouterr().out == ""


def test_chain():
    assert chain(5, []) == 655
    assert chain(0, s("ab")) == (12805 * 131 + 2) % 1000000007
    assert chain(7, s("xyz")) == chain(7, s("xyz"))


def test_log_event(capsys):
    assert log_event(15, 7, s("hello")) == 5
    out = capsys.readouterr().out
    assert out == "audit actor=15 action=7\n"
    assert "hello" not in out
