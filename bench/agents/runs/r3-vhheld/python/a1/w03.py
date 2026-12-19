from itertools import combinations


def _high_key(cards):
    ranks = sorted((c // 4 for c in cards), reverse=True)
    suits = [c % 4 for c in cards]
    flush = len(set(suits)) == 1
    distinct = len(set(ranks)) == 5
    straight_high = None
    if distinct:
        if ranks[0] - ranks[4] == 4:
            straight_high = ranks[0]
        elif ranks == [12, 3, 2, 1, 0]:
            straight_high = 3
    if straight_high is not None and flush:
        return (8, straight_high)
    cnt = {}
    for r in ranks:
        cnt[r] = cnt.get(r, 0) + 1
    groups = sorted(cnt.items(), key=lambda kv: (-kv[1], -kv[0]))
    shape = [g[1] for g in groups]
    order = tuple(g[0] for g in groups)
    if shape == [4, 1]:
        return (7,) + order
    if shape == [3, 2]:
        return (6,) + order
    if flush:
        return (5,) + tuple(ranks)
    if straight_high is not None:
        return (4, straight_high)
    if shape == [3, 1, 1]:
        return (3,) + order
    if shape == [2, 2, 1]:
        return (2,) + order
    if shape == [2, 1, 1, 1]:
        return (1,) + order
    return (0,) + tuple(ranks)


def _low_key(cards):
    vals = []
    for c in cards:
        r = c // 4
        v = 1 if r == 12 else r + 2
        if v > 8:
            return None
        vals.append(v)
    if len(set(vals)) != 5:
        return None
    return tuple(sorted(vals, reverse=True))


def omaha_hilo(hole: list[int], board: list[int]) -> list[int]:
    if len(hole) not in (8, 12, 16, 20, 24) or len(board) != 5:
        return [-2]
    allc = list(hole) + list(board)
    if any(not (0 <= c <= 51) for c in allc):
        return [-2]
    if len(set(allc)) != len(allc):
        return [-2]
    np_ = len(hole) // 4
    board_trips = list(combinations(board, 3))
    highs = []
    lows = []
    for p in range(np_):
        h = hole[4 * p:4 * p + 4]
        best_h = None
        best_l = None
        for hp in combinations(h, 2):
            for bt in board_trips:
                hand = list(hp) + list(bt)
                k = _high_key(hand)
                if best_h is None or k > best_h:
                    best_h = k
                lk = _low_key(hand)
                if lk is not None and (best_l is None or lk < best_l):
                    best_l = lk
        highs.append(best_h)
        lows.append(best_l)
    top = max(highs)
    res = [p for p in range(np_) if highs[p] == top]
    res.append(-1)
    q = [l for l in lows if l is not None]
    if q:
        bl = min(q)
        res.extend(p for p in range(np_) if lows[p] == bl)
    return res
