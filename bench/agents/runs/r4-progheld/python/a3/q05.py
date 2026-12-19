_ARGC = {1: 1, 2: 1, 3: 2, 4: 2}
_ALIGNS = (4, 8, 16, 32, 64)


def _round4(n):
    return (n + 3) // 4 * 4


def heap_sim(size: int, ops: list[int]) -> list[int]:
    cmds = []
    i = 0
    n_ops = len(ops)
    while i < n_ops:
        op = ops[i]
        if op not in _ARGC:
            return [-1, len(cmds)]
        k = _ARGC[op]
        if i + k >= n_ops:
            return [-1, len(cmds)]
        cmds.append((op,) + tuple(ops[i + 1:i + 1 + k]))
        i += k + 1

    # blocks: [start, length, allocated]
    blocks = [[0, size, False]]

    def normalize():
        out = []
        for b in blocks:
            if b[1] <= 0:
                continue
            if out and not b[2] and not out[-1][2]:
                out[-1][1] += b[1]
            else:
                out.append(b)
        blocks[:] = out

    def find_alloc(a):
        for idx, b in enumerate(blocks):
            if b[2] and b[0] == a:
                return idx
        return None

    def best_fit(m, al=None):
        best = None  # (length, start, idx, s)
        for idx, b in enumerate(blocks):
            if b[2]:
                continue
            start, length = b[0], b[1]
            s = start if al is None else (start + al - 1) // al * al
            if s + m <= start + length:
                if best is None or (length, start) < (best[0], best[1]):
                    best = (length, start, idx, s)
        return best

    def place(idx, s, m):
        start, length, _ = blocks[idx]
        end = start + length
        blocks[idx:idx + 1] = [[start, s - start, False], [s, m, True],
                               [s + m, end - (s + m), False]]
        normalize()

    res = []
    for c in cmds:
        op = c[0]
        if op == 1:
            n = c[1]
            if n < 1:
                res.append(-3)
                continue
            m = _round4(n)
            bf = best_fit(m)
            if bf is None:
                res.append(-1)
                continue
            place(bf[2], bf[3], m)
            res.append(bf[3])
        elif op == 4:
            al, n = c[1], c[2]
            if al not in _ALIGNS or n < 1:
                res.append(-3)
                continue
            m = _round4(n)
            bf = best_fit(m, al)
            if bf is None:
                res.append(-1)
                continue
            place(bf[2], bf[3], m)
            res.append(bf[3])
        elif op == 2:
            idx = find_alloc(c[1])
            if idx is None:
                res.append(-2)
                continue
            blocks[idx][2] = False
            normalize()
            res.append(0)
        else:  # realloc
            a, n = c[1], c[2]
            idx = find_alloc(a)
            if idx is None:
                res.append(-2)
                continue
            if n < 1:
                res.append(-3)
                continue
            m = _round4(n)
            cl = blocks[idx][1]
            if m == cl:
                res.append(a)
            elif m < cl:
                blocks[idx][1] = m
                blocks.insert(idx + 1, [a + m, cl - m, False])
                normalize()
                res.append(a)
            else:
                nxt = blocks[idx + 1] if idx + 1 < len(blocks) else None
                if nxt is not None and not nxt[2] and cl + nxt[1] >= m:
                    take = m - cl
                    blocks[idx][1] = m
                    nxt[0] += take
                    nxt[1] -= take
                    normalize()
                    res.append(a)
                else:
                    bf = best_fit(m)
                    if bf is None:
                        res.append(-1)
                        continue
                    place(bf[2], bf[3], m)
                    old = find_alloc(a)
                    blocks[old][2] = False
                    normalize()
                    res.append(bf[3])

    free = [b for b in blocks if not b[2]]
    out = res + [len(free)]
    for b in free:
        out += [b[0], b[1]]
    out.append(sum(b[1] for b in blocks if b[2]))
    return out
