def parse_int(s: list[int]) -> int:
    i, n = 0, len(s)
    while i < n and s[i] == 32:
        i += 1
    neg = False
    if i < n and s[i] in (43, 45):
        neg = s[i] == 45
        i += 1
    val = 0
    seen = False
    while i < n and 48 <= s[i] <= 57:
        seen = True
        val = val * 10 + (s[i] - 48)
        if val > 2147483648:
            val = 2147483648  # cap; already beyond both bounds
        i += 1
    if not seen:
        return 0
    if neg:
        val = -val
    return max(-2147483648, min(2147483647, val))
