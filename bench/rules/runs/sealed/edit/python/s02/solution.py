_KEY_CHARS = set(b"abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_.")
_SCHEME = list(b"bearer")
_SPACE = ord(" ")


def _diff(stored: list[int], given: list[int]) -> int:
    # every byte of `given` is compared, whatever the stored key holds
    d = len(stored) ^ len(given)
    for i in range(len(given)):
        a = stored[i] if i < len(stored) else 256
        d |= a ^ given[i]
    return d


def _check_bytes(name: str, key: list[int]) -> None:
    for i, x in enumerate(key):
        if not 0 <= x <= 255:
            # stored keys are never echoed; for `given` the bad value is shown
            # (it is not a byte, so it cannot be part of a stored key)
            detail = f" (value {x})" if name == "given" else ""
            raise ValueError(f"{name} key holds a value that is not a byte at position {i}{detail}")


def key_status(current: list[int], previous: list[int], given: list[int]) -> int:
    if not current:
        raise ValueError("current key is empty")
    if not previous:
        raise ValueError("previous key is empty")
    _check_bytes("current", current)
    _check_bytes("previous", previous)
    _check_bytes("given", given)
    # always compare against both keys, over the whole key: constant time by rule
    is_current = _diff(current, given) == 0
    is_previous = _diff(previous, given) == 0
    return 1 if is_current else (2 if is_previous else 0)


def _ascii_lower(c: int) -> int:
    return c + 32 if 65 <= c <= 90 else c


def parse_bearer(header: list[int]) -> list[int]:
    if len(header) < 8 or header[6] != _SPACE:
        return []
    if [_ascii_lower(c) for c in header[:6]] != _SCHEME:
        return []
    key = header[7:]
    if all(c in _KEY_CHARS for c in key):
        return key
    return []


def check_header(current: list[int], previous: list[int], header: list[int]) -> int:
    key = parse_bearer(header)
    if not key:
        return -1
    return key_status(current, previous, key)
