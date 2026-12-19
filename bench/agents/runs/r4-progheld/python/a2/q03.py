import re

_KEY = re.compile(r'[a-z]{1,8}')
_NUM = re.compile(r'-?[0-9]+')
LIM = 10 ** 12


def _iskey(s):
    return _KEY.fullmatch(s) is not None


def _num(s, lo, hi):
    if _NUM.fullmatch(s) is None:
        return None
    v = int(s)
    if v < lo or v > hi:
        return None
    return v


def kv_store(script: list[int]) -> list[int]:
    text = ''.join(chr(c) for c in script)
    store = {}  # key -> (value, deadline or None)
    clock = 0
    snaps = []
    out = []

    def is_live(e):
        return e is not None and (e[1] is None or e[1] > clock)

    def live(k):
        e = store.get(k)
        return e if is_live(e) else None

    def nlive():
        return sum(1 for e in store.values() if is_live(e))

    for line in text.split('\n'):
        words = [w for w in line.split(' ') if w]
        if not words:
            continue
        cmd, args = words[0], words[1:]
        na = len(args)
        res = [4, 0]
        if cmd == 'SET':
            if na == 2 and _iskey(args[0]):
                n = _num(args[1], -LIM, LIM)
                if n is not None:
                    store[args[0]] = (n, None)
                    res = [0, 0]
        elif cmd == 'GET':
            if na == 1 and _iskey(args[0]):
                e = live(args[0])
                res = [0, e[0]] if e else [1, 0]
        elif cmd == 'DEL':
            if na == 1 and _iskey(args[0]):
                e = live(args[0])
                if e:
                    del store[args[0]]
                    res = [0, e[0]]
                else:
                    res = [1, 0]
        elif cmd == 'INCR':
            if na in (1, 2) and _iskey(args[0]):
                n = 1 if na == 1 else _num(args[1], -LIM, LIM)
                if n is not None:
                    e = live(args[0])
                    new = (e[0] if e else 0) + n
                    if new < -LIM or new > LIM:
                        res = [2, 0]
                    else:
                        store[args[0]] = (new, e[1] if e else None)
                        res = [0, new]
        elif cmd == 'RENAME':
            if na == 2 and _iskey(args[0]) and _iskey(args[1]):
                a, b = args
                e = live(a)
                if not e:
                    res = [1, 0]
                else:
                    if a != b:
                        store[b] = e
                        del store[a]
                    res = [0, e[0]]
        elif cmd == 'EXPIRE':
            if na == 2 and _iskey(args[0]):
                t = _num(args[1], 1, LIM)
                if t is not None:
                    e = live(args[0])
                    if not e:
                        res = [1, 0]
                    else:
                        store[args[0]] = (e[0], clock + t)
                        res = [0, clock + t]
        elif cmd == 'TTL':
            if na == 1 and _iskey(args[0]):
                e = live(args[0])
                if not e:
                    res = [1, 0]
                elif e[1] is None:
                    res = [0, -1]
                else:
                    res = [0, e[1] - clock]
        elif cmd == 'TICK':
            if na == 1:
                n = _num(args[0], 0, LIM)
                if n is not None:
                    clock += n
                    res = [0, clock]
        elif cmd == 'COUNT':
            if na == 1:
                n = _num(args[0], -LIM, LIM)
                if n is not None:
                    res = [0, sum(1 for e in store.values() if is_live(e) and e[0] == n)]
        elif cmd == 'SUMPRE':
            if na == 1 and _iskey(args[0]):
                p = args[0]
                res = [0, sum(e[0] for k, e in store.items() if k.startswith(p) and is_live(e))]
        elif cmd == 'KEYS':
            if na == 0:
                res = [0, nlive()]
        elif cmd == 'BEGIN':
            if na == 0:
                if len(snaps) >= 5:
                    res = [5, 0]
                else:
                    snaps.append(dict(store))
                    res = [0, len(snaps)]
        elif cmd == 'COMMIT':
            if na == 0:
                if not snaps:
                    res = [3, 0]
                else:
                    snaps.pop()
                    res = [0, len(snaps)]
        elif cmd == 'ROLLBACK':
            if na == 0:
                if not snaps:
                    res = [3, 0]
                else:
                    store = snaps.pop()
                    res = [0, len(snaps)]
        out.extend(res)
    out.extend([nlive(), len(snaps)])
    return out
