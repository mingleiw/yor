def ledger(n: int, cap: int, ops: list[int]) -> list[int]:
    bal = [0] * n
    frozen = [False] * n
    rej = 0
    for i in range(0, len(ops) - len(ops) % 3, 3):
        op, x, y = ops[i], ops[i + 1], ops[i + 2]
        if op == 1:
            if frozen[x] or bal[x] + y > cap:
                rej += 1
            else:
                bal[x] += y
        elif op == 2:
            if frozen[x] or bal[x] < y:
                rej += 1
            else:
                bal[x] -= y
        elif op == 3:
            if x == y or frozen[x] or frozen[y]:
                rej += 1
                continue
            amt = bal[x] // 2
            if amt == 0 or bal[y] + amt > cap:
                rej += 1
            else:
                bal[x] -= amt
                bal[y] += amt
        elif op == 4:
            if frozen[x]:
                rej += 1
            else:
                frozen[x] = True
        else:
            rej += 1
    return bal + [rej]
