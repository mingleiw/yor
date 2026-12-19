def max_overlap(iv: list[int]) -> int:
    events = []
    for k in range(0, len(iv) - 1, 2):
        s, e = iv[k], iv[k + 1]
        if s < e:
            events.append((s, 1))
            events.append((e, -1))
    # At equal coordinates, ends (-1) sort before starts (+1): half-open.
    events.sort()
    cur = best = 0
    for _, d in events:
        cur += d
        if cur > best:
            best = cur
    return best
