from collections import OrderedDict


def lru(cap: int, ops: list[int]) -> list[int]:
    cache = OrderedDict()
    out = []
    for j in range(0, len(ops) - len(ops) % 3, 3):
        op, key, value = ops[j], ops[j + 1], ops[j + 2]
        if op == 1:
            if key in cache:
                cache.move_to_end(key)
                out.append(cache[key])
            else:
                out.append(-1)
        elif op == 2:
            if cap <= 0:
                continue
            cache[key] = value
            cache.move_to_end(key)
            while len(cache) > cap:
                cache.popitem(last=False)
    return out
