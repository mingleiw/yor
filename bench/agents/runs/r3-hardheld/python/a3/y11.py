def tennis_set(points: list[int]) -> list[int]:
    ga = gb = 0
    pa = pb = 0
    for p in points:
        if p == 1:
            pa += 1
        else:
            pb += 1
        tiebreak = ga == 6 and gb == 6
        need = 7 if tiebreak else 4
        if pa >= need and pa - pb >= 2:
            ga += 1
            pa = pb = 0
        elif pb >= need and pb - pa >= 2:
            gb += 1
            pa = pb = 0
        else:
            continue
        if tiebreak:
            return [ga, gb, 1 if ga > gb else 2]
        if ga >= 6 and ga - gb >= 2:
            return [ga, gb, 1]
        if gb >= 6 and gb - ga >= 2:
            return [ga, gb, 2]
    return [ga, gb, 0]
