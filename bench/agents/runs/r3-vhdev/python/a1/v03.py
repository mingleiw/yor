from collections import Counter


def _eval(cards):
    ranks = [c % 13 for c in cards]
    suits = [c // 13 for c in cards]
    cnt = Counter(ranks)
    shape = sorted(cnt.values(), reverse=True)
    flush = len(set(suits)) == 1
    straight_high = None
    if len(cnt) == 5:
        rs = sorted(ranks)
        if rs[4] - rs[0] == 4:
            straight_high = rs[4]
        elif rs == [0, 1, 2, 3, 12]:
            straight_high = 3
    # rank groups ordered by (count desc, rank desc)
    groups = sorted(cnt.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    grp_ranks = [r for r, _ in groups]
    desc = sorted(ranks, reverse=True)
    if shape[0] == 5:
        return (9, [ranks[0]])
    if straight_high is not None and flush:
        return (8, [straight_high])
    if shape[0] == 4:
        return (7, grp_ranks)
    if shape == [3, 2]:
        return (6, grp_ranks)
    if flush:
        return (5, desc)
    if straight_high is not None:
        return (4, [straight_high])
    if shape[0] == 3:
        return (3, grp_ranks)  # three, then kickers desc
    if shape == [2, 2, 1]:
        return (2, grp_ranks)
    if shape[0] == 2:
        return (1, grp_ranks)
    return (0, desc)


def _best(hand):
    jokers = [c for c in hand if c >= 52]
    base = [c for c in hand if c < 52]
    if not jokers:
        return _eval(base)
    best = None
    if len(jokers) == 1:
        for x in range(52):
            v = _eval(base + [x])
            if best is None or v > best:
                best = v
    else:
        for x in range(52):
            for y in range(x, 52):
                v = _eval(base + [x, y])
                if best is None or v > best:
                    best = v
    return best


def poker_compare(a: list[int], b: list[int]) -> int:
    if len(a) != 5 or len(b) != 5:
        return 2
    allc = list(a) + list(b)
    if any(c < 0 or c > 53 for c in allc):
        return 2
    if len(set(allc)) != 10:
        return 2
    va, vb = _best(a), _best(b)
    if va > vb:
        return 1
    if va < vb:
        return -1
    return 0
