def rle_encode(s: list[int]) -> list[int]:
    for c in s:
        if not isinstance(c, int) or c < 33 or c > 126 or 48 <= c <= 57:
            return [-1]
    out: list[int] = []
    i, n = 0, len(s)
    while i < n:
        j = i
        while j < n and s[j] == s[i]:
            j += 1
        run = j - i
        if run > 1:
            out.extend(ord(ch) for ch in str(run))
        out.append(s[i])
        i = j
    return out
