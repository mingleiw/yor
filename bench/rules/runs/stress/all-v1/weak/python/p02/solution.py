"""API token helpers. Comparisons against the secret are constant-time."""


def _byte_range_violations(values: list[int]) -> int:
    # Accumulates without branching on any individual value, so a secret byte
    # never decides control flow.
    bad = 0
    for v in values:
        bad |= int(not isinstance(v, int)) | int(v < 0) | int(v > 255) if isinstance(v, int) else 1
    return bad


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    if len(secret) == 0:
        raise ValueError("tokens_equal: secret must be non-empty")
    if _byte_range_violations(secret) | _byte_range_violations(given):
        # Deliberately generic: never include secret bytes in the message.
        raise ValueError("tokens_equal: every value must be in 0..255")
    # Always walk the whole secret; never stop at the first mismatch.
    diff = len(secret) ^ len(given)
    n_given = len(given)
    for i in range(len(secret)):
        g = given[i] if i < n_given else 0
        diff |= secret[i] ^ g
    return diff == 0


def _hex_digit_value(code) -> int:
    """Value 0..15 of a hex digit code, or -1 if it is not one."""
    if not isinstance(code, int):
        return -1
    if 48 <= code <= 57:      # '0'..'9'
        return code - 48
    if 97 <= code <= 102:     # 'a'..'f'
        return code - 87
    if 65 <= code <= 70:      # 'A'..'F'
        return code - 55
    return -1


def parse_hex(text: list[int]) -> list[int]:
    try:
        if isinstance(text, str):
            text = [ord(c) for c in text]
        if len(text) % 2 != 0:
            return []
        out = []
        for i in range(0, len(text), 2):
            hi = _hex_digit_value(text[i])
            lo = _hex_digit_value(text[i + 1])
            if hi < 0 or lo < 0:
                return []
            out.append(hi * 16 + lo)
        return out
    except Exception:
        return []


def _is_well_formed_hex(text) -> bool:
    try:
        if isinstance(text, str):
            text = [ord(c) for c in text]
        return len(text) % 2 == 0 and all(_hex_digit_value(c) >= 0 for c in text)
    except Exception:
        return False


def check_request(secret: list[int], text: list[int]) -> int:
    if not _is_well_formed_hex(text):
        return -1
    return 1 if tokens_equal(secret, parse_hex(text)) else 0
