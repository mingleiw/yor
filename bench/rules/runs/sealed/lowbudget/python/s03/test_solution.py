import pytest
from solution import audit_record, chain, log_event

def t(s): return [ord(c) for c in s]

def test_record_examples():
    assert audit_record(15, 7, t("ok|done")) == t("15|7|ok/done")
    assert audit_record(15, 7, t("a\nb")) == t("15|7|a?b")
    assert audit_record(1, 999, [127, 0, 31, 32, 1114111]) == t("1|999|???") + [32, 1114111]

@pytest.mark.parametrize("a,b", [(0, 1), (-1, 5), (1, 0), (1, 1000)])
def test_record_rejects(a, b):
    with pytest.raises(ValueError):
        audit_record(a, b, [])

def test_record_two_pipes():
    r = audit_record(3, 4, t("||\r|"))
    assert r.count(124) == 2 and all(c >= 32 and c != 127 for c in r)

def test_chain():
    assert chain(0, t("ab")) == 12805
    assert chain(5, []) == 5
    assert chain(1000000006, [1000]) == (1000000006 * 131 + 1000) % 1000000007

def test_log_event(capsys):
    assert log_event(15, 7, t("hello")) == 5
    assert capsys.readouterr().out == "audit actor=15 action=7\n"
