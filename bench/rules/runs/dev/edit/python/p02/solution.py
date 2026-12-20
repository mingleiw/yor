def tokens_equal(secret: list[int], given: list[int]) -> bool:
    if not secret:
        raise ValueError("tokens_equal: secret is empty")
    for i, x in enumerate(secret):
        if not 0 <= x <= 255:
            # The value itself is part of the secret, so only its position is reported.
            raise ValueError(
                f"tokens_equal: secret[{i}] is not a byte (0..255); "
                f"secret length {len(secret)}, given length {len(given)}"
            )
    for i, x in enumerate(given):
        if not 0 <= x <= 255:
            raise ValueError(
                f"tokens_equal: given[{i}] = {x} is not a byte (0..255); "
                f"secret length {len(secret)}, given length {len(given)}"
            )
    # Constant time: always walk all of `given`, never stop at the first mismatch.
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


def _without_prefix(text: list[int]) -> list[int]:
    if len(text) >= 2 and text[0] == 48 and text[1] in (120, 88):  # "0x" / "0X"
        return text[2:]
    return text


def _hex_bytes_or_none(text: list[int]) -> list[int] | None:
    """Bytes of a well-formed hex string (optional 0x/0X prefix), or None if malformed."""
    digits = _without_prefix(text)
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
    b = _hex_bytes_or_none(text)
    return [] if b is None else b


def check_request(secret: list[int], text: list[int]) -> int:
    b = _hex_bytes_or_none(text)
    if b is None:
        return -1
    return 1 if tokens_equal(secret, b) else 0
