def elevator(floors: int, cap: int, reqs: list[int]) -> list[int]:
    if len(reqs) % 4 != 0:
        return [-1]
    n = len(reqs) // 4
    R = [reqs[4 * i:4 * i + 4] for i in range(n)]
    res = [[-2, -2] for _ in range(n)]
    arrivals = {}
    remaining = 0
    for i, (tm, f, to, pa) in enumerate(R):
        if 0 <= tm <= 200 and 0 <= f < floors and 0 <= to < floors and f != to and pa >= 0:
            res[i] = [None, None]
            arrivals.setdefault(tm, []).append(i)
            remaining += 1

    def want(i):
        return 1 if R[i][2] > R[i][1] else -1

    lines = [[] for _ in range(floors)]
    car = []
    p = 0
    d = 0  # 0 idle, 1 up, -1 down
    moves = stops = 0
    t = 0
    while remaining > 0 and t < 10 ** 6:
        # 1. give up
        for fl in range(floors):
            if lines[fl]:
                keep = []
                for i in lines[fl]:
                    if t > R[i][0] + R[i][3]:
                        res[i] = [-3, -3]
                        remaining -= 1
                    else:
                        keep.append(i)
                lines[fl] = keep
        # 2. arrive
        for i in arrivals.get(t, ()):
            lines[R[i][1]].append(i)
        # 3. direction
        room = sum(1 for i in car if R[i][2] != p) < cap
        target_up = any(R[i][2] > p for i in car) or any(lines[f] for f in range(p + 1, floors))
        target_down = any(R[i][2] < p for i in car) or any(lines[f] for f in range(0, p))
        here_up = room and any(want(i) == 1 for i in lines[p])
        here_down = room and any(want(i) == -1 for i in lines[p])
        if d == 1:
            d = 1 if (target_up or here_up) else (-1 if (target_down or here_down) else 0)
        elif d == -1:
            d = -1 if (target_down or here_down) else (1 if (target_up or here_up) else 0)
        else:
            if lines[p]:
                d = want(lines[p][0])
            else:
                best = None
                for dist in range(1, floors):
                    if p - dist >= 0 and lines[p - dist]:
                        best = p - dist
                        break
                    if p + dist < floors and lines[p + dist]:
                        best = p + dist
                        break
                if best is not None:
                    d = 1 if best > p else -1
        # 4. act
        stop = any(R[i][2] == p for i in car) or (
            room and d != 0 and any(want(i) == d for i in lines[p]))
        if stop:
            stops += 1
            newcar = []
            for i in car:
                if R[i][2] == p:
                    res[i][1] = t
                    remaining -= 1
                else:
                    newcar.append(i)
            car = newcar
            keep = []
            for i in lines[p]:
                if d != 0 and want(i) == d and len(car) < cap:
                    car.append(i)
                    res[i][0] = t
                else:
                    keep.append(i)
            lines[p] = keep
        elif d != 0:
            p += d
            moves += 1
        t += 1
    out = [moves, stops]
    for a, b in res:
        out.append(a)
        out.append(b)
    return out
