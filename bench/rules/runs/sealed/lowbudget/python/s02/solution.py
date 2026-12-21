_PREFIX = [ord(c) for c in "Bearer "]
_KEY_CHARS = frozenset(
    ord(c)
    for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
)


def _out_of_byte_range(values: list[int]) -> int:
    # Non-zero if any value is outside 0..255; no branch on the values themselves.
    bad = 0
    for v in values:
        bad |= v >> 8  # non-zero for v > 255 and for any negative v
    return bad


def _diff(stored: list[int], given: list[int]) -> int:
    # Zero iff equal. Constant time in the content: no early exit, no branch on bytes.
    n = len(stored)
    diff = n ^ len(given)
    for i in range(len(given)):
        diff |= given[i] ^ stored[i % n]
    return diff


def key_status(current: list[int], previous: list[int], given: list[int]) -> int:
    if len(current) == 0 or len(previous) == 0:
        raise ValueError("stored keys must be non-empty")
    bad = (
        _out_of_byte_range(current)
        | _out_of_byte_range(previous)
        | _out_of_byte_range(given)
    )
    if bad != 0:
        raise ValueError("key values must be in 0..255")
    is_current = int(_diff(current, given) == 0)
    is_previous = int(_diff(previous, given) == 0)
    # 1 if current matches, else 2 if previous matches, else 0 (arithmetic, no branch).
    return is_current + (1 - is_current) * is_previous * 2


def parse_bearer(header: list[int]) -> list[int]:
    p = len(_PREFIX)
    if len(header) <= p or header[:p] != _PREFIX:
        return []
    key = header[p:]
    for c in key:
        if c not in _KEY_CHARS:
            return []
    return list(key)


def check_header(current: list[int], previous: list[int], header: list[int]) -> int:
    key = parse_bearer(header)
    if key == []:
        return -1
    return key_status(current, previous, key)
