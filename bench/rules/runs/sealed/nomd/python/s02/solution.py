
_PREFIX = [ord(c) for c in "Bearer "]
_KEY_CHARS = frozenset(
    ord(c)
    for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
)


def _equal(a: list[int], b: list[int]) -> bool:
    # Same length and same value at every position. The loop always walks the
    # whole of `a` so the time taken does not depend on where a mismatch is.
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a, b):
        diff |= 0 if x == y else 1
    return diff == 0


def key_status(current: list[int], previous: list[int], given: list[int]) -> int:
    if _equal(current, given):
        return 1
    if _equal(previous, given):
        return 2
    return 0


def parse_bearer(header: list[int]) -> list[int]:
    n = len(_PREFIX)
    if len(header) <= n:
        return []
    if list(header[:n]) != _PREFIX:
        return []
    key = list(header[n:])
    for c in key:
        if c not in _KEY_CHARS:
            return []
    return key


def check_header(current: list[int], previous: list[int], header: list[int]) -> int:
    key = parse_bearer(header)
    if key == []:
        return -1
    return key_status(current, previous, key)
