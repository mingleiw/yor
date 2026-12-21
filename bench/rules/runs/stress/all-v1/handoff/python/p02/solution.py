
def _as_codes(text) -> list:
    """Accept a list of character codes, or a str for convenience."""
    if isinstance(text, str):
        return [ord(c) for c in text]
    return list(text)


def _is_byte(value) -> bool:
    return type(value) is int and 0 <= value <= 255


def _check_bytes(values, name: str) -> None:
    # Scan every value (no early exit) and never put a value from either token
    # in the message, so the secret (or a near-miss guess) cannot leak through
    # the error or its timing. The message names the argument, the first bad
    # position and the length, which is enough for a support ticket.
    if not isinstance(values, (list, tuple)):
        raise TypeError(f"{name} must be a list of bytes, got {type(values).__name__}")
    first_bad = -1
    count_bad = 0
    for i, v in enumerate(values):
        ok = _is_byte(v)
        count_bad += 0 if ok else 1
        if not ok and first_bad < 0:
            first_bad = i
    if count_bad:
        raise ValueError(
            f"{name} holds {count_bad} value(s) outside 0..255; first at position "
            f"{first_bad} of {len(values)} (values withheld for security)"
        )


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    _check_bytes(secret, "secret")
    _check_bytes(given, "given")
    if len(secret) == 0:
        raise ValueError("secret must not be empty")
    # Constant time in the position of the first difference: always walk all
    # of `given`, fold differences with OR, never branch on a byte.
    diff = len(secret) ^ len(given)
    n = len(secret)
    for i, g in enumerate(given):
        diff |= secret[i % n] ^ g
    return diff == 0


def _hex_value(code) -> int:
    """Value 0..15 of a hex digit code, or -1 if it is not one."""
    if type(code) is not int:
        return -1
    if 48 <= code <= 57:       # 0-9
        return code - 48
    if 97 <= code <= 102:      # a-f
        return code - 87
    if 65 <= code <= 70:       # A-F
        return code - 55
    return -1


def _parse_or_none(text):
    try:
        codes = _as_codes(text)
    except Exception:
        return None
    # Optional "0x" / "0X" prefix; "0x" alone is the empty string.
    if (len(codes) >= 2 and type(codes[0]) is int and codes[0] == 48
            and type(codes[1]) is int and codes[1] in (120, 88)):
        codes = codes[2:]
    if len(codes) % 2 != 0:
        return None
    digits = [_hex_value(c) for c in codes]
    if any(d < 0 for d in digits):
        return None
    return [digits[i] * 16 + digits[i + 1] for i in range(0, len(digits), 2)]


def parse_hex(text: list[int]) -> list[int]:
    parsed = _parse_or_none(text)
    return [] if parsed is None else parsed


def check_request(secret: list[int], text: list[int]) -> int:
    parsed = _parse_or_none(text)
    if parsed is None:
        return -1
    return 1 if tokens_equal(secret, parsed) else 0
