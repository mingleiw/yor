I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def req_int(v, name, lo=I64_MIN, hi=I64_MAX):
    if type(v) is not int:
        raise TypeError(f"{name} must be int, got {type(v).__name__}")
    if v < lo or v > hi:
        raise ValueError(f"{name}={v} out of range [{lo}, {hi}]")
    return v


def req_list(v, name):
    if type(v) is not list:
        raise TypeError(f"{name} must be list, got {type(v).__name__}")
    return v



def capped_stock_value(prices: list[int], cap: int, ops: list[int]) -> int:
    req_list(prices, "prices")
    req_list(ops, "ops")
    k = len(prices)
    if not (1 <= k <= 9):
        raise ValueError("K must be in 1..9")
    for p in prices:
        req_int(p, "price", 0, 1_000_000_000)
    req_int(cap, "cap", 1, 1_000_000_000)
    if len(ops) % 3 != 0 or len(ops) > 3000:
        raise ValueError("len(ops) must be a multiple of 3 and <= 3000")
    for v in ops:
        req_int(v, "op value")
    # validate every op before applying any
    for j in range(0, len(ops), 3):
        code, x, y = ops[j], ops[j + 1], ops[j + 2]
        if code not in (1, 2, 3):
            raise ValueError(f"bad op code {code}")
        req_int(x, "x", 0, k - 1)
        if code == 3:
            req_int(y, "y", 0, k - 1)
            if y == x:
                raise ValueError("MOVE requires y != x")
        else:
            req_int(y, "y", 0, I64_MAX)
    stock = [0] * k
    for j in range(0, len(ops), 3):
        code, x, y = ops[j], ops[j + 1], ops[j + 2]
        if code == 1:
            stock[x] = min(cap, stock[x] + y)
        elif code == 2:
            if stock[x] >= y:
                stock[x] -= y
        else:
            moved = min(stock[x], cap - stock[y])
            stock[x] -= moved
            stock[y] += moved
    return sum(s * p for s, p in zip(stock, prices))
