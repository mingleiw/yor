def utf16_count(u: list[int]) -> int:
    n = len(u)
    i = 0
    count = 0
    while i < n:
        c = u[i]
        if 0xD800 <= c <= 0xDBFF:
            if i + 1 < n and 0xDC00 <= u[i + 1] <= 0xDFFF:
                count += 1
                i += 2
                continue
            return -1
        if 0xDC00 <= c <= 0xDFFF:
            return -1
        count += 1
        i += 1
    return count
