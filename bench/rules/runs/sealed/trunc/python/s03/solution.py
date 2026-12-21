MOD = 1000000007
PIPE = 124
SLASH = 47
QUESTION = 63


def _digits(n: int) -> list[int]:
    return [ord(ch) for ch in str(n)]


def _sanitize_code(c: int) -> int:
    if c == PIPE:
        return SLASH
    if c < 32 or c == 127:
        return QUESTION
    return c


def audit_record(actor_id: int, action: int, note: list[int]) -> list[int]:
    if isinstance(actor_id, bool) or not isinstance(actor_id, int) or actor_id < 1:
        raise ValueError(f"invalid actor_id: {actor_id!r}")
    if isinstance(action, bool) or not isinstance(action, int) or not (1 <= action <= 999):
        raise ValueError(f"invalid action: {action!r}")
    return _digits(actor_id) + [PIPE] + _digits(action) + [PIPE] + [_sanitize_code(c) for c in note]


def chain(prev: int, record: list[int]) -> int:
    h = prev
    for c in record:
        h = (h * 131 + c) % MOD
    return h


def log_event(actor_id: int, action: int, note: list[int]) -> int:
    # The note is user-typed text; it is deliberately kept out of the service log.
    print(f"audit actor={actor_id} action={action}")
    return len(note)
