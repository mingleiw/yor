def merge_cap_two(a: list[int], m: int, b: list[int]) -> list[int]:
    out: list[int] = []
    i, j = 0, 0
    nb = len(b)
    while i < m or j < nb:
        if j >= nb or (i < m and a[i] <= b[j]):
            v = a[i]
            i += 1
        else:
            v = b[j]
            j += 1
        if len(out) >= 2 and out[-1] == v and out[-2] == v:
            continue
        out.append(v)
    return out
