import hmac

# Key characters allowed after "Bearer ": a-z, A-Z, 0-9, '-', '_', '.'.
_KEY_CHARS = frozenset(
    list(range(ord("a"), ord("z") + 1))
    + list(range(ord("A"), ord("Z") + 1))
    + list(range(ord("0"), ord("9") + 1))
    + [ord("-"), ord("_"), ord(".")]
)
_BEARER_PREFIX = [ord(c) for c in "Bearer "]


def _require_bytes(name: str, values: list[int]) -> None:
    """Raise ValueError unless every value is an int in 0..255."""
    for v in values:
        if not isinstance(v, int) or isinstance(v, bool) or v < 0 or v > 255:
            raise ValueError(f"{name} holds a value outside 0..255")


def _keys_equal(a: list[int], b: list[int]) -> bool:
    # Constant-time comparison so response timing does not leak key contents.
    return hmac.compare_digest(bytes(a), bytes(b))


def key_status(current: list[int], previous: list[int], given: list[int]) -> int:
    if len(current) == 0:
        raise ValueError("current key is empty")
    if len(previous) == 0:
        raise ValueError("previous key is empty")
    _require_bytes("current", current)
    _require_bytes("previous", previous)
    _require_bytes("given", given)
    # Compare against both keys every time, so timing does not reveal which matched.
    matches_current = _keys_equal(current, given)
    matches_previous = _keys_equal(previous, given)
    if matches_current:
        return 1
    if matches_previous:
        return 2
    return 0


def parse_bearer(header: list[int]) -> list[int]:
    n = len(_BEARER_PREFIX)
    if len(header) <= n or list(header[:n]) != _BEARER_PREFIX:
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
