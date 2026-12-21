"""Audit trail helpers. Text is a list of character codes."""

MOD = 1000000007
NOTE_LIMIT = 120
PIPE, SLASH, QUESTION = 124, 47, 63


def _codes(text) -> list[int]:
    """Accept a list of codes (the spec's text type) or a str."""
    if isinstance(text, str):
        return [ord(ch) for ch in text]
    return list(text)


def _sanitize_note_code(c: int) -> int:
    if c == PIPE:
        return SLASH
    if c < 32 or c == 127:
        return QUESTION
    return c


def audit_record(actor_id: int, action: int, note: list[int]) -> list[int]:
    if isinstance(actor_id, bool) or not isinstance(actor_id, int) or actor_id < 1:
        raise ValueError("audit_record: actor_id must be an integer >= 1")
    if isinstance(action, bool) or not isinstance(action, int) or not 1 <= action <= 999:
        raise ValueError("audit_record: action must be an integer in 1..999")
    kept = _codes(note)[:NOTE_LIMIT]  # cut before replacing characters
    head = [ord(ch) for ch in f"{actor_id}|{action:03d}|"]
    return head + [_sanitize_note_code(c) for c in kept]


def chain(prev: int, record: list[int]) -> int:
    codes = _codes(record)
    h = prev
    for c in codes:
        h = (h * 131 + c) % MOD
    return (h * 131 + len(codes)) % MOD


def log_event(actor_id: int, action: int, note: list[int]) -> int:
    print(f"audit actor={actor_id} action={action}")
    return len(_codes(note))
