class _Stop(Exception):
    def __init__(self, res):
        self.res = res


def _words(text, vars_, allow_bar):
    res = []
    for w in text.split(' '):
        if w == '':
            continue
        if len(w) == 1 and 'a' <= w <= 'z':
            res.append(ord(w) - 97)
        elif len(w) == 2 and w[0] == '$' and 'A' <= w[1] <= 'Z' and w[1] in vars_:
            res.extend(vars_[w[1]])
        elif allow_bar and w == '|':
            res.append('|')
        else:
            return None
    return res


def make_build(src: list[int], times: list[int], goals: list[int]) -> list[int]:
    text = ''.join(chr(c) for c in src)
    vars_ = {}
    rules = {}
    phony = set()
    for ln, line in enumerate(text.split('\n'), 1):
        h = line.find('#')
        if h >= 0:
            line = line[:h]
        if line.strip(' ') == '':
            continue
        eq = line.find('=')
        co = line.find(':')
        if eq >= 0 and (co < 0 or co > eq):
            name = line[:eq].strip(' ')
            if not (len(name) == 1 and 'A' <= name <= 'Z'):
                return [-1, ln]
            r = _words(line[eq + 1:], vars_, False)
            if r is None:
                return [-1, ln]
            vars_[name] = r
        elif co >= 0:
            tgt = line[:co].strip(' ')
            r = _words(line[co + 1:], vars_, True)
            if r is None:
                return [-1, ln]
            bars = sum(1 for x in r if x == '|')
            if tgt == '.PHONY':
                if bars:
                    return [-1, ln]
                phony.update(r)
            elif len(tgt) == 1 and 'a' <= tgt <= 'z':
                if bars > 1:
                    return [-1, ln]
                x = ord(tgt) - 97
                normal, oo = rules.setdefault(x, ([], []))
                if bars:
                    k = r.index('|')
                    normal.extend(r[:k])
                    oo.extend(r[k + 1:])
                else:
                    normal.extend(r)
            else:
                return [-1, ln]
        else:
            return [-1, ln]

    t = list(times)
    clock = [1 + max(t)]
    state = [0] * 26
    rebuilt = []

    def make(x, y):
        if state[x] == 2:
            return
        if state[x] == 1:
            raise _Stop([-3, x])
        if x not in rules and x not in phony:
            if t[x] >= 0:
                state[x] = 2
                return
            raise _Stop([-2, x, y])
        state[x] = 1
        normal, oo = rules.get(x, ([], []))
        for d in normal:
            make(d, x)
        for d in oo:
            make(d, x)
        if x in phony or t[x] == -1 or any(t[d] > t[x] for d in normal):
            rebuilt.append(x)
            t[x] = clock[0]
            clock[0] += 1
        state[x] = 2

    try:
        for g in goals:
            make(g, -1)
    except _Stop as e:
        return e.res
    return [len(rebuilt)] + rebuilt + [t[g] for g in goals]
