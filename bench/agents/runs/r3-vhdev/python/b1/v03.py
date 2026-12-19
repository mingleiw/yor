from collections import Counter
from functools import lru_cache


def _eval5(cards):
    ranks = [c % 13 for c in cards]
    suits = [c // 13 for c in cards]
    cnt = Counter(ranks)
    groups = sorted(cnt.items(), key=lambda kv: (-kv[1], -kv[0]))
    shape = [g[1] for g in groups]
    flush = len(set(suits)) == 1
    rs = set(ranks)
    straight = False
    high = -1
    if len(rs) == 5:
        if max(rs) - min(rs) == 4:
            straight, high = True, max(rs)
        elif rs == {12, 0, 1, 2, 3}:
            straight, high = True, 3
    desc = sorted(ranks, reverse=True)
    if shape[0] == 5:
        return (9, groups[0][0])
    if straight and flush:
        return (8, high)
    if shape[0] == 4:
        return (7, groups[0][0], groups[1][0])
    if shape == [3, 2]:
        return (6, groups[0][0], groups[1][0])
    if flush:
        return (5, *desc)
    if straight:
        return (4, high)
    if shape[0] == 3:
        return (3, groups[0][0], groups[1][0], groups[2][0])
    if shape == [2, 2, 1]:
        return (2, groups[0][0], groups[1][0], groups[2][0])
    if shape[0] == 2:
        return (1, groups[0][0], groups[1][0], groups[2][0], groups[3][0])
    return (0, *desc)


@lru_cache(maxsize=None)
def _best(hand):
    real = [c for c in hand if c < 52]
    nj = 5 - len(real)
    if nj == 0:
        return _eval5(real)
    best = None
    if nj == 1:
        for x in range(52):
            v = _eval5(real + [x])
            if best is None or v > best:
                best = v
    else:
        for x in range(52):
            for y in range(x, 52):
                v = _eval5(real + [x, y])
                if best is None or v > best:
                    best = v
    return best


def poker_compare(a: list[int], b: list[int]) -> int:
    a = list(a)
    b = list(b)
    if len(a) != 5 or len(b) != 5:
        return 2
    allc = a + b
    if any(c < 0 or c > 53 for c in allc):
        return 2
    if len(set(allc)) != 10:
        return 2
    va = _best(tuple(sorted(a)))
    vb = _best(tuple(sorted(b)))
    return 1 if va > vb else (-1 if va < vb else 0)
