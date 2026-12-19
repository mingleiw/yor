def bookings(req: list[int], cap: int) -> list[int]:
    accepted: list[tuple[int, int]] = []
    res: list[int] = []
    for i in range(len(req) // 2):
        s, e = req[2 * i], req[2 * i + 1]
        if s >= e:
            res.append(i)
            continue
        # Max overlap of accepted intervals within [s, e): max coverage is
        # attained at some start point (s or an accepted start inside [s, e)).
        points = {s}
        clipped = []
        for a, b in accepted:
            lo, hi = max(a, s), min(b, e)
            if lo < hi:
                clipped.append((lo, hi))
                points.add(lo)
        ok = True
        for p in points:
            cnt = sum(1 for lo, hi in clipped if lo <= p < hi)
            if cnt >= cap:
                ok = False
                break
        if ok:
            accepted.append((s, e))
            res.append(i)
    return res
