def bookings(req: list[int], cap: int) -> list[int]:
    accepted: list[tuple[int, int]] = []
    res: list[int] = []
    for i in range(len(req) // 2):
        s, e = req[2 * i], req[2 * i + 1]
        if s >= e:
            res.append(i)
            continue
        # max coverage over [s, e) is attained at s or at some accepted start in (s, e)
        points = [s] + [a for a, b in accepted if s < a < e]
        ok = True
        for p in points:
            cnt = sum(1 for a, b in accepted if a <= p < b)
            if cnt >= cap:
                ok = False
                break
        if ok:
            accepted.append((s, e))
            res.append(i)
    return res
