
def _codes(text) -> list[int]:
    if isinstance(text, str):
        return [ord(ch) for ch in text]
    return [int(c) for c in text]


def _digits(n: int) -> list[int]:
    return [ord(ch) for ch in str(n)]


def audit_record(actor_id: int, action: int, note: list[int]) -> list[int]:
    if not isinstance(actor_id, int) or isinstance(actor_id, bool) or actor_id < 1:
        raise ValueError("actor_id must be an integer >= 1")
    if not isinstance(action, int) or isinstance(action, bool) or not (1 <= action <= 999):
        raise ValueError("action must be an integer in 1..999")
    out = _digits(actor_id) + [124] + _digits(action) + [124]
    for c in _codes(note):
        if c == 124:
            out.append(47)
        elif c < 32 or c == 127:
            out.append(63)
        else:
            out.append(c)
    return out


def chain(prev: int, record: list[int]) -> int:
    h = prev
    for c in _codes(record):
        h = (h * 131 + c) % 1000000007
    return h


def log_event(actor_id: int, action: int, note: list[int]) -> int:
    print(f"audit actor={actor_id} action={action}")
    return len(_codes(note))
