import re

_REGS = {"r%d" % i: i for i in range(8)}
_SIG = {
    "mov": "RV", "add": "RV", "sub": "RV", "mul": "RV", "div": "RV", "mod": "RV",
    "cmp": "VV",
    "jmp": "L", "jeq": "L", "jne": "L", "jlt": "L", "jgt": "L", "call": "L",
    "ret": "", "halt": "",
    "push": "V", "pop": "R", "out": "V",
}
_LO = -(2 ** 63)
_HI = 2 ** 63 - 1
_LIM = 10 ** 12


def _is_name(s):
    return re.fullmatch(r"[a-z_][a-z0-9_]*", s) is not None


def _classify(p):
    """Return ('R', idx), ('L', name), ('I', value) or None."""
    if _is_name(p):
        if p in _REGS:
            return ("R", _REGS[p])
        return ("L", p)
    if re.fullmatch(r"-?[0-9]+", p):
        v = int(p)
        if -_LIM <= v <= _LIM:
            return ("I", v)
    return None


def _tdiv(a, b):
    q = abs(a) // abs(b)
    if (a < 0) != (b < 0):
        q = -q
    return q


def _parse_line(line):
    k = line.find(";")
    if k >= 0:
        line = line[:k]
    if ":" in line:
        k = line.index(":")
        label = line[:k].strip(" ")
        instr = line[k + 1:]
    else:
        label = None
        instr = line
    instr = instr.strip(" ")
    if instr == "":
        return label, None, None
    sp = instr.find(" ")
    if sp < 0:
        mn, opt = instr, ""
    else:
        mn, opt = instr[:sp], instr[sp + 1:].strip(" ")
    ops = [] if opt == "" else [p.strip(" ") for p in opt.split(",")]
    return label, mn, ops


def asm_vm(src: list[int]) -> list[int]:
    text = "".join(chr(c) for c in src)
    parsed = [_parse_line(l) for l in text.split("\n")]

    defined = set()
    for label, _, _ in parsed:
        if label is not None and _is_name(label) and label not in _REGS:
            defined.add(label)

    seen = set()
    instrs = []
    labels = {}
    for ln, (label, mn, ops) in enumerate(parsed, 1):
        if label is not None:
            if not _is_name(label) or label in _REGS:
                return [-1, ln, 1]
            if label in seen:
                return [-1, ln, 4]
            seen.add(label)
            labels[label] = len(instrs)
        if mn is None:
            continue
        if mn not in _SIG:
            return [-1, ln, 2]
        cl = [_classify(p) for p in ops]
        if any(c is None for c in cl):
            return [-1, ln, 1]
        sig = _SIG[mn]
        if len(cl) != len(sig):
            return [-1, ln, 3]
        for slot, c in zip(sig, cl):
            if slot == "R" and c[0] != "R":
                return [-1, ln, 3]
            if slot == "V" and c[0] not in ("R", "I"):
                return [-1, ln, 3]
            if slot == "L" and c[0] != "L":
                return [-1, ln, 3]
        for c in cl:
            if c[0] == "L" and c[1] not in defined:
                return [-1, ln, 5]
        instrs.append((mn, cl))

    n = len(instrs)
    # resolve labels (labels dict filled with address at time seen = correct)
    regs = [0] * 8
    flag = 0
    data = []
    calls = []
    out = []
    pc = 0
    steps = 0
    status = 0

    def val(c):
        return regs[c[1]] if c[0] == "R" else c[1]

    while True:
        if pc == n:
            status = 0
            break
        if steps == 10000:
            status = 1
            break
        mn, cl = instrs[pc]
        nxt = pc + 1
        fail = 0
        if mn in ("mov", "add", "sub", "mul", "div", "mod"):
            r = cl[0][1]
            a = regs[r]
            b = val(cl[1])
            if mn == "mov":
                res = b
            elif mn == "add":
                res = a + b
            elif mn == "sub":
                res = a - b
            elif mn == "mul":
                res = a * b
            elif mn == "div":
                if b == 0:
                    fail = 2
                else:
                    res = _tdiv(a, b)
            else:
                if b == 0:
                    fail = 2
                else:
                    res = a - _tdiv(a, b) * b
            if not fail and mn != "mod" and not (_LO <= res <= _HI):
                fail = 3
            if not fail:
                regs[r] = res
        elif mn == "cmp":
            a, b = val(cl[0]), val(cl[1])
            flag = -1 if a < b else (1 if a > b else 0)
        elif mn in ("jmp", "jeq", "jne", "jlt", "jgt"):
            take = (mn == "jmp" or (mn == "jeq" and flag == 0) or (mn == "jne" and flag != 0)
                    or (mn == "jlt" and flag < 0) or (mn == "jgt" and flag > 0))
            if take:
                nxt = labels[cl[0][1]]
        elif mn == "call":
            if len(calls) >= 16:
                fail = 5
            else:
                calls.append(pc + 1)
                nxt = labels[cl[0][1]]
        elif mn == "ret":
            if not calls:
                fail = 5
            else:
                nxt = calls.pop()
        elif mn == "push":
            if len(data) >= 16:
                fail = 4
            else:
                data.append(val(cl[0]))
        elif mn == "pop":
            if not data:
                fail = 4
            else:
                regs[cl[0][1]] = data.pop()
        elif mn == "out":
            if len(out) >= 30:
                fail = 6
            else:
                out.append(val(cl[0]))
        elif mn == "halt":
            steps += 1
            status = 0
            break
        if fail:
            status = fail
            break
        steps += 1
        pc = nxt

    return [status, steps] + regs + out
