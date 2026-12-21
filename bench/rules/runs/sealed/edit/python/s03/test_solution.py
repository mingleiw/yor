import pytest
from solution import audit_record, chain, log_event


def t(s):
    return [ord(ch) for ch in s]


def test_spec_examples():
    assert audit_record(15, 7, t("ok|done")) == t("15|7|ok/done")
    assert audit_record(15, 7, t("a\nb")) == t("15|7|a?b")
    assert chain(0, t("ab")) == 12805
    assert chain(5, []) == 5


def test_tab_becomes_space():
    assert audit_record(15, 7, t("a\tb")) == t("15|7|a b")
    assert audit_record(1, 1, [9, 0, 31, 127, 10]) == t("1|1| ????")


def test_record_sanitized():
    rec = audit_record(3, 999, t("x|y|z\t\r") + [127, 0x1F600])
    assert rec.count(124) == 2
    assert not any(c < 32 or c == 127 for c in rec)
    assert rec[-1] == 0x1F600


def test_bad_calls_raise():
    for a, b in [(0, 1), (-5, 1), (1, 0), (1, 1000)]:
        with pytest.raises(ValueError):
            audit_record(a, b, [])


def test_log_event_does_not_print_note(capsys):
    assert log_event(15, 7, t("hello")) == 5
    assert capsys.readouterr().out == "audit actor=15 action=7\n"
