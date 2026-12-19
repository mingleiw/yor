def free_slots(busy: list[int], lo: int, hi: int, minlen: int) -> list[int]:
    ivs = []
    for k in range(0, len(busy) - 1, 2):
        s, e = max(busy[k], lo), min(busy[k + 1], hi)
        if s < e:
            ivs.append((s, e))
    ivs.sort()
    out: list[int] = []
    cur = lo
    for s, e in ivs:
        if s > cur:
            if s - cur >= minlen:
                out += [cur, s]
        if e > cur:
            cur = e
    if hi > cur and hi - cur >= minlen:
        out += [cur, hi]
    return out
