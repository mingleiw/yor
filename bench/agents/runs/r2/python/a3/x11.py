def bowling(rolls: list[int]) -> int:
    n = len(rolls)
    for r in rolls:
        if not isinstance(r, int) or r < 0 or r > 10:
            return -1
    i = 0
    score = 0
    for _frame in range(9):
        if i >= n:
            return -1
        a = rolls[i]
        if a == 10:
            if i + 2 >= n:
                return -1
            score += 10 + rolls[i + 1] + rolls[i + 2]
            i += 1
        else:
            if i + 1 >= n:
                return -1
            b = rolls[i + 1]
            if a + b > 10:
                return -1
            if a + b == 10:
                if i + 2 >= n:
                    return -1
                score += 10 + rolls[i + 2]
            else:
                score += a + b
            i += 2
    # frame 10
    rest = rolls[i:]
    if len(rest) < 2:
        return -1
    a, b = rest[0], rest[1]
    if a == 10:
        if len(rest) != 3:
            return -1
        c = rest[2]
        if b != 10 and b + c > 10:
            return -1
        score += a + b + c
    elif a + b == 10:
        if len(rest) != 3:
            return -1
        score += a + b + rest[2]
    else:
        if a + b > 10:
            return -1
        if len(rest) != 2:
            return -1
        score += a + b
    return score
