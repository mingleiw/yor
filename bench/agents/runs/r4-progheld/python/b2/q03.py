import re

_KEY = re.compile(r"[a-z]{1,8}")
_NUM = re.compile(r"-?[0-9]+")
_LIM = 10 ** 12


def _key(w):
    return w if _KEY.fullmatch(w) else None


def _num(w, lo, hi):
    if not _NUM.fullmatch(w):
        return None
    v = int(w)
    if v < lo or v > hi:
        return None
    return v


def kv_store(script: list[int]) -> list[int]:
    text = "".join(chr(c) for c in script)
    store = {}  # key -> (value, deadline or None)
    snaps = []
    clock = 0
    out = []

    def live(k):
        e = store.get(k)
        if e is None:
            return None
        if e[1] is not None and e[1] <= clock:
            return None
        return e

    BAD = [4, 0]
    for line in text.split("\n"):
        words = [w for w in line.split(" ") if w != ""]
        if not words:
            continue
        cmd, args = words[0], words[1:]
        na = len(args)
        res = BAD
        if cmd == "SET":
            if na == 2:
                k = _key(args[0]); n = _num(args[1], -_LIM, _LIM)
                if k is not None and n is not None:
                    store[k] = (n, None)
                    res = [0, 0]
        elif cmd == "GET":
            if na == 1:
                k = _key(args[0])
                if k is not None:
                    e = live(k)
                    res = [1, 0] if e is None else [0, e[0]]
        elif cmd == "DEL":
            if na == 1:
                k = _key(args[0])
                if k is not None:
                    e = live(k)
                    if e is None:
                        res = [1, 0]
                    else:
                        del store[k]
                        res = [0, e[0]]
        elif cmd == "INCR":
            if na in (1, 2):
                k = _key(args[0])
                n = 1 if na == 1 else _num(args[1], -_LIM, _LIM)
                if k is not None and n is not None:
                    e = live(k)
                    new = (0 if e is None else e[0]) + n
                    if new < -_LIM or new > _LIM:
                        res = [2, 0]
                    else:
                        store[k] = (new, None if e is None else e[1])
                        res = [0, new]
        elif cmd == "RENAME":
            if na == 2:
                a = _key(args[0]); b = _key(args[1])
                if a is not None and b is not None:
                    e = live(a)
                    if e is None:
                        res = [1, 0]
                    else:
                        if a != b:
                            store[b] = e
                            del store[a]
                        res = [0, e[0]]
        elif cmd == "EXPIRE":
            if na == 2:
                k = _key(args[0]); t = _num(args[1], 1, _LIM)
                if k is not None and t is not None:
                    e = live(k)
                    if e is None:
                        res = [1, 0]
                    else:
                        store[k] = (e[0], clock + t)
                        res = [0, clock + t]
        elif cmd == "TTL":
            if na == 1:
                k = _key(args[0])
                if k is not None:
                    e = live(k)
                    if e is None:
                        res = [1, 0]
                    elif e[1] is None:
                        res = [0, -1]
                    else:
                        res = [0, e[1] - clock]
        elif cmd == "TICK":
            if na == 1:
                n = _num(args[0], 0, _LIM)
                if n is not None:
                    clock += n
                    res = [0, clock]
        elif cmd == "COUNT":
            if na == 1:
                n = _num(args[0], -_LIM, _LIM)
                if n is not None:
                    res = [0, sum(1 for k in store if live(k) is not None and store[k][0] == n)]
        elif cmd == "SUMPRE":
            if na == 1:
                p = _key(args[0])
                if p is not None:
                    res = [0, sum(store[k][0] for k in store if k.startswith(p) and live(k) is not None)]
        elif cmd == "KEYS":
            if na == 0:
                res = [0, sum(1 for k in store if live(k) is not None)]
        elif cmd == "BEGIN":
            if na == 0:
                if len(snaps) >= 5:
                    res = [5, 0]
                else:
                    snaps.append(dict(store))
                    res = [0, len(snaps)]
        elif cmd == "COMMIT":
            if na == 0:
                if not snaps:
                    res = [3, 0]
                else:
                    snaps.pop()
                    res = [0, len(snaps)]
        elif cmd == "ROLLBACK":
            if na == 0:
                if not snaps:
                    res = [3, 0]
                else:
                    store = snaps.pop()
                    res = [0, len(snaps)]
        out.extend(res)
    out.append(sum(1 for k in store if live(k) is not None))
    out.append(len(snaps))
    return out
