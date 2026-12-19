import re

_NAME = re.compile(r'[a-z_][a-z0-9_]*')
_IMM = re.compile(r'-?[0-9]+')
_REGS = {'r%d' % i: i for i in range(8)}
_SIG = {
    'mov': 'RV', 'add': 'RV', 'sub': 'RV', 'mul': 'RV', 'div': 'RV', 'mod': 'RV',
    'cmp': 'VV',
    'jmp': 'L', 'jeq': 'L', 'jne': 'L', 'jlt': 'L', 'jgt': 'L', 'call': 'L',
    'ret': '', 'push': 'V', 'pop': 'R', 'out': 'V', 'halt': '',
}
_LO = -(2 ** 63)
_HI = 2 ** 63 - 1
_IMM_MAX = 10 ** 12


def _parse_line(line):
    i = line.find(';')
    if i >= 0:
        line = line[:i]
    label = None
    j = line.find(':')
    if j >= 0:
        label = line[:j].strip(' ')
        instr = line[j + 1:]
    else:
        instr = line
    instr = instr.strip(' ')
    if instr == '':
        return label, None, None
    k = instr.find(' ')
    if k < 0:
        mn, opt = instr, ''
    else:
        mn, opt = instr[:k], instr[k + 1:].strip(' ')
    pieces = [] if opt == '' else [p.strip(' ') for p in opt.split(',')]
    return label, mn, pieces


def _valid_label(label):
    return label is not None and _NAME.fullmatch(label) is not None and label not in _REGS


def _classify(piece):
    if piece in _REGS:
        return ('R', _REGS[piece])
    if _NAME.fullmatch(piece):
        return ('L', piece)
    if _IMM.fullmatch(piece):
        v = int(piece)
        if -_IMM_MAX <= v <= _IMM_MAX:
            return ('I', v)
    return None


def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def asm_vm(src: list[int]) -> list[int]:
    text = ''.join(chr(c) for c in src)
    lines = [_parse_line(l) for l in text.split('\n')]

    defined = set()
    for label, _, _ in lines:
        if _valid_label(label):
            defined.add(label)

    seen = set()
    addr = {}
    prog = []
    for lineno, (label, mn, pieces) in enumerate(lines, 1):
        if label is not None:
            if not _valid_label(label):
                return [-1, lineno, 1]
            if label in seen:
                return [-1, lineno, 4]
            seen.add(label)
            addr[label] = len(prog)
        if mn is None:
            continue
        if mn not in _SIG:
            return [-1, lineno, 2]
        ops = []
        for p in pieces:
            o = _classify(p)
            if o is None:
                return [-1, lineno, 1]
            ops.append(o)
        sig = _SIG[mn]
        if len(ops) != len(sig):
            return [-1, lineno, 3]
        for kind, o in zip(sig, ops):
            if kind == 'R' and o[0] != 'R':
                return [-1, lineno, 3]
            if kind == 'V' and o[0] not in ('R', 'I'):
                return [-1, lineno, 3]
            if kind == 'L' and o[0] != 'L':
                return [-1, lineno, 3]
        for o in ops:
            if o[0] == 'L' and o[1] not in defined:
                return [-1, lineno, 5]
        prog.append((mn, ops))

    n = len(prog)
    regs = [0] * 8
    flag = 0
    ds = []
    cs = []
    out = []
    pc = 0
    steps = 0

    def val(o):
        return regs[o[1]] if o[0] == 'R' else o[1]

    while True:
        if pc == n:
            status = 0
            break
        if steps == 10000:
            status = 1
            break
        mn, ops = prog[pc]
        nxt = pc + 1
        fail = 0
        halt = False
        if mn in ('mov', 'add', 'sub', 'mul', 'div', 'mod'):
            r = ops[0][1]
            a = regs[r]
            b = val(ops[1])
            if mn == 'mov':
                res = b
            elif mn == 'add':
                res = a + b
            elif mn == 'sub':
                res = a - b
            elif mn == 'mul':
                res = a * b
            elif mn == 'div':
                if b == 0:
                    fail = 2
                else:
                    res = _tdiv(a, b)
            else:
                if b == 0:
                    fail = 2
                else:
                    res = a - _tdiv(a, b) * b
            if not fail and mn in ('add', 'sub', 'mul', 'div') and not (_LO <= res <= _HI):
                fail = 3
            if not fail:
                regs[r] = res
        elif mn == 'cmp':
            a = val(ops[0])
            b = val(ops[1])
            flag = -1 if a < b else (1 if a > b else 0)
        elif mn == 'jmp':
            nxt = addr[ops[0][1]]
        elif mn in ('jeq', 'jne', 'jlt', 'jgt'):
            cond = {'jeq': flag == 0, 'jne': flag != 0, 'jlt': flag < 0, 'jgt': flag > 0}[mn]
            if cond:
                nxt = addr[ops[0][1]]
        elif mn == 'call':
            if len(cs) >= 16:
                fail = 5
            else:
                cs.append(pc + 1)
                nxt = addr[ops[0][1]]
        elif mn == 'ret':
            if not cs:
                fail = 5
            else:
                nxt = cs.pop()
        elif mn == 'push':
            if len(ds) >= 16:
                fail = 4
            else:
                ds.append(val(ops[0]))
        elif mn == 'pop':
            if not ds:
                fail = 4
            else:
                regs[ops[0][1]] = ds.pop()
        elif mn == 'out':
            if len(out) >= 30:
                fail = 6
            else:
                out.append(val(ops[0]))
        elif mn == 'halt':
            halt = True
        if fail:
            status = fail
            break
        steps += 1
        if halt:
            status = 0
            break
        pc = nxt

    return [status, steps] + regs + out
