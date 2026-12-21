def bowling(rolls: list[int]) -> int:
    n = len(rolls)
    for r in rolls:
        if not (0 <= r <= 10):
            return -1
    i = 0
    starts = []
    for _ in range(9):
        if i >= n:
            return -1
        starts.append(i)
        if rolls[i] == 10:
            i += 1
        else:
            if i + 1 >= n or rolls[i] + rolls[i + 1] > 10:
                return -1
            i += 2
    if i + 1 >= n:
        return -1
    r1, r2 = rolls[i], rolls[i + 1]
    if r1 == 10:
        if i + 2 >= n:
            return -1
        r3 = rolls[i + 2]
        if r2 != 10 and r2 + r3 > 10:
            return -1
        end = i + 3
    elif r1 + r2 == 10:
        if i + 2 >= n:
            return -1
        end = i + 3
    elif r1 + r2 < 10:
        end = i + 2
    else:
        return -1
    if end != n:
        return -1
    total = 0
    for st in starts:
        if rolls[st] == 10:
            total += 10 + rolls[st + 1] + rolls[st + 2]
        elif rolls[st] + rolls[st + 1] == 10:
            total += 10 + rolls[st + 2]
        else:
            total += rolls[st] + rolls[st + 1]
    total += sum(rolls[i:end])
    return total
