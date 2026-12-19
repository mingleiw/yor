def csv_fields(s: list[int]) -> list[int]:
    s = list(s)
    n = len(s)
    i = 0
    out = []
    nrec = 0
    nfirst = None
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
        lens = []
        while True:
            if i < n and s[i] == 34:
                i += 1
                ln = 0
                while True:
                    if i >= n:
                        return [-1, n]
                    if s[i] == 34:
                        if i + 1 < n and s[i + 1] == 34:
                            ln += 1
                            i += 2
                        else:
                            i += 1
                            break
                    else:
                        ln += 1
                        i += 1
                lens.append(ln)
                if i < n and s[i] not in (44, 10, 13):
                    return [-1, i]
            else:
                ln = 0
                while i < n and s[i] not in (44, 10, 13):
                    if s[i] == 34:
                        return [-1, i]
                    ln += 1
                    i += 1
                lens.append(ln)
            # terminator
            if i >= n:
                end_pos = n
                nxt = n
                break
            if s[i] == 44:
                i += 1
                continue
            if s[i] == 10:
                end_pos = i
                nxt = i + 1
                break
            # CR
            if i + 1 < n and s[i + 1] == 10:
                end_pos = i
                nxt = i + 2
                break
            return [-1, i]
        if nfirst is None:
            nfirst = len(lens)
        elif len(lens) != nfirst:
            return [-1, end_pos]
        nrec += 1
        out.append(len(lens))
        out.extend(lens)
        i = nxt
    return [nrec] + out
