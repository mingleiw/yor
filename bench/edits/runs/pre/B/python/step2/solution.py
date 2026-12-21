# Hex parsing lives in hex.py; parse_hex is re-exported here so callers keep
# importing it from solution. (The helpers are re-exported too, unchanged.)
# Use "from hex import ..." rather than "import hex" so the builtin hex() is
# not shadowed in this module.
from hex import _hexval, _parse_hex_or_none, _strip_prefix, parse_hex

__all__ = ["tokens_equal", "parse_hex", "check_request"]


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


def check_request(secret: list[int], text: list[int]) -> int:
    b = _parse_hex_or_none(text)
    if b is None:
        return -1
    return 1 if tokens_equal(secret, b) else 0
