def rle_decode(s: list[int]) -> list[int]:
    out: list[int] = []
    i, n = 0, len(s)
    while i < n:
        j = i
        while j < n and 48 <= s[j] <= 57:
            j += 1
        digits = s[i:j]
        if not digits or digits[0] == 48 or len(digits) > 3:
            return [-1]
        count = int(bytes(digits).decode())
        if count < 1 or count > 999:
            return [-1]
        if j >= n:
            return [-1]
        c = s[j]
        if not (33 <= c <= 126) or 48 <= c <= 57:
            return [-1]
        out.extend([c] * count)
        i = j + 1
    return out
