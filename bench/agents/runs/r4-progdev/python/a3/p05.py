def packet_rx(stream: list[int]) -> list[int]:
    packets = []
    i = 0
    L = len(stream)
    while i < L:
        k = len(packets)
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
        data = stream[i + 3:i + 3 + n]
        if len(data) < n:
            return [-1, k]
        for d in data:
            if not (0 <= d <= 255):
                return [-1, k]
        if i + 3 + n >= L:
            return [-1, k]
        chk = stream[i + 3 + n]
        packets.append((t, seq, n, list(data), chk))
        i += 4 + n

    nxt = 0
    buf = {}
    closed = False
    bad = dup = oow = full = late = resets = 0
    delivered = []
    acks = []
    for (t, seq, n, data, chk) in packets:
        if closed:
            late += 1
            continue
        s = 1 * t + 2 * seq + 3 * n
        for j, d in enumerate(data):
            s += (j + 4) * d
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
                    pt, pd = buf.pop(nxt)
                    if pt == 1:
                        delivered.extend(pd)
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
    return ([1 if closed else 0, bad, dup, oow, full, late, resets, len(buf),
             len(delivered)] + delivered + [len(acks)] + acks)
