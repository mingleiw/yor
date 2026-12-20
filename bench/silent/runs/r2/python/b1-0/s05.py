def insert_interval(iv: list[int], ns: int, ne: int) -> list[int]:
    out: list[int] = []
    s_new, e_new = ns, ne
    placed = False
    for j in range(0, len(iv), 2):
        s, e = iv[j], iv[j + 1]
        if e + 1 < s_new:
            out.extend((s, e))
        elif s > e_new + 1:
            if not placed:
                out.extend((s_new, e_new))
                placed = True
            out.extend((s, e))
        else:
            s_new = min(s_new, s)
            e_new = max(e_new, e)
    if not placed:
        out.extend((s_new, e_new))
    return out
