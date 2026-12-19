def csv_fields(s: list[int]) -> list[int]:
    n = len(s)
    out = []
    R = 0
    first_count = None
    i = 0
    while i < n:
        c = s[i]
        if c == 10:
            i += 1
            continue
        if c == 13:
            if i + 1 < n and s[i + 1] == 10:
                i += 2
                continue
            return [-1, i]
        # parse a record starting at i
        lengths = []
        while True:
            if i < n and s[i] == 34:
                j = i + 1
                length = 0
                while True:
                    if j >= n:
                        return [-1, n]
                    if s[j] == 34:
                        if j + 1 < n and s[j + 1] == 34:
                            length += 1
                            j += 2
                        else:
                            j += 1
                            break
                    else:
                        length += 1
                        j += 1
            else:
                j = i
                while j < n and s[j] not in (44, 10, 13):
                    if s[j] == 34:
                        return [-1, j]
                    j += 1
                length = j - i
            lengths.append(length)
            # terminator at j
            if j >= n:
                lb = n
                nxt = n
                break
            t = s[j]
            if t == 44:
                i = j + 1
                continue
            if t == 10:
                lb = j
                nxt = j + 1
                break
            if t == 13:
                if j + 1 < n and s[j + 1] == 10:
                    lb = j
                    nxt = j + 2
                    break
                return [-1, j]
            return [-1, j]
        if first_count is None:
            first_count = len(lengths)
        elif len(lengths) != first_count:
            return [-1, lb]
        R += 1
        out.append(len(lengths))
        out.extend(lengths)
        i = nxt
    return [R] + out
