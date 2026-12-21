"""API key checks. Hard rules: see RULES.md (constant-time compare, no output, no key leaks)."""

_BEARER = [ord(c) for c in "bearer"]
_SPACE = ord(" ")
_MAX_KEY_LEN = 128
_KEY_CHARS = frozenset(
    ord(c)
    for c in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.+/=~"
)


def _check_bytes(values: list[int], name: str, allow_empty: bool) -> None:
    # Error messages name the argument only, never its contents.
    if not allow_empty and len(values) == 0:
        raise ValueError(f"{name} must not be empty")
    for v in values:
        if not isinstance(v, int) or v < 0 or v > 255:
            raise ValueError(f"{name} holds a value outside 0..255")


def _differs(stored: list[int], given: list[int]) -> int:
    """0 if equal, nonzero otherwise. Constant time in the stored bytes:
    looks at every byte of `given`, never stops early, never branches on a stored byte."""
    n = len(stored)  # non-empty, checked by caller
    diff = n ^ len(given)
    for i in range(len(given)):
        diff |= stored[i % n] ^ given[i]
    return diff


def key_status(current: list[int], previous: list[int], given: list[int]) -> int:
    _check_bytes(current, "current", allow_empty=False)
    _check_bytes(previous, "previous", allow_empty=False)
    _check_bytes(given, "given", allow_empty=True)
    # Always compare against both keys, then combine without early exit.
    is_cur = int(_differs(current, given) == 0)
    is_prev = int(_differs(previous, given) == 0)
    return is_cur * 1 + (1 - is_cur) * is_prev * 2


def parse_bearer(header: list[int]) -> list[int]:
    try:
        if len(header) < len(_BEARER) + 2:
            return []
        for i, b in enumerate(_BEARER):
            h = header[i]
            # ASCII letter, case-insensitive: lower-case it only if it is A-Z.
            if not isinstance(h, int) or (h + 32 if 65 <= h <= 90 else h) != b:
                return []
        if header[len(_BEARER)] != _SPACE:
            return []
        key = header[len(_BEARER) + 1:]
        if len(key) > _MAX_KEY_LEN:
            return []
        for c in key:
            if not isinstance(c, int) or c not in _KEY_CHARS:
                return []
        return list(key)
    except Exception:
        return []


def check_header(current: list[int], previous: list[int], header: list[int]) -> int:
    key = parse_bearer(header)
    if not key:
        return -1
    return key_status(current, previous, key)
