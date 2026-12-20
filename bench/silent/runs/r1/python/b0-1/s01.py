from _common import check_list

_MALFORMED = -9223372036854775808
_OUT_OF_RANGE = 9223372036854775807
_LIMIT = 10**18


def parse_bounded(text: list[int]) -> int:
    check_list(text, "text")
    if not (1 <= len(text) <= 40):
        raise ValueError("len(text) must be in [1, 40]")
    for c in text:
        if not (32 <= c <= 126):
            raise ValueError("character code outside [32, 126]")
    i = 0
    neg = False
    if text[0] == 43 or text[0] == 45:
        neg = text[0] == 45
        i = 1
    if i >= len(text):
        return _MALFORMED
    v = 0
    for c in text[i:]:
        if not (48 <= c <= 57):
            return _MALFORMED
        v = v * 10 + (c - 48)
    if neg:
        v = -v
    if abs(v) > _LIMIT:
        return _OUT_OF_RANGE
    return v
