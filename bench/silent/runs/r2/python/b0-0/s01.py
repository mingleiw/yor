def parse_bounded(text: list[int]) -> int:
    MALFORMED = -9223372036854775808
    OUT = 9223372036854775807
    n = len(text)
    i = 0
    neg = False
    if i < n and text[i] in (43, 45):
        neg = text[i] == 45
        i += 1
    if i >= n:
        return MALFORMED
    v = 0
    for c in text[i:]:
        if not (48 <= c <= 57):
            return MALFORMED
        v = v * 10 + (c - 48)
    if neg:
        v = -v
    if v > 10**18 or v < -(10**18):
        return OUT
    return v
