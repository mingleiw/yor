def utf8_count(b: list[int]) -> int:
    n = len(b)
    i = 0
    count = 0
    while i < n:
        c = b[i]
        if c < 0 or c > 255:
            return -1
        if c < 0x80:
            i += 1
            count += 1
            continue
        if 0xC0 <= c <= 0xDF:
            need, cp, lo = 1, c & 0x1F, 0x80
        elif 0xE0 <= c <= 0xEF:
            need, cp, lo = 2, c & 0x0F, 0x800
        elif 0xF0 <= c <= 0xF7:
            need, cp, lo = 3, c & 0x07, 0x10000
        else:
            return -1
        if i + need >= n:
            return -1
        for k in range(1, need + 1):
            d = b[i + k]
            if d < 0 or d > 255 or (d & 0xC0) != 0x80:
                return -1
            cp = (cp << 6) | (d & 0x3F)
        if cp < lo or cp > 0x10FFFF or 0xD800 <= cp <= 0xDFFF:
            return -1
        i += need + 1
        count += 1
    return count
