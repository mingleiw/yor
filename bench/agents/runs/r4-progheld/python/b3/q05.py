def heap_sim(size: int, ops: list[int]) -> list[int]:
    arity = {1: 1, 2: 1, 3: 2, 4: 2}
    cmds = []
    i = 0
    n = len(ops)
    while i < n:
        op = ops[i]
        if op not in arity:
            return [-1, len(cmds)]
        ar = arity[op]
        if i + 1 + ar > n:
            return [-1, len(cmds)]
        cmds.append(tuple(ops[i:i + 1 + ar]))
        i += 1 + ar

    # blocks: [start, length, allocated]
    blocks = [[0, size, False]]

    def r4(x):
        return (x + 3) // 4 * 4

    def coalesce():
        out = []
        for b in blocks:
            if b[1] <= 0:
                continue
            if out and not out[-1][2] and not b[2]:
                out[-1][1] += b[1]
            else:
                out.append(b)
        blocks[:] = out

    def find_alloc_idx(a):
        for k, b in enumerate(blocks):
            if b[2] and b[0] == a:
                return k
        return -1

    def best_fit(m, al=None):
        best = None
        best_key = None
        for k, b in enumerate(blocks):
            if b[2]:
                continue
            if al is None:
                s = b[0]
            else:
                s = (b[0] + al - 1) // al * al
            if s + m <= b[0] + b[1]:
                key = (b[1], b[0])
                if best_key is None or key < best_key:
                    best_key = key
                    best = (k, s)
        return best

    def place(k, s, m):
        b = blocks[k]
        start, length = b[0], b[1]
        new = []
        if s > start:
            new.append([start, s - start, False])
        new.append([s, m, True])
        end = start + length
        if end > s + m:
            new.append([s + m, end - (s + m), False])
        blocks[k:k + 1] = new

    res = []
    for c in cmds:
        op = c[0]
        if op == 1:
            nn = c[1]
            if nn < 1:
                res.append(-3)
                continue
            m = r4(nn)
            bf = best_fit(m)
            if bf is None:
                res.append(-1)
            else:
                place(bf[0], bf[1], m)
                res.append(bf[1])
        elif op == 4:
            al, nn = c[1], c[2]
            if al not in (4, 8, 16, 32, 64) or nn < 1:
                res.append(-3)
                continue
            m = r4(nn)
            bf = best_fit(m, al)
            if bf is None:
                res.append(-1)
            else:
                place(bf[0], bf[1], m)
                res.append(bf[1])
        elif op == 2:
            a = c[1]
            k = find_alloc_idx(a)
            if k < 0:
                res.append(-2)
                continue
            blocks[k][2] = False
            coalesce()
            res.append(0)
        else:  # op == 3
            a, nn = c[1], c[2]
            k = find_alloc_idx(a)
            if k < 0:
                res.append(-2)
                continue
            if nn < 1:
                res.append(-3)
                continue
            m = r4(nn)
            cl = blocks[k][1]
            if m == cl:
                res.append(a)
            elif m < cl:
                blocks[k][1] = m
                blocks.insert(k + 1, [a + m, cl - m, False])
                coalesce()
                res.append(a)
            else:
                nxt = blocks[k + 1] if k + 1 < len(blocks) else None
                if nxt is not None and not nxt[2] and cl + nxt[1] >= m:
                    d = m - cl
                    blocks[k][1] = m
                    nxt[0] += d
                    nxt[1] -= d
                    coalesce()
                    res.append(a)
                else:
                    bf = best_fit(m)
                    if bf is None:
                        res.append(-1)
                    else:
                        place(bf[0], bf[1], m)
                        ko = find_alloc_idx(a)
                        blocks[ko][2] = False
                        coalesce()
                        res.append(bf[1])

    free = [b for b in blocks if not b[2]]
    out = list(res)
    out.append(len(free))
    for b in free:
        out.append(b[0])
        out.append(b[1])
    out.append(sum(b[1] for b in blocks if b[2]))
    return out
