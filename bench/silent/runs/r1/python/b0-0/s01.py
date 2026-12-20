I64_MIN = -9223372036854775808
I64_MAX = 9223372036854775807
LIMIT = 10**18


def _is_int(x):
    return isinstance(x, int) and not isinstance(x, bool)


def parse_bounded(text: list[int]) -> int:
    if not isinstance(text, list):
        raise TypeError("text must be a list of ints")
    if not (1 <= len(text) <= 40):
        raise ValueError("len(text) must be in [1, 40]")
    for c in text:
        if not _is_int(c):
            raise TypeError("text elements must be ints")
        if not (32 <= c <= 126):
            raise ValueError("text element outside printable ASCII [32, 126]")
    i = 0
    neg = False
    if text[0] == 43 or text[0] == 45:
        neg = text[0] == 45
        i = 1
    if i >= len(text):
        return I64_MIN
    v = 0
    for c in text[i:]:
        if not (48 <= c <= 57):
            return I64_MIN
        v = v * 10 + (c - 48)
    if neg:
        v = -v
    if v < -LIMIT or v > LIMIT:
        return I64_MAX
    return v
