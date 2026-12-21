# Byte comparisons against the secret are written without early exits or branches on
# secret bytes. Python cannot guarantee true constant time; this is best effort.
import hmac


def _first_bad_index(values: list[int]) -> int:
    """Index of the first value that is not an int in 0..255, or -1 if all are fine."""
    for i, v in enumerate(values):
        if type(v) is not int or v & ~0xFF:
            return i
    return -1


def _has_bad_secret_value(secret: list[int]) -> bool:
    """True if any secret value is not an int in 0..255 (no per-value branch on the data)."""
    bad = 0
    for v in secret:
        if type(v) is not int:  # type check only; does not look at the value
            return True
        bad |= v & ~0xFF  # non-zero for anything outside 0..255, negatives included
    return bad != 0


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    # Error messages never include secret bytes or where in the secret a bad value is.
    if len(secret) == 0:
        raise ValueError("tokens_equal: argument 'secret' must not be empty")
    if _has_bad_secret_value(secret):
        raise ValueError(
            "tokens_equal: argument 'secret' holds a value outside 0..255 "
            "(secret contents are not shown)"
        )
    bad = _first_bad_index(given)
    if bad >= 0:
        raise ValueError(
            f"tokens_equal: argument 'given' at position {bad} holds {given[bad]!r}, "
            f"not an int in 0..255; given = {given!r} (secret not shown)"
        )
    # A length mismatch is decided without looking at any secret byte.
    if len(given) != len(secret):
        return False
    # hmac.compare_digest compares the whole buffer in C with no early exit.
    return hmac.compare_digest(bytes(given), bytes(secret))


def _hex_digit_value(code: int) -> int:
    """Value 0..15 of a hex digit code, or -1 if the code is not a hex digit."""
    if type(code) is not int:
        return -1
    if 48 <= code <= 57:  # 0-9
        return code - 48
    if 97 <= code <= 102:  # a-f
        return code - 87
    if 65 <= code <= 70:  # A-F
        return code - 55
    return -1


def _without_hex_prefix(text: list[int]) -> list[int]:
    """`text` with one leading `0x` / `0X` removed, if present."""
    if len(text) >= 2 and text[0] == 48 and text[1] in (120, 88):  # '0', 'x' / 'X'
        return text[2:]
    return text


def _digits_to_bytes(digits: list[int]) -> list[int] | None:
    """Bytes of a bare hex digit string, or None if it is not well formed."""
    if len(digits) % 2 != 0:
        return None
    out = []
    for i in range(0, len(digits), 2):
        hi = _hex_digit_value(digits[i])
        lo = _hex_digit_value(digits[i + 1])
        if hi < 0 or lo < 0:
            return None
        out.append(hi * 16 + lo)
    return out


def parse_hex(text: list[int]) -> list[int]:
    parsed = _digits_to_bytes(_without_hex_prefix(text))
    return [] if parsed is None else parsed


def check_request(secret: list[int], text: list[int]) -> int:
    parsed = _digits_to_bytes(_without_hex_prefix(text))
    if parsed is None:
        return -1
    return 1 if tokens_equal(secret, parsed) else 0
