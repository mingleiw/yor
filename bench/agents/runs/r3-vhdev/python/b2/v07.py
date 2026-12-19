_ARITY = {1: 1, 2: 2, 3: 2, 4: 3, 5: 1, 6: 0}


def ledger(ops: list[int]) -> list[int]:
    cmds = []
    i = 0
    n = len(ops)
    while i < n:
        op = ops[i]
        if op not in _ARITY:
            return [-1]
        k = _ARITY[op]
        if i + 1 + k > n:
            return [-1]
        cmds.append((op, ops[i + 1:i + 1 + k]))
        i += 1 + k
    is_open = [False] * 10
    bal = [0] * 10
    wcnt = [0] * 10
    wtot = [0] * 10
    frozen = [False] * 10

    def valid(a):
        return 1 <= a <= 9

    res = []
    for op, args in cmds:
        code = 0
        if op == 1:
            a = args[0]
            if not valid(a):
                code = 1
            elif is_open[a]:
                code = 2
            else:
                is_open[a] = True
                bal[a] = 0
                wcnt[a] = 0
                wtot[a] = 0
                frozen[a] = False
        elif op == 2:
            a, x = args
            if not valid(a):
                code = 1
            elif not is_open[a]:
                code = 3
            elif x <= 0:
                code = 4
            else:
                bal[a] += x
        elif op == 3:
            a, x = args
            if not valid(a):
                code = 1
            elif not is_open[a]:
                code = 3
            elif x <= 0:
                code = 4
            elif frozen[a]:
                code = 5
            elif wtot[a] + x > 500:
                code = 6
            else:
                fee = 2 if wcnt[a] >= 3 else 0
                if bal[a] - x - fee < -100:
                    code = 7
                else:
                    bal[a] -= x + fee
                    wcnt[a] += 1
                    wtot[a] += x
        elif op == 4:
            a, b, x = args
            if not valid(a) or not valid(b):
                code = 1
            elif a == b:
                code = 8
            elif not is_open[a] or not is_open[b]:
                code = 3
            elif x <= 0:
                code = 4
            elif frozen[a]:
                code = 5
            elif bal[a] - x < 0:
                code = 7
            else:
                bal[a] -= x
                bal[b] += x
        elif op == 5:
            a = args[0]
            if not valid(a):
                code = 1
            elif not is_open[a]:
                code = 3
            elif bal[a] != 0:
                code = 9
            else:
                is_open[a] = False
        else:
            for a in range(1, 10):
                if not is_open[a]:
                    continue
                if bal[a] < 0:
                    bal[a] -= (-bal[a] + 9) // 10
                elif bal[a] >= 1000:
                    bal[a] += bal[a] // 1000
                if bal[a] < -100:
                    frozen[a] = True
                elif bal[a] >= 0:
                    frozen[a] = False
                wcnt[a] = 0
                wtot[a] = 0
        res.append(code)
    res.extend(bal[a] if is_open[a] else 0 for a in range(1, 10))
    return res
