from itertools import combinations


def _high(cards):
    ranks = [c // 4 for c in cards]
    suits = [c % 4 for c in cards]
    flush = len(set(suits)) == 1
    rs = set(ranks)
    straight_high = -1
    if len(rs) == 5:
        mx, mn = max(ranks), min(ranks)
        if mx - mn == 4:
            straight_high = mx
        elif rs == {12, 0, 1, 2, 3}:
            straight_high = 3
    if straight_high >= 0 and flush:
        return (8, straight_high)
    cnt = {}
    for r in ranks:
        cnt[r] = cnt.get(r, 0) + 1
    groups = sorted(cnt.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)
    shape = [g[1] for g in groups]
    order = tuple(g[0] for g in groups)
    if shape[0] == 4:
        return (7,) + order
    if shape == [3, 2]:
        return (6,) + order
    if flush:
        return (5,) + tuple(sorted(ranks, reverse=True))
    if straight_high >= 0:
        return (4, straight_high)
    if shape[0] == 3:
        return (3,) + order
    if shape == [2, 2, 1]:
        return (2,) + order
    if shape[0] == 2:
        return (1,) + order
    return (0,) + tuple(sorted(ranks, reverse=True))


def _low(cards):
    vals = [1 if c // 4 == 12 else c // 4 + 2 for c in cards]
    if len(set(vals)) != 5 or max(vals) > 8:
        return None
    return tuple(sorted(vals, reverse=True))


def omaha_hilo(hole: list[int], board: list[int]) -> list[int]:
    if len(hole) not in (8, 12, 16, 20, 24) or len(board) != 5:
        return [-2]
    allc = list(hole) + list(board)
    if any(not (0 <= c <= 51) for c in allc) or len(set(allc)) != len(allc):
        return [-2]
    np = len(hole) // 4
    highs = []
    lows = []
    boards3 = list(combinations(board, 3))
    for p in range(np):
        h4 = hole[4 * p:4 * p + 4]
        best_h = None
        best_l = None
        for h2 in combinations(h4, 2):
            for b3 in boards3:
                hand = list(h2) + list(b3)
                hv = _high(hand)
                if best_h is None or hv > best_h:
                    best_h = hv
                lv = _low(hand)
                if lv is not None and (best_l is None or lv < best_l):
                    best_l = lv
        highs.append(best_h)
        lows.append(best_l)
    bh = max(highs)
    res = [p for p in range(np) if highs[p] == bh]
    res.append(-1)
    ql = [l for l in lows if l is not None]
    if ql:
        bl = min(ql)
        res.extend(p for p in range(np) if lows[p] == bl)
    return res
