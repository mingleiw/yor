"""Range validators for the program-scale sets (tasks_progdev.py p01-p06, tasks_progheld.py q01-q06).
Each checks exactly the value ranges that the task's spec states."""


def _len(a, lo, hi):
    return lo <= len(a) <= hi


def _all(a, lo, hi):
    return all(lo <= x <= hi for x in a)


def _text(a, n):
    """length 0..n, only code 10 and codes 32..126"""
    return len(a) <= n and all(x == 10 or 32 <= x <= 126 for x in a)


def _table(t):
    if not t or not 1 <= t[0] <= 6:
        return False
    c = t[0]
    return (len(t) - 1) % c == 0 and (len(t) - 1) // c <= 40 and _all(t[1:], -10 ** 6, 10 ** 6)


V2 = {
    "p01": lambda src: _text(src, 300),
    "p02": lambda src: _text(src, 300),
    "p03": lambda table, q: _table(table) and _len(q, 0, 120) and _all(q, 32, 126),
    "p04": lambda floors, cap, reqs: 2 <= floors <= 20 and 1 <= cap <= 8 and _len(reqs, 0, 160) and _all(reqs, -5, 250),
    "p05": lambda stream: _len(stream, 0, 300) and _all(stream, -1, 300),
    "p06": lambda src: _text(src, 300),
    "q01": lambda src: _text(src, 300),
    "q02": lambda src, times, goals: _text(src, 300) and len(times) == 26 and _all(times, -1, 1000)
                                     and _len(goals, 1, 10) and _all(goals, 0, 25),
    "q03": lambda script: _text(script, 300),
    "q04": lambda procs: _len(procs, 0, 300) and _all(procs, -1, 120),
    "q05": lambda size, ops: size % 4 == 0 and 4 <= size <= 400 and _len(ops, 0, 200) and _all(ops, -5, 500),
    "q06": lambda doc, path: _text(doc, 300) and _len(path, 0, 60) and _all(path, 32, 126),
}
