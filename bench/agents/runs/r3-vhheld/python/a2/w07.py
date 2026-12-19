ARITY = {1: 3, 2: 2, 3: 1, 4: 2, 5: 3}


def order_book(ops: list[int]) -> list[int]:
    cmds = []
    i = 0
    n = len(ops)
    while i < n:
        op = ops[i]
        if op not in ARITY:
            return [-1]
        k = ARITY[op]
        if i + 1 + k > n:
            return [-1]
        cmds.append((op, ops[i + 1:i + 1 + k]))
        i += 1 + k

    # resting order: dict id -> [side, price, qty, prio]
    book = {}
    next_id = 1
    prio = 0
    T = Q = V = 0
    statuses = []

    def best_opposite(side):
        opp = 1 - side
        cands = [(oid, o) for oid, o in book.items() if o[0] == opp]
        if not cands:
            return None
        if opp == 1:
            return min(cands, key=lambda x: (x[1][1], x[1][3]))
        return min(cands, key=lambda x: (-x[1][1], x[1][3]))

    def valid_qty(q):
        return 1 <= q <= 10**9

    for op, args in cmds:
        if op in (1, 2, 5):
            if op == 2:
                side, qty = args
                price = None
            else:
                side, price, qty = args
            if side not in (0, 1) or not valid_qty(qty):
                statuses.append(0)
                continue
            if op != 2 and not (1 <= price <= 10**6):
                statuses.append(0)
                continue
            if op == 2 and not any(o[0] == 1 - side for o in book.values()):
                statuses.append(0)
                continue
            oid = next_id
            next_id += 1
            rem = qty
            while rem > 0:
                b = best_opposite(side)
                if b is None:
                    break
                rid, ro = b
                if op != 2:
                    if side == 0 and ro[1] > price:
                        break
                    if side == 1 and ro[1] < price:
                        break
                tq = min(rem, ro[2])
                T += 1
                Q += tq
                V += tq * ro[1]
                rem -= tq
                ro[2] -= tq
                if ro[2] == 0:
                    del book[rid]
            if op == 1 and rem > 0:
                prio += 1
                book[oid] = [side, price, rem, prio]
            statuses.append(1)
        elif op == 3:
            (oid,) = args
            if oid in book:
                del book[oid]
                statuses.append(1)
            else:
                statuses.append(0)
        else:
            oid, qty = args
            if oid not in book or not valid_qty(qty):
                statuses.append(0)
                continue
            o = book[oid]
            if qty > o[2]:
                prio += 1
                o[3] = prio
            o[2] = qty
            statuses.append(1)

    bids = [o for o in book.values() if o[0] == 0]
    asks = [o for o in book.values() if o[0] == 1]
    B = max((o[1] for o in bids), default=0)
    A = min((o[1] for o in asks), default=0)
    BQ = sum(o[2] for o in bids)
    AQ = sum(o[2] for o in asks)
    return [T, Q, V, B, A, BQ, AQ] + statuses
