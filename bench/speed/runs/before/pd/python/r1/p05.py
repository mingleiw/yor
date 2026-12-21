def _parse(stream):
    pkts = []
    i = 0
    L = len(stream)
    while i < L:
        t = stream[i]
        if t not in (1, 2, 3):
            return None, len(pkts)
        if i + 1 >= L:
            return None, len(pkts)
        s = stream[i + 1]
        if not (0 <= s <= 255):
            return None, len(pkts)
        if i + 2 >= L:
            return None, len(pkts)
        n = stream[i + 2]
        if not (0 <= n <= 8) or (t != 1 and n != 0):
            return None, len(pkts)
        if i + 3 + n >= L:  # need n data bytes plus the checksum
            return None, len(pkts)
        data = stream[i + 3:i + 3 + n]
        if any(not (0 <= d <= 255) for d in data):
            return None, len(pkts)
        chk = stream[i + 3 + n]
        pkts.append((t, s, n, list(data), chk))
        i += 4 + n
    return pkts, len(pkts)


def packet_rx(stream: list[int]) -> list[int]:
    pkts, k = _parse(stream)
    if pkts is None:
        return [-1, k]
    nxt = 0
    buf = {}  # seq -> (type, data)
    closed = False
    bad = dup = oow = full = late = resets = 0
    delivered = []
    acks = []
    for (t, s, n, data, chk) in pkts:
        if closed:
            late += 1
            continue
        expect = (1 * t + 2 * s + 3 * n + sum((j + 4) * d for j, d in enumerate(data))) % 251
        if chk != expect:
            bad += 1
            continue
        if t == 3:
            buf.clear()
            nxt = s
            resets += 1
        else:
            off = (s - nxt) % 256
            if off < 8:
                if s in buf:
                    dup += 1
                elif off > 0 and len(buf) >= 4:
                    full += 1
                else:
                    buf[s] = (t, data)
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
    return ([1 if closed else 0, bad, dup, oow, full, late, resets, len(buf), len(delivered)]
            + delivered + [len(acks)] + acks)
