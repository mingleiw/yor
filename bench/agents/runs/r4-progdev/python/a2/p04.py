def elevator(floors: int, cap: int, reqs: list[int]) -> list[int]:
    if len(reqs) % 4 != 0:
        return [-1]
    n = len(reqs) // 4
    R = [tuple(reqs[4 * i:4 * i + 4]) for i in range(n)]
    valid = [(0 <= tm <= 200 and 0 <= f < floors and 0 <= to < floors
              and f != to and pa >= 0) for (tm, f, to, pa) in R]
    pick = [-2] * n
    drop = [-2] * n
    arrivals = {}
    for i in range(n):
        if valid[i]:
            arrivals.setdefault(R[i][0], []).append(i)
    remaining = sum(valid)
    lines = [[] for _ in range(floors)]
    car = []
    pos = 0
    d = 0  # 0 IDLE, 1 UP, -1 DOWN
    moves = stops = 0

    def wants(i):
        return 1 if R[i][2] > R[i][1] else -1

    t = 0
    while remaining > 0:
        # 1. give up
        for fl in range(floors):
            if lines[fl]:
                keep = []
                for i in lines[fl]:
                    if t > R[i][0] + R[i][3]:
                        pick[i] = drop[i] = -3
                        remaining -= 1
                    else:
                        keep.append(i)
                lines[fl] = keep
        # 2. arrive
        for i in arrivals.get(t, ()):
            lines[R[i][1]].append(i)
        # 3. choose direction
        p = pos
        room = sum(1 for i in car if R[i][2] != p) < cap
        tUp = any(R[i][2] > p for i in car) or any(lines[f] for f in range(p + 1, floors))
        tDown = any(R[i][2] < p for i in car) or any(lines[f] for f in range(0, p))
        hUp = room and any(wants(i) == 1 for i in lines[p])
        hDown = room and any(wants(i) == -1 for i in lines[p])
        if d == 1:
            d = 1 if (tUp or hUp) else (-1 if (tDown or hDown) else 0)
        elif d == -1:
            d = -1 if (tDown or hDown) else (1 if (tUp or hUp) else 0)
        else:
            if lines[p]:
                d = wants(lines[p][0])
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
            d != 0 and room and any(wants(i) == d for i in lines[p]))
        if stop:
            stops += 1
            newcar = []
            for i in car:
                if R[i][2] == p:
                    drop[i] = t
                    remaining -= 1
                else:
                    newcar.append(i)
            car = newcar
            keep = []
            for i in lines[p]:
                if d != 0 and wants(i) == d and len(car) < cap:
                    car.append(i)
                    pick[i] = t
                else:
                    keep.append(i)
            lines[p] = keep
        elif d != 0:
            pos += d
            moves += 1
        t += 1
        if t > 10 ** 6:  # safety guard; should never trigger
            break
    out = [moves, stops]
    for i in range(n):
        out += [pick[i], drop[i]]
    return out
