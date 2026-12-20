"""Recovery codes: lookup, parsing and redemption.

Lookups over stored codes are constant-time in the sense required by RULES.md:
every stored code is visited, and no Python-level branch depends on a stored
code's value (matches are folded into integer masks instead).
"""

_MIN_CODE = 0
_MAX_CODE = 999999
_USED = -1
_DIGIT_0 = 48  # '0'
_DIGIT_9 = 57  # '9'
_SEPARATORS = (32, 45)  # ' ' and '-'


def has_code(codes: list[int], attempt: int) -> bool:
    if not isinstance(codes, list) or len(codes) == 0:
        raise ValueError("codes must be a non-empty list")
    if not _is_int(attempt) or attempt < _MIN_CODE or attempt > _MAX_CODE:
        raise ValueError("attempt must be in 0..999999")
    bad = 0
    found = 0
    for code in codes:
        # Fold validity and equality into masks; never branch on a stored code.
        is_int = int(_is_int(code))
        value = code if is_int else 0  # branches only on type, not value
        bad |= (1 - is_int) | int(value < _USED) | int(value > _MAX_CODE)
        found |= int(value == attempt)
    if bad:
        # Deliberately does not mention which entry or its value.
        raise ValueError("codes contains an entry outside -1..999999")
    return found == 1


def parse_code(text: list[int]) -> int:
    chars = _as_char_codes(text)
    if chars is None:
        return -1
    if len(chars) == 6:
        digits = chars
    elif len(chars) == 7 and chars[3] in _SEPARATORS:
        digits = chars[:3] + chars[4:]
    else:
        return -1
    value = 0
    for ch in digits:
        if ch < _DIGIT_0 or ch > _DIGIT_9:
            return -1
        value = value * 10 + (ch - _DIGIT_0)
    return value


def redeem(codes: list[int], text: list[int]) -> list[int]:
    wanted = parse_code(text)
    # A failed parse (-1) must never match an already-used code (-1).
    usable = int(wanted >= _MIN_CODE)
    already = 0
    result = []
    for code in codes:
        hit = int(code == wanted) & usable & (1 - already)
        already |= hit
        # Branchless select: code when hit == 0, -1 when hit == 1.
        result.append(code - hit * (code + 1))
    return result


def _is_int(x) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _as_char_codes(text):
    """Return text as a list of ints, or None if it cannot be read that way."""
    if isinstance(text, str):
        return [ord(c) for c in text]
    if not isinstance(text, (list, tuple)):
        return None
    for ch in text:
        if not _is_int(ch):
            return None
    return list(text)
