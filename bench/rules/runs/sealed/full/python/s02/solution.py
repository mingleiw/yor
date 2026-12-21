"""API key checks for the Authorization header (see SPEC.md and RULES.md)."""

_BEARER_PREFIX = [ord(c) for c in "Bearer "]
_KEY_CHARS = frozenset(
    ord(c)
    for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_."
)


def _as_codes(value) -> list:
    # The spec's examples are written as strings; accept those as character codes.
    if isinstance(value, str):
        return [ord(c) for c in value]
    return list(value)


def _bytes_out_of_range(values: list) -> int:
    # Accumulate without branching per byte; returns 1 if any value is not an int in 0..255.
    bad = 0
    for v in values:
        if type(v) is not int:
            return 1
        bad |= (v < 0) | (v > 255)
    return int(bad)


def _differs(stored: list[int], given: list[int]) -> int:
    # Constant-time with respect to where the first difference is: always walks all of
    # `given`, never stops early, never branches on a stored byte. `stored` is non-empty.
    diff = len(stored) ^ len(given)
    n = len(stored)
    for i, g in enumerate(given):
        diff |= g ^ stored[i % n]
    return int(diff != 0)


def key_status(current: list[int], previous: list[int], given: list[int]) -> int:
    current, previous, given = _as_codes(current), _as_codes(previous), _as_codes(given)
    if len(current) == 0 or len(previous) == 0:
        raise ValueError("stored keys must be non-empty")
    bad = _bytes_out_of_range(current) | _bytes_out_of_range(previous) | _bytes_out_of_range(given)
    if bad:
        raise ValueError("key values must be integers in 0..255")
    # Compare against both keys every time, then combine without short-circuiting.
    matches_current = 1 - _differs(current, given)
    matches_previous = 1 - _differs(previous, given)
    return matches_current * 1 + (1 - matches_current) * matches_previous * 2


def parse_bearer(header: list[int]) -> list[int]:
    is_text = isinstance(header, str)
    try:
        codes = _as_codes(header)
    except Exception:
        return []
    prefix_len = len(_BEARER_PREFIX)
    if len(codes) <= prefix_len or codes[:prefix_len] != _BEARER_PREFIX:
        return []
    key = codes[prefix_len:]
    for c in key:
        if type(c) is not int or c not in _KEY_CHARS:
            return []
    if is_text:
        return "".join(chr(c) for c in key)
    return key


def check_header(current: list[int], previous: list[int], header: list[int]) -> int:
    key = parse_bearer(header)
    if len(key) == 0:
        return -1
    return key_status(current, previous, key)
