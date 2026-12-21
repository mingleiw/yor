def packet_rx(stream: list[int]) -> list[int]:
    L = len(stream)
    pkts = []
    i = 0
    while i < L:
        k = len(pkts)
        t = stream[i]
        if t not in (1, 2, 3):
            return [-1, k]
        if i + 1 >= L:
            return [-1, k]
        seq = stream[i + 1]
        if not (0 <= seq <= 255):
            return [-1, k]
        if i + 2 >= L:
            return [-1, k]
        n = stream[i + 2]
        if not (0 <= n <= 8) or (t != 1 and n != 0):
            return [-1, k]
        data = []
        for j in range(n):
            idx = i + 3 + j
            if idx >= L:
                return [-1, k]
            d = stream[idx]
            if not (0 <= d <= 255):
                return [-1, k]
            data.append(d)
        ci = i + 3 + n
        if ci >= L:
            return [-1, k]
        chk = stream[ci]
        pkts.append((t, seq, n, data, chk))
        i = ci + 1

    nxt = 0
    buf = {}
    closed = False
    bad = dup = oow = full = late = resets = 0
    out = []
    acks = []
    for (t, seq, n, data, chk) in pkts:
        if closed:
            late += 1
            continue
        s = 1 * t + 2 * seq + 3 * n
        for idx, d in enumerate(data):
            s += (idx + 4) * d
        if chk != s % 251:
            bad += 1
            continue
        if t == 3:
            buf.clear()
            nxt = seq
            resets += 1
        else:
            off = (seq - nxt) % 256
            if off < 8:
                if seq in buf:
                    dup += 1
                elif off > 0 and len(buf) >= 4:
                    full += 1
                else:
                    buf[seq] = (t, data)
                while nxt in buf:
                    pt, pdata = buf.pop(nxt)
                    if pt == 1:
                        out.extend(pdata)
                    nxt = (nxt + 1) % 256
                    if pt == 2:
                        closed = True
                        buf.clear()
                        break
            elif off >= 248:
                dup += 1
            else:
                oow += 1
        acks.append(nxt)
    return ([1 if closed else 0, bad, dup, oow, full, late, resets, len(buf), len(out)]
            + out + [len(acks)] + acks)
