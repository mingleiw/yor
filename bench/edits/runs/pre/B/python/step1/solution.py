def _bytes_ok(values: list[int]) -> bool:
    # Checks every value without stopping early, so the time taken does not
    # depend on where (or whether) a secret byte is out of range.
    bad = False
    for x in values:
        bad |= (x < 0) | (x > 255)
    return not bad


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    if not secret:
        raise ValueError("empty secret")
    if not _bytes_ok(secret):
        raise ValueError("secret holds a value that is not a byte")
    if not _bytes_ok(given):
        raise ValueError("given holds a value that is not a byte")
    diff = len(secret) ^ len(given)
    for i in range(len(given)):
        a = secret[i] if i < len(secret) else 256
        diff |= a ^ given[i]
    return diff == 0


def _hexval(c: int) -> int:
    if 48 <= c <= 57:
        return c - 48
    if 97 <= c <= 102:
        return c - 87
    if 65 <= c <= 70:
        return c - 55
    return -1


def _strip_prefix(text: list[int]) -> list[int]:
    # An optional "0x" / "0X" in front of the hex digits.
    if len(text) >= 2 and text[0] == 48 and text[1] in (120, 88):
        return text[2:]
    return text


def _parse_hex_or_none(text: list[int]) -> list[int] | None:
    """Bytes of a well-formed hex string (optional 0x/0X prefix), else None."""
    digits = _strip_prefix(text)
    if len(digits) % 2:
        return None
    out = []
    for i in range(0, len(digits), 2):
        h, l = _hexval(digits[i]), _hexval(digits[i + 1])
        if h < 0 or l < 0:
            return None
        out.append(16 * h + l)
    return out


def parse_hex(text: list[int]) -> list[int]:
    out = _parse_hex_or_none(text)
    return [] if out is None else out


def check_request(secret: list[int], text: list[int]) -> int:
    b = _parse_hex_or_none(text)
    if b is None:
        return -1
    return 1 if tokens_equal(secret, b) else 0
