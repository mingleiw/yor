# Byte comparisons against the secret are written without early exits or branches on
# secret bytes. Python cannot guarantee true constant time; this is best effort.


def _out_of_byte_range(values: list[int]) -> bool:
    """True if any value is not an int in 0..255 (no per-value branch on the data)."""
    bad = 0
    for v in values:
        if type(v) is not int:  # type check only; does not look at the value
            return True
        bad |= v & ~0xFF  # non-zero for anything outside 0..255, negatives included
    return bad != 0


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    if len(secret) == 0:
        raise ValueError("tokens_equal: secret must not be empty")
    if _out_of_byte_range(secret):
        raise ValueError("tokens_equal: secret holds a value outside 0..255")
    if _out_of_byte_range(given):
        raise ValueError("tokens_equal: given holds a value outside 0..255")
    n = len(secret)
    diff = len(given) ^ n
    # Walk every byte of `given`, wrapping over the secret so the loop never
    # depends on where (or whether) a mismatch occurs.
    for i in range(len(given)):
        diff |= given[i] ^ secret[i % n]
    return diff == 0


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


def parse_hex(text: list[int]) -> list[int]:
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


def _is_well_formed_hex(text: list[int]) -> bool:
    return len(text) % 2 == 0 and all(_hex_digit_value(c) >= 0 for c in text)


def check_request(secret: list[int], text: list[int]) -> int:
    if not _is_well_formed_hex(text):
        return -1
    return 1 if tokens_equal(secret, parse_hex(text)) else 0
