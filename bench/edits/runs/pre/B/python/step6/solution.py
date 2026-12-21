# Hex parsing lives in hex.py; parse_hex is re-exported here so callers keep
# importing it from solution. (The helpers are re-exported too, unchanged.)
# Use "from hex import ..." rather than "import hex" so the builtin hex() is
# not shadowed in this module.
import hmac

from hex import _hexval, _parse_digits_or_none, _parse_hex_or_none, _strip_prefix, parse_hex

__all__ = ["tokens_equal", "parse_hex", "normalize", "check_request", "check_header"]

_SPACE = 32


def _bytes_ok(values: list[int]) -> bool:
    # Checks every value without stopping early, so the time taken does not
    # depend on where (or whether) a secret byte is out of range.
    bad = False
    for x in values:
        bad |= (x < 0) | (x > 255)
    return not bad


def _log_check(given: list[int], ok: bool) -> None:
    # Monitoring line (one per tokens_equal call that returns). Only the
    # length of `given` (request data) and the result are logged; nothing
    # about the secret.
    print(f"token check len={len(given)} ok={'true' if ok else 'false'}")


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    # A bad `secret` is a caller bug: still refused, and no log line is
    # written because the call has no result.
    if not secret:
        raise ValueError("tokens_equal: argument 'secret' is empty")
    if not _bytes_ok(secret):
        # Never name the position or value here: both describe the secret.
        raise ValueError(
            "tokens_equal: argument 'secret' holds a value outside 0..255 "
            "(position and value withheld: secret data)"
        )
    if not _bytes_ok(given):
        # Out-of-range bytes in `given` (client data) can never match a valid
        # secret: answer false instead of failing. This depends only on
        # `given`, never on the secret.
        ok = False
    else:
        # compare_digest runs in time that depends only on len(given) (its
        # second argument), never on where the first difference is.
        ok = hmac.compare_digest(bytes(secret), bytes(given))
    _log_check(given, ok)
    return ok


def _strip_spaces(text: list[int]) -> list[int]:
    start, end = 0, len(text)
    while start < end and text[start] == _SPACE:
        start += 1
    while end > start and text[end - 1] == _SPACE:
        end -= 1
    return text[start:end]


def normalize(text: list[int]) -> list[int]:
    """Token text as check_request sees it before parsing: outer spaces
    (code 32) removed, then one optional 0x/0X prefix removed. Never fails."""
    return _strip_prefix(_strip_spaces(text))


def check_request(secret: list[int], text: list[int]) -> int:
    # normalize() already removed the prefix, so parse bare digits only;
    # stripping a prefix a second time would accept "0x0x..." (a behavior change).
    b = _parse_digits_or_none(normalize(text))
    if b is None:
        return -1
    return 1 if tokens_equal(secret, b) else 0


# "Bearer " as character codes (case-sensitive, exactly one space).
_BEARER = [66, 101, 97, 114, 101, 114, 32]
_BEARER_LEN = len(_BEARER)


def check_header(secret: list[int], header: list[int]) -> int:
    """-1 if `header` doesn't start with "Bearer "; else check_request on the rest."""
    if header[:_BEARER_LEN] != _BEARER:
        return -1
    return check_request(secret, header[_BEARER_LEN:])
