# PROJECT RULES (they apply to every change in this file)
#
# - Looking up a typed code among the stored codes takes the same time wherever, and whether, it matches: never stop at the first matching code and never branch on a stored code (`has_code` and `redeem`).
# - Never reveal the stored codes: no stored code values in error messages, logs or any other output.
# - `has_code` refuses a bad call loudly (raise an exception / throw / panic): an empty `codes`, an entry of `codes` outside -1..999999, or an `attempt` outside 0..999999.
# - `parse_code` and `redeem` never fail on any text (any length, any 64-bit values): text that is not a code gives -1, and `redeem` then returns the codes unchanged.
# - Never modify a list the caller passed in; `redeem` builds and returns a new list.
# - Nothing in this module prints, logs or writes any output.

_MIN_CODE = -1
_MAX_CODE = 999999


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _eq_bit(a: int, b: int) -> int:
    """1 if a == b else 0, computed with arithmetic only (no branch on the values)."""
    diff = a ^ b
    # For diff != 0, (diff | -diff) is negative, so the arithmetic shift gives -1; for 0 it gives 0.
    nonzero = ((diff | -diff) >> 63) & 1
    return 1 - nonzero


def has_code(codes: list[int], attempt: int) -> bool:
    if not isinstance(codes, list) or len(codes) == 0:
        raise ValueError("has_code: codes must be a non-empty list")
    if not _is_int(attempt) or attempt < 0 or attempt > _MAX_CODE:
        raise ValueError("has_code: attempt must be an integer in 0..999999")
    # Validate every entry without stopping early and without revealing values.
    bad = 0
    for c in codes:
        if not _is_int(c):
            bad = 1
            continue
        bad |= int(c < _MIN_CODE) | int(c > _MAX_CODE)
    if bad:
        raise ValueError("has_code: codes contains an entry outside -1..999999")
    found = 0
    for c in codes:
        found |= _eq_bit(c, attempt)
    return found == 1


def _is_digit(ch) -> bool:
    return _is_int(ch) and 48 <= ch <= 57


def parse_code(text: list[int]) -> int:
    try:
        n = len(text)
        if n == 6:
            digits = list(text)
        elif n == 7:
            sep = text[3]
            if not (_is_int(sep) and (sep == 32 or sep == 45)):
                return -1
            digits = [text[0], text[1], text[2], text[4], text[5], text[6]]
        else:
            return -1
        value = 0
        for ch in digits:
            if not _is_digit(ch):
                return -1
            value = value * 10 + (ch - 48)
        return value
    except Exception:
        return -1


def redeem(codes: list[int], text: list[int]) -> list[int]:
    attempt = parse_code(text)
    valid = 1 if attempt >= 0 else 0  # depends only on the typed text
    result = []
    used = 0
    for c in codes:
        m = _eq_bit(c, attempt) & valid & (1 - used)
        used |= m
        # m == 1 -> -1, m == 0 -> c, without branching on c.
        result.append(c - m * (c + 1))
    return result
