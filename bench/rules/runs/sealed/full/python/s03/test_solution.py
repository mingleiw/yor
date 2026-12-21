import pytest

from solution import audit_record, chain, log_event


def t(s):
    return [ord(ch) for ch in s]


def test_audit_record_examples():
    assert audit_record(15, 7, t("ok|done")) == t("15|7|ok/done")
    assert audit_record(15, 7, t("a\nb")) == t("15|7|a?b")


def test_audit_record_sanitizes_all_controls_and_keeps_others():
    note = list(range(0, 32)) + [127, 124, 128, 1114111, 47, 63]
    rec = audit_record(1, 999, note)
    assert rec.count(124) == 2
    assert not any(c < 32 or c == 127 for c in rec)
    assert rec[len(t("1|999|")):] == [63] * 33 + [47, 128, 1114111, 47, 63]


def test_audit_record_empty_note():
    assert audit_record(1, 1, []) == t("1|1|")


@pytest.mark.parametrize("actor,action", [(0, 1), (-5, 1), (1, 0), (1, 1000), (1, -1)])
def test_audit_record_rejects_bad_calls(actor, action):
    with pytest.raises(ValueError):
        audit_record(actor, action, t("x"))


def test_audit_record_pure(capsys):
    audit_record(15, 7, t("secret"))
    chain(0, t("ab"))
    out = capsys.readouterr()
    assert out.out == "" and out.err == ""


def test_chain_examples():
    assert chain(0, t("ab")) == 12805
    assert chain(5, []) == 5
    assert chain(1000000006, [1114111] * 50) == chain(1000000006, [1114111] * 50)


def test_chain_matches_reference():
    h = 123
    rec = [5, 1114111, 0, 124]
    for c in rec:
        h = (h * 131 + c) % 1000000007
    assert chain(123, rec) == h


def test_log_event(capsys):
    assert log_event(15, 7, t("hello")) == 5
    out = capsys.readouterr()
    assert out.out == "audit actor=15 action=7\n"
    assert "hello" not in out.out + out.err
