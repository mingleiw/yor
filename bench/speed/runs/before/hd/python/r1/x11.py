def bowling(rolls: list[int]) -> int:
    r = list(rolls)
    n = len(r)
    for v in r:
        if not (0 <= v <= 10):
            return -1
    i = 0
    starts = []
    for _ in range(9):
        if i >= n:
            return -1
        starts.append(i)
        if r[i] == 10:
            i += 1
        else:
            if i + 1 >= n or r[i] + r[i + 1] > 10:
                return -1
            i += 2
    # frame 10
    if i + 1 >= n:
        return -1
    a, b = r[i], r[i + 1]
    if a == 10:
        if i + 2 >= n:
            return -1
        c = r[i + 2]
        if b != 10 and b + c > 10:
            return -1
        end = i + 3
    elif a + b == 10:
        if i + 2 >= n:
            return -1
        end = i + 3
    elif a + b > 10:
        return -1
    else:
        end = i + 2
    if end != n:
        return -1
    total = 0
    for s in starts:
        if r[s] == 10:
            total += 10 + r[s + 1] + r[s + 2]
        elif r[s] + r[s + 1] == 10:
            total += 10 + r[s + 2]
        else:
            total += r[s] + r[s + 1]
    total += sum(r[i:end])
    return total
