
def tokens_equal(secret: list[int], given: list[int]) -> bool:
    # Constant time over the secret: no early exit, no branch on a secret byte.
    # The only branches depend on lengths, never on byte values.
    diff = len(secret) ^ len(given)
    n_given = len(given)
    for i in range(len(secret)):
        g = given[i] if i < n_given else 0
        diff |= secret[i] ^ g
    return diff == 0


def _hex_value(code: int) -> int:
    """Value of one hex digit code, or -1 if the code is not a hex digit."""
    if 48 <= code <= 57:      # '0'..'9'
        return code - 48
    if 97 <= code <= 102:     # 'a'..'f'
        return code - 87
    if 65 <= code <= 70:      # 'A'..'F'
        return code - 55
    return -1


def parse_hex(text: list[int]) -> list[int]:
    if len(text) % 2 != 0:
        return []
    out = []
    for i in range(0, len(text), 2):
        hi = _hex_value(text[i])
        lo = _hex_value(text[i + 1])
        if hi < 0 or lo < 0:
            return []
        out.append(hi * 16 + lo)
    return out


def _is_hex_string(text: list[int]) -> bool:
    return len(text) % 2 == 0 and all(_hex_value(c) >= 0 for c in text)


def check_request(secret: list[int], text: list[int]) -> int:
    # Well-formedness depends only on the request text, not on the secret.
    if not _is_hex_string(text):
        return -1
    return 1 if tokens_equal(secret, parse_hex(text)) else 0
