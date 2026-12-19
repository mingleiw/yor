def justify(lens: list[int], width: int) -> list[int]:
    for v in lens:
        if v == 0 or abs(v) > width:
            return [-1]
    n = len(lens)
    if n == 0:
        return []
    L = [abs(v) for v in lens]
    gapmin = [2 if v < 0 else 1 for v in lens]
    lines = []
    i = 0
    while i < n:
        j = i + 1
        total = L[i]
        while j < n and total + gapmin[j - 1] + L[j] <= width:
            total += gapmin[j - 1] + L[j]
            j += 1
        lines.append((i, j, total))
        i = j
    out = []
    for ln, (i, j, total) in enumerate(lines, start=1):
        cnt = j - i
        mins = [gapmin[k] for k in range(i, j - 1)]
        out.append(cnt)
        last = (ln == len(lines))
        if last or cnt == 1:
            out.extend(mins)
            out.append(width - total)
        else:
            G = cnt - 1
            E = width - total
            q, r = divmod(E, G)
            gaps = [m + q for m in mins]
            if ln % 2 == 1:
                idx = range(r)
            else:
                idx = range(G - r, G)
            for k in idx:
                gaps[k] += 1
            out.extend(gaps)
            out.append(0)
    return out
