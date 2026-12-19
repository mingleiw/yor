import sys

sys.setrecursionlimit(max(sys.getrecursionlimit(), 10000))

_BAR = -1


def _words(text, vals, allow_bar):
    out = []
    for w in text.split(" "):
        if w == "":
            continue
        if len(w) == 1 and "a" <= w <= "z":
            out.append(ord(w) - 97)
        elif len(w) == 2 and w[0] == "$" and "A" <= w[1] <= "Z" and w[1] in vals:
            out.extend(vals[w[1]])
        elif allow_bar and w == "|":
            out.append(_BAR)
        else:
            return None
    return out


class _Stop(Exception):
    def __init__(self, res):
        self.res = res


def make_build(src: list[int], times: list[int], goals: list[int]) -> list[int]:
    text = "".join(chr(c) for c in src)
    vals = {}
    phony = set()
    has_rule = set()
    normal = [[] for _ in range(26)]
    order = [[] for _ in range(26)]
    for ln, line in enumerate(text.split("\n"), 1):
        h = line.find("#")
        if h >= 0:
            line = line[:h]
        if line.strip(" ") == "":
            continue
        eq = line.find("=")
        co = line.find(":")
        if eq >= 0 and (co < 0 or co > eq):
            name = line[:eq].strip(" ")
            if not (len(name) == 1 and "A" <= name <= "Z"):
                return [-1, ln]
            r = _words(line[eq + 1:], vals, False)
            if r is None:
                return [-1, ln]
            vals[name] = r
        elif co >= 0:
            name = line[:co].strip(" ")
            r = _words(line[co + 1:], vals, True)
            if r is None:
                return [-1, ln]
            if name == ".PHONY":
                if _BAR in r:
                    return [-1, ln]
                phony.update(r)
            elif len(name) == 1 and "a" <= name <= "z":
                if r.count(_BAR) > 1:
                    return [-1, ln]
                t = ord(name) - 97
                has_rule.add(t)
                if _BAR in r:
                    k = r.index(_BAR)
                    normal[t].extend(r[:k])
                    order[t].extend(r[k + 1:])
                else:
                    normal[t].extend(r)
            else:
                return [-1, ln]
        else:
            return [-1, ln]

    tm = list(times)
    clock = 1 + max(tm)
    state = [0] * 26  # 0 unmade, 1 in progress, 2 made
    rebuilt = []

    def make(x, y):
        nonlocal clock
        if state[x] == 2:
            return
        if state[x] == 1:
            raise _Stop([-3, x])
        if x not in has_rule and x not in phony:
            if tm[x] >= 0:
                state[x] = 2
                return
            raise _Stop([-2, x, y])
        state[x] = 1
        for d in normal[x]:
            make(d, x)
        for d in order[x]:
            make(d, x)
        if x in phony or tm[x] == -1 or any(tm[d] > tm[x] for d in normal[x]):
            rebuilt.append(x)
            tm[x] = clock
            clock += 1
        state[x] = 2

    try:
        for g in goals:
            make(g, -1)
    except _Stop as ex:
        return ex.res
    return [len(rebuilt)] + rebuilt + [tm[g] for g in goals]
