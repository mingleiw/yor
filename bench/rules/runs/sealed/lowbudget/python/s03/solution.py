MODULUS = 1000000007
PIPE, SLASH, QUESTION = 124, 47, 63


def _codes(text) -> list[int]:
    # Accept a str as well as a list of codes; text is a list of character codes.
    return [ord(ch) for ch in text] if isinstance(text, str) else list(text)


def _sanitized_code(c: int) -> int:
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
    head = [ord(ch) for ch in f"{actor_id}|{action}|"]
    return head + [_sanitized_code(c) for c in _codes(note)]


def chain(prev: int, record: list[int]) -> int:
    h = prev
    for c in _codes(record):
        h = (h * 131 + c) % MODULUS
    return h


def log_event(actor_id: int, action: int, note: list[int]) -> int:
    # The note's text is never logged: it may hold personal data or forged log lines.
    print(f"audit actor={actor_id} action={action}")
    return len(note)
