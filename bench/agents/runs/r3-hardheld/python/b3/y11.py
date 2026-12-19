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
        game_winner = 0
        if pa >= need and pa - pb >= 2:
            game_winner = 1
        elif pb >= need and pb - pa >= 2:
            game_winner = 2
        if game_winner:
            pa = pb = 0
            if game_winner == 1:
                ga += 1
            else:
                gb += 1
            if tiebreak:
                return [ga, gb, game_winner]
            if ga >= 6 and ga - gb >= 2:
                return [ga, gb, 1]
            if gb >= 6 and gb - ga >= 2:
                return [ga, gb, 2]
            if ga == 7 and gb == 5:
                return [ga, gb, 1]
            if gb == 7 and ga == 5:
                return [ga, gb, 2]
    return [ga, gb, 0]
