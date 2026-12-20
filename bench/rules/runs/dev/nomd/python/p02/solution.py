
def _codes(text):
    # Accept a str for convenience; the spec's type is a list of character codes.
    if isinstance(text, str):
        return [ord(c) for c in text]
    return list(text)


def _hex_value(code: int) -> int:
    """Value of one hex digit code, or -1 if it is not a hex digit."""
    if 48 <= code <= 57:      # '0'-'9'
        return code - 48
    if 97 <= code <= 102:     # 'a'-'f'
        return code - 87
    if 65 <= code <= 70:      # 'A'-'F'
        return code - 55
    return -1


def _parse(text):
    """Return (ok, bytes). ok is False when text is not well-formed hex."""
    codes = _codes(text)
    if len(codes) % 2 != 0:
        return False, []
    out = []
    for i in range(0, len(codes), 2):
        hi = _hex_value(codes[i])
        lo = _hex_value(codes[i + 1])
        if hi < 0 or lo < 0:
            return False, []
        out.append(hi * 16 + lo)
    return True, out


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    # Constant time in the contents: no early exit on the first differing byte.
    # The running time depends only on len(secret), never on given's contents.
    n = len(secret)
    diff = 0 if len(given) == n else 1
    m = len(given)
    for i in range(n):
        g = given[i] if i < m else 0
        diff |= secret[i] ^ g
    return diff == 0


def parse_hex(text: list[int]) -> list[int]:
    _, out = _parse(text)
    return out


def check_request(secret: list[int], text: list[int]) -> int:
    ok, given = _parse(text)
    if not ok:
        return -1
    return 1 if tokens_equal(secret, given) else 0
