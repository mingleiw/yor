def vending(events: list[int]) -> int:
    credit = 0
    sold = 0
    for e in events:
        if e == 1:
            if credit + 25 <= 200:
                credit += 25
        elif e == 2:
            if credit + 100 <= 200:
                credit += 100
        elif e == 3:
            if credit >= 75:
                sold += 1
                credit -= 75
        elif e == 4:
            credit = 0
    return sold
