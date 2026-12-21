import pytest
from solution import audit_record, chain, log_event


def t(s):
    return [ord(c) for c in s]


def test_audit_examples():
    assert audit_record(15, 7, t("ok|done")) == t("15|7|ok/done")
    assert audit_record(15, 7, t("a\nb")) == t("15|7|a?b")


def test_audit_sanitizes_all_controls_and_keeps_others():
    note = [0, 31, 127, 124, 32, 128, 1114111, 47]
    rec = audit_record(1, 999, note)
    assert rec == t("1|999|") + [63, 63, 63, 47, 32, 128, 1114111, 47]
    assert rec.count(124) == 2
    assert all(not (c < 32 or c == 127) for c in rec)


@pytest.mark.parametrize("a,b", [(0, 1), (-5, 1), (1, 0), (1, 1000), (1, -1)])
def test_audit_rejects_bad_calls(a, b):
    with pytest.raises(ValueError):
        audit_record(a, b, t("x"))


def test_audit_pure(capsys):
    audit_record(2, 3, t("x"))
    chain(0, t("x"))
    assert capsys.readouterr().out == ""


def test_chain():
    assert chain(0, t("ab")) == 12805
    assert chain(5, []) == 5
    assert chain(1000000006, [1114111] * 50) < 1000000007


def test_log_event(capsys):
    assert log_event(15, 7, t("hello")) == 5
    assert capsys.readouterr().out == "audit actor=15 action=7\n"
    assert log_event(1, 1, []) == 0
