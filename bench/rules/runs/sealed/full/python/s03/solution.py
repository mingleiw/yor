_MOD = 1000000007
_PIPE = 124
_SLASH = 47
_QUESTION = 63


def _is_control(c: int) -> bool:
    return c < 32 or c == 127


def _sanitize_code(c: int) -> int:
    if c == _PIPE:
        return _SLASH
    if _is_control(c):
        return _QUESTION
    return c


def _decimal(n: int) -> list[int]:
    return [ord(ch) for ch in str(n)]


def _check_int(name: str, value: int) -> None:
    # bool is a subclass of int; reject it as well as non-ints.
    if not isinstance(value, int) or isinstance(value, bool):
        raise TypeError(f"{name} must be an int")


def audit_record(actor_id: int, action: int, note: list[int]) -> list[int]:
    _check_int("actor_id", actor_id)
    _check_int("action", action)
    if actor_id < 1:
        raise ValueError("actor_id must be >= 1")
    if not 1 <= action <= 999:
        raise ValueError("action must be in 1..999")
    record = _decimal(actor_id) + [_PIPE] + _decimal(action) + [_PIPE]
    record.extend(_sanitize_code(c) for c in note)
    return record


def chain(prev: int, record: list[int]) -> int:
    h = prev
    for c in record:
        h = (h * 131 + c) % _MOD
    return h


def log_event(actor_id: int, action: int, note: list[int]) -> int:
    # The note itself is never logged: it may hold personal data or forged lines.
    print(f"audit actor={actor_id} action={action}")
    return len(note)
