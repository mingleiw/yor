def justify(lens: list[int], width: int) -> list[int]:
    for v in lens:
        if v == 0 or abs(v) > width:
            return [-1]
    n = len(lens)
    if n == 0:
        return []
    out: list[int] = []
    i = 0
    line_no = 0
    while i < n:
        line_no += 1
        j = i + 1
        total = abs(lens[i])
        while j < n:
            gap = 2 if lens[j - 1] < 0 else 1
            if total + gap + abs(lens[j]) <= width:
                total += gap + abs(lens[j])
                j += 1
            else:
                break
        words = lens[i:j]
        cnt = j - i
        mins = [2 if w < 0 else 1 for w in words[:-1]]
        last = j == n
        if last or cnt == 1:
            out.append(cnt)
            out.extend(mins)
            out.append(width - total)
        else:
            g = cnt - 1
            e = width - total
            q, r = divmod(e, g)
            gaps = [m + q for m in mins]
            if line_no % 2 == 1:
                idx = range(r)
            else:
                idx = range(g - r, g)
            for k in idx:
                gaps[k] += 1
            out.append(cnt)
            out.extend(gaps)
            out.append(0)
        i = j
    return out
