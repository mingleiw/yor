"""Hex parsing for request text (lists of character codes)."""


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
    return _parse_digits_or_none(_strip_prefix(text))


def _parse_digits_or_none(digits: list[int]) -> list[int] | None:
    """Bytes of bare hex digits (no prefix allowed), else None."""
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
