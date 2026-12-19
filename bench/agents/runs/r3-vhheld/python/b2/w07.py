ARGC = {1: 3, 2: 2, 3: 1, 4: 2, 5: 3}
MAXQ = 10 ** 9
MAXP = 10 ** 6


def order_book(ops: list[int]) -> list[int]:
    cmds = []
    i = 0
    n = len(ops)
    while i < n:
        op = ops[i]
        if op not in ARGC:
            return [-1]
        k = ARGC[op]
        if i + 1 + k > n:
            return [-1]
        cmds.append((op, ops[i + 1:i + 1 + k]))
        i += 1 + k

    # resting orders: id -> [side, price, qty, prio]
    book = {}
    next_id = 1
    prio = 0
    T = Q = V = 0
    statuses = []

    def best(opp_side):
        cands = [(oid, o) for oid, o in book.items() if o[0] == opp_side]
        if not cands:
            return None
        if opp_side == 1:
            return min(cands, key=lambda x: (x[1][1], x[1][3]))
        return min(cands, key=lambda x: (-x[1][1], x[1][3]))

    for op, args in cmds:
        if op in (1, 2, 5):
            if op == 2:
                side, qty = args
                price = None
            else:
                side, price, qty = args
            if side not in (0, 1) or not (1 <= qty <= MAXQ):
                statuses.append(0)
                continue
            if op != 2 and not (1 <= price <= MAXP):
                statuses.append(0)
                continue
            opp = 1 - side
            if op == 2 and not any(o[0] == opp for o in book.values()):
                statuses.append(0)
                continue
            oid = next_id
            next_id += 1
            rem = qty
            while rem > 0:
                b = best(opp)
                if b is None:
                    break
                bid, bo = b
                if op != 2:
                    if side == 0 and bo[1] > price:
                        break
                    if side == 1 and bo[1] < price:
                        break
                tq = min(rem, bo[2])
                T += 1
                Q += tq
                V += tq * bo[1]
                rem -= tq
                bo[2] -= tq
                if bo[2] == 0:
                    del book[bid]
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
        else:  # 4 MODIFY
            oid, qty = args
            if oid not in book or not (1 <= qty <= MAXQ):
                statuses.append(0)
                continue
            o = book[oid]
            if qty > o[2]:
                prio += 1
                o[3] = prio
            o[2] = qty
            statuses.append(1)

    buys = [o for o in book.values() if o[0] == 0]
    sells = [o for o in book.values() if o[0] == 1]
    B = max((o[1] for o in buys), default=0)
    A = min((o[1] for o in sells), default=0)
    BQ = sum(o[2] for o in buys)
    AQ = sum(o[2] for o in sells)
    return [T, Q, V, B, A, BQ, AQ] + statuses
