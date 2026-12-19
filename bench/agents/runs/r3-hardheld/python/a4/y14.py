def lfu(cap: int, ops: list[int]) -> list[int]:
    store: dict[int, list[int]] = {}  # key -> [value, count, last_used_tick]
    tick = 0
    out: list[int] = []
    for i in range(0, len(ops) - len(ops) % 3, 3):
        op, key, val = ops[i], ops[i + 1], ops[i + 2]
        if op == 1:
            if key in store:
                tick += 1
                e = store[key]
                e[1] += 1
                e[2] = tick
                out.append(e[0])
            else:
                out.append(-1)
        elif op == 2:
            if key in store:
                tick += 1
                e = store[key]
                e[0] = val
                e[1] += 1
                e[2] = tick
            else:
                if cap <= 0:
                    continue
                if len(store) >= cap:
                    victim = min(store, key=lambda k: (store[k][1], store[k][2]))
                    del store[victim]
                tick += 1
                store[key] = [val, 1, tick]
    return out
