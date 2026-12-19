"""Program-scale dev set (p01-p06): each task is a small program of several interacting parts.

Every task has a reference (the decorated function) and an independent second
implementation (`brute`) written in a different style; harness.py gen asserts they agree
on every generated input."""
from common import *
import re

TASKS = []


def task(id, params, ret, spec, gen, edges, brute=None):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, gen=gen, edges=edges, brute=brute))
        return f
    return deco


def S(s):
    return codes(s)


def _txt(a):
    return "".join(chr(c) for c in a)


def _rtrunc(a, b):
    """quotient rounded toward zero"""
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


# ================================================================ p01 assembler + register VM
_A_OPS = {"mov": "RV", "add": "RV", "sub": "RV", "mul": "RV", "div": "RV", "mod": "RV", "cmp": "VV",
          "jmp": "L", "jeq": "L", "jne": "L", "jlt": "L", "jgt": "L", "call": "L", "ret": "",
          "push": "V", "pop": "R", "out": "V", "halt": ""}
_A_LIM = 10 ** 12


def _a_isname(t):
    if not t or not ("a" <= t[0] <= "z" or t[0] == "_"):
        return False
    return all("a" <= c <= "z" or "0" <= c <= "9" or c == "_" for c in t)


def _a_isreg(t):
    return len(t) == 2 and t[0] == "r" and "0" <= t[1] <= "7"


def _a_imm(t):
    s = t[1:] if t.startswith("-") else t
    if not s or not all("0" <= c <= "9" for c in s):
        return None
    v = int(t)
    return v if -_A_LIM <= v <= _A_LIM else None


def _a_operand(t):
    if _a_isreg(t):
        return ("R", int(t[1]))
    if _a_isname(t):
        return ("L", t)
    v = _a_imm(t)
    if v is not None:
        return ("I", v)
    return None


def _a_split(line):
    k = line.find(";")
    if k >= 0:
        line = line[:k]
    label = None
    k = line.find(":")
    if k >= 0:
        label, line = line[:k].strip(" "), line[k + 1:]
    ins = line.strip(" ")
    return label, ins


def _a_assemble(src):
    lines = _txt(src).split("\n")
    parsed = []
    defined = {}
    for no, line in enumerate(lines, 1):
        label, ins = _a_split(line)
        if label is not None and _a_isname(label) and not _a_isreg(label):
            defined.setdefault(label, no)
        parsed.append((label, ins))
    prog, addr = [], {}
    pending = []
    for no, (label, ins) in enumerate(parsed, 1):
        if label is not None:
            if not _a_isname(label) or _a_isreg(label):
                return [-1, no, 1]
            if defined[label] != no:
                return [-1, no, 4]
            pending.append(label)
        if not ins:
            continue
        sp = ins.find(" ")
        mn, rest = (ins, "") if sp < 0 else (ins[:sp], ins[sp:].strip(" "))
        if mn not in _A_OPS:
            return [-1, no, 2]
        ops = []
        if rest:
            for piece in rest.split(","):
                o = _a_operand(piece.strip(" "))
                if o is None:
                    return [-1, no, 1]
                ops.append(o)
        kinds = _A_OPS[mn]
        if len(ops) != len(kinds):
            return [-1, no, 3]
        for (k, _), want in zip(ops, kinds):
            if not (k == want or (want == "V" and k in "RI")):
                return [-1, no, 3]
        for k, v in ops:
            if k == "L" and v not in defined:
                return [-1, no, 5]
        for lb in pending:
            addr[lb] = len(prog)
        pending = []
        prog.append((mn, ops))
    for lb in pending:
        addr[lb] = len(prog)
    return [(mn, [(k, addr[v]) if k == "L" else (k, v) for k, v in ops]) for mn, ops in prog]


@task("p01", [("src", "[int]")], "[int]", """
Assemble and run a program for a small register machine. `src` is the
program text as ASCII codes (only code 10, the newline, and codes 32..126
occur). Return [-1, L, E] if the program has an assembly error (L is the
1-based line number, E the error code; see below). Otherwise run it and
return [S, N, r0, r1, r2, r3, r4, r5, r6, r7, o1, ..., ok]: S is the status
of the run, N the number of instructions executed, then the final values of
the eight registers, then the output values in the order they were output.

Reading a line. Split src at every newline (n newlines give n+1 lines,
numbered from 1). For each line:
1. Remove the first ';' and everything after it (a comment).
2. If what is left contains ':', the text before the first ':' with leading
   and trailing spaces removed is the line's label, and the text after that
   ':' is the instruction part. Otherwise the line has no label and all of
   it is the instruction part.
3. Remove leading and trailing spaces from the instruction part. If it is
   now empty the line has no instruction. Otherwise the mnemonic is the text
   before the first space (or all of it), and the operand text is the rest
   with leading and trailing spaces removed.
4. Empty operand text means no operands. Otherwise split it at every ','
   into pieces, and remove leading and trailing spaces from each piece.
Tokens. A name is one or more of the characters a-z, 0-9 and '_' that does
not start with a digit. The names r0 to r7 are registers; any other name is a
label name. An immediate is an optional '-' followed by one or more digits
(leading zeros allowed) with value between -10^12 and 10^12 inclusive.
Each piece must be a register, a label name or an immediate.

Instructions (R = a register, V = a register or an immediate, L = a label
name; F is a flag, initially 0):
  mov R,V   R = V                 add R,V   R = R + V
  sub R,V   R = R - V             mul R,V   R = R * V
  div R,V   R = R / V with the quotient rounded toward zero
  mod R,V   R = R - q*V where q is R / V rounded toward zero (the result is
            0 or has the sign of R)
  cmp V,V   F = -1, 0 or 1 if the first value is less than, equal to or
            greater than the second
  jmp L     jump to L          jeq L / jne L / jlt L / jgt L: jump to L if
            F = 0 / F != 0 / F < 0 / F > 0, otherwise go on to the next
  call L    push the address of the next instruction on the call stack and
            jump to L         ret       pop an address from the call stack
            and jump to it
  push V    push V on the data stack     pop R   pop the data stack into R
  out V     append V to the output       halt    stop the run
Mnemonics are lowercase and must match exactly.

Assembly errors. For each line, these checks are made in this order and the
first that fails gives the line's error code:
  1  the line has a label that is not a name, or is a register name
  4  the label was also a valid label on an earlier line
  2  the line has an instruction whose mnemonic is not in the table
  1  some operand piece is not a register, a label name or an immediate
  3  the number of operands or the kind of some operand is wrong
  5  some operand is a label name that is not defined
A label is defined if some line has it as a valid label (a name that is not
a register), whatever errors that line has otherwise. If any line has an
error, return the error of the lowest-numbered such line.

Addresses. The instructions are numbered 0, 1, 2, ... in line order. A label
stands for the address of the first instruction on its own line or a later
line, or the number of instructions if there is none.

Running. Registers start at 0, both stacks and the output start empty and
execution starts at address 0. Repeat: if the address equals the number of
instructions, the run ends with S = 0. Otherwise, if N = 10000, the run ends
with S = 1. Otherwise execute the instruction at the address. If it fails
(below), the run ends with S equal to the failure code, and the instruction
has no effect and is not counted. Otherwise N goes up by 1; halt then ends
the run with S = 0, and any other instruction moves on to the next address
or to its jump target. Failures:
  2  div or mod by 0
  3  the result of add, sub, mul or div is outside -2^63..2^63-1 (mod never
     fails this way: -2^63 mod -1 is 0)
  4  push when the data stack already holds 16 values, or pop when it is
     empty
  5  call when the call stack already holds 16 addresses, or ret when it is
     empty
  6  out when the output already holds 30 values
Values: src length 0 to 300.
""", None, [], brute=None)
def asm_vm(src):
    prog = _a_assemble(src)
    if prog and prog[0] == -1:
        return prog
    reg, flag, ds, cs, out = [0] * 8, 0, [], [], []
    pc = n = 0
    st = 0
    while True:
        if pc == len(prog):
            break
        if n == 10000:
            st = 1
            break
        mn, ops = prog[pc]
        val = [reg[v] if k == "R" else v for k, v in ops]
        nxt = pc + 1
        if mn in ("mov", "add", "sub", "mul", "div", "mod"):
            a, b = reg[ops[0][1]], val[1]
            if mn in ("div", "mod") and b == 0:
                st = 2
                break
            r = {"mov": lambda: b, "add": lambda: a + b, "sub": lambda: a - b, "mul": lambda: a * b,
                 "div": lambda: _rtrunc(a, b), "mod": lambda: a - _rtrunc(a, b) * b}[mn]()
            if not I64_MIN <= r <= I64_MAX:
                st = 3
                break
            reg[ops[0][1]] = r
        elif mn == "cmp":
            flag = (val[0] > val[1]) - (val[0] < val[1])
        elif mn == "jmp" or (mn == "jeq" and flag == 0) or (mn == "jne" and flag != 0) or \
                (mn == "jlt" and flag < 0) or (mn == "jgt" and flag > 0):
            nxt = val[0]
        elif mn == "call":
            if len(cs) == 16:
                st = 5
                break
            cs.append(pc + 1)
            nxt = val[0]
        elif mn == "ret":
            if not cs:
                st = 5
                break
            nxt = cs.pop()
        elif mn == "push":
            if len(ds) == 16:
                st = 4
                break
            ds.append(val[0])
        elif mn == "pop":
            if not ds:
                st = 4
                break
            reg[ops[0][1]] = ds.pop()
        elif mn == "out":
            if len(out) == 30:
                st = 6
                break
            out.append(val[0])
        n += 1
        if mn == "halt":
            break
        pc = nxt
    return [st, n] + reg + out


# ---- p01 independent implementation: regex tokenizer, two explicit passes, table-driven machine
_B_NAME = re.compile(r"[a-z_][a-z0-9_]*\Z")
_B_REG = re.compile(r"r[0-7]\Z")
_B_IMM = re.compile(r"-?[0-9]+\Z")
_B_SIG = {"mov": ["R", "V"], "add": ["R", "V"], "sub": ["R", "V"], "mul": ["R", "V"], "div": ["R", "V"],
          "mod": ["R", "V"], "cmp": ["V", "V"], "push": ["V"], "pop": ["R"], "out": ["V"], "ret": [],
          "halt": [], "jmp": ["L"], "jeq": ["L"], "jne": ["L"], "jlt": ["L"], "jgt": ["L"], "call": ["L"]}


def _asm_brute(src):
    text = "".join(map(chr, src))
    rows = []
    for raw in text.split("\n"):
        body = raw.split(";", 1)[0]
        lab = None
        if ":" in body:
            lab, body = body.split(":", 1)
            lab = lab.strip(" ")
        body = body.strip(" ")
        mn, opt = None, ""
        if body:
            m = re.match(r"([^ ]*)(.*)\Z", body, re.S)
            mn, opt = m.group(1), m.group(2).strip(" ")
        rows.append((lab, mn, opt))
    good = lambda l: l is not None and bool(_B_NAME.match(l)) and not _B_REG.match(l)
    labels = {r[0] for r in rows if good(r[0])}
    errors = []
    seen = set()
    for i, (lab, mn, opt) in enumerate(rows):
        code = 0
        if lab is not None and not good(lab):
            code = 1
        elif lab is not None and lab in seen:
            code = 4
        if lab is not None and good(lab):
            seen.add(lab)
        if not code and mn is not None:
            if mn not in _B_SIG:
                code = 2
            else:
                pieces = [] if opt == "" else [p.strip(" ") for p in opt.split(",")]
                kinds = []
                for p in pieces:
                    if _B_REG.match(p):
                        kinds.append("R")
                    elif _B_NAME.match(p):
                        kinds.append("L")
                    elif _B_IMM.match(p) and abs(int(p)) <= 10 ** 12:
                        kinds.append("I")
                    else:
                        kinds.append(None)
                want = _B_SIG[mn]
                if None in kinds:
                    code = 1
                elif len(kinds) != len(want) or any(not (k == w or (w == "V" and k != "L")) for k, w in zip(kinds, want)):
                    code = 3
                elif any(k == "L" and p not in labels for k, p in zip(kinds, pieces)):
                    code = 5
        if code:
            errors.append([-1, i + 1, code])
    if errors:
        return errors[0]
    # pass 2: addresses
    addr, code_ = {}, []
    for lab, mn, opt in rows:
        if lab is not None:
            addr[lab] = None
        if mn is not None:
            for k in addr:
                if addr[k] is None:
                    addr[k] = len(code_)
            code_.append((mn, [] if opt == "" else [p.strip(" ") for p in opt.split(",")]))
    for k in addr:
        if addr[k] is None:
            addr[k] = len(code_)
    R = {"r%d" % i: 0 for i in range(8)}

    def get(p):
        return R[p] if p in R else int(p)
    F = 0
    data, calls, outp = [], [], []
    ip = steps = 0
    status = 0
    lo, hi = -2 ** 63, 2 ** 63 - 1
    while ip < len(code_):
        if steps >= 10000:
            status = 1
            break
        mn, ps = code_[ip]
        fail = 0
        jump = None
        if mn in ("add", "sub", "mul", "div", "mod", "mov"):
            x, y = R[ps[0]], get(ps[1])
            if mn in ("div", "mod") and y == 0:
                fail = 2
            else:
                if mn == "div" or mn == "mod":
                    q = int(abs(x) // abs(y)) * (1 if (x < 0) == (y < 0) else -1)
                    res = q if mn == "div" else x - q * y
                else:
                    res = {"add": x + y, "sub": x - y, "mul": x * y, "mov": y}[mn]
                if res < lo or res > hi:
                    fail = 3
                else:
                    R[ps[0]] = res
        elif mn == "cmp":
            a, b = get(ps[0]), get(ps[1])
            F = 0 if a == b else (-1 if a < b else 1)
        elif mn in ("jmp", "jeq", "jne", "jlt", "jgt"):
            cond = {"jmp": True, "jeq": F == 0, "jne": F != 0, "jlt": F == -1, "jgt": F == 1}[mn]
            if cond:
                jump = addr[ps[0]]
        elif mn == "call":
            if len(calls) >= 16:
                fail = 5
            else:
                calls.append(ip + 1)
                jump = addr[ps[0]]
        elif mn == "ret":
            if calls:
                jump = calls.pop()
            else:
                fail = 5
        elif mn == "push":
            if len(data) >= 16:
                fail = 4
            else:
                data.append(get(ps[0]))
        elif mn == "pop":
            if data:
                R[ps[0]] = data.pop()
            else:
                fail = 4
        elif mn == "out":
            if len(outp) >= 30:
                fail = 6
            else:
                outp.append(get(ps[0]))
        if fail:
            status = fail
            break
        steps += 1
        if mn == "halt":
            break
        ip = ip + 1 if jump is None else jump
    return [status, steps] + [R["r%d" % i] for i in range(8)] + outp


# ---- p01 generator
_G_LABELS = ["loop", "top", "end", "f", "g", "skip", "a1", "_x", "done", "next"]


def _g_val(r, regs=True):
    c = r.random()
    if regs and c < 0.45:
        return "r%d" % r.randrange(8)
    if c < 0.8:
        return str(r.randint(-9, 20))
    return str(r.choice([0, -1, 1, 2 ** 31, -2 ** 32, 10 ** 12, -10 ** 12, 999999, r.randint(-10 ** 6, 10 ** 6), 7, 3]))


def _g_instr(r, labels):
    mn = r.choice(["mov", "mov", "add", "add", "sub", "mul", "div", "mod", "cmp", "jmp", "jeq", "jne", "jlt",
                   "jgt", "call", "ret", "push", "pop", "out", "out", "halt"])
    sig = _A_OPS[mn]
    ops = []
    for k in sig:
        if k == "R":
            ops.append("r%d" % r.randrange(8))
        elif k == "V":
            ops.append(_g_val(r))
        else:
            ops.append(r.choice(labels))
    sep = r.choice([",", ", ", " , ", ","])
    return mn + (" " * r.randint(1, 2) + sep.join(ops) if ops else "")


def _g_loop_prog(r):
    """structured program that usually terminates"""
    lines = []
    k = r.randint(1, 7)
    acc = "r%d" % r.randrange(1, 8)
    cnt = "r0"
    lines.append("mov %s, %d" % (cnt, k))
    lines.append("mov %s, %s" % (acc, _g_val(r, False)))
    lines.append("loop:")
    body = r.choice([["mul %s, %s" % (acc, r.choice(["2", "3", "-2", "10", "1000", "100000"]))],
                     ["add %s, %s" % (acc, _g_val(r))], ["out %s" % acc, "add %s, %s" % (acc, cnt)],
                     ["push %s" % acc], ["pop r5", "out r5"], ["mod %s, %s" % (acc, r.choice(["3", "-3", "0", "7", "r0"]))],
                     ["div %s, %s" % (acc, r.choice(["2", "-2", "r0", "3"]))], ["call f"]])
    lines += ["  " + b for b in body]
    if r.random() < 0.5:
        lines.append("  out " + acc)
    lines.append("  sub r0, 1")
    lines.append("  cmp r0, 0")
    lines.append("  " + r.choice(["jgt loop", "jne loop", "jgt loop", "jeq loop", "jlt loop"]))
    lines.append(r.choice(["halt", "out r0", "jmp end", "out " + acc]))
    if any("call f" in b for b in body) or r.random() < 0.3:
        lines += ["f: add r6, 1", "  " + r.choice(["ret", "ret", "call f", "out r6"]), r.choice(["ret", "halt", ""])]
    lines.append("end:" + r.choice(["", " out r1", " halt"]))
    return lines


def _g_mutate(r, lines):
    i = r.randrange(len(lines)) if lines else 0
    bad = r.choice(["foo r1", "mov r1", "mov 5, r1", "add r1, r9", "jmp nowhere", "1x: halt", "r3: halt",
                    "loop: out 1", "mov r1,, 2", "mov r1, 99999999999999", "jmp r1", "out loop", "halt 1",
                    "MOV r1, 2", "mov r1 2", "push", "a b: halt", "x::halt", "cmp 1, 2, 3", "pop 4",
                    "mov r1,-", "call", "ret r0", "mov r1, 1000000000001", "out -1000000000000"])
    if r.random() < 0.5 and lines:
        lines[i] = bad
    else:
        lines.insert(i, bad)
    return lines


def _gen_asm(r):
    c = r.random()
    if c < 0.45:
        lines = _g_loop_prog(r)
    elif c < 0.75:
        labels = r.sample(_G_LABELS, r.randint(1, 4))
        lines = []
        used = set()
        for _ in range(r.randint(1, 14)):
            pre = r.choice(["", "  "])
            if r.random() < 0.25:
                lb = r.choice(labels)
                if lb not in used or r.random() < 0.1:
                    used.add(lb)
                    pre = lb + ":" + r.choice(["", " "])
            lines.append(pre + _g_instr(r, labels))
        for lb in labels:
            if lb not in used and r.random() < 0.9:
                lines.insert(r.randrange(len(lines) + 1), lb + ":")
    elif c < 0.8:
        lines = r.choice([["l: out r0", "add r0, 1", "jmp l"], ["mov r2, 1", "l: add r2, r2", "jmp l"],
                          ["l: push r1", "add r1, 3", "jmp l"], ["l: add r3, 1", "cmp r3, 5000", "jlt l", "out r3"],
                          ["l: add r3, 1", "cmp r3, 3333", "jne l", "out r3", "halt"], ["f: out 1", "call f"],
                          ["mov r1, 2", "l: mul r1, r1", "out r1", "jmp l"], ["l: jmp l"]])
    else:
        lines = ["mov r1, " + r.choice(["-4294967296", "4294967296", "3037000499", "-3037000500", "1000000000000"]),
                 "mul r1, " + r.choice(["2147483648", "-2147483648", "3037000499", "r1", "1000000"]),
                 r.choice(["div r1, -1", "mod r1, -1", "sub r1, 1", "add r1, -1", "out r1", "mul r1, 2", "div r1, 0"]),
                 r.choice(["out r1", "halt", "sub r1, 9223372036854775807"[:20]])]
    if r.random() < 0.25:
        k = r.randrange(len(lines))
        lines[k] = lines[k] + r.choice([" ; comment", ";x: y", "   ;", " ; jmp: nowhere"])
    if r.random() < 0.33:
        lines = _g_mutate(r, lines)
    s = "\n".join(lines)
    if r.random() < 0.1:
        s += "\n"
    return [S(s[:300])]


_P01_EDGES = [
    [S("")], [S("\n\n")], [S("halt")], [S("out 5\nout -7")], [S("x:")], [S("jmp x\nx:")], [S("x: jmp x")],
    [S("mov r1, -4294967296\nmul r1, 2147483648\ndiv r1, -1")], [S("mov r1, -4294967296\nmul r1, 2147483648\nmod r1, -1")],
    [S("mov r1, -4294967296\nmul r1, 2147483648\nmov r2, r1\nsub r2, 1")], [S("mov r1, 7\nmod r1, -2\nmov r2, -7\nmod r2, 2\nmov r3, -7\ndiv r3, 2")],
    [S("mov r1, 5\ndiv r1, 0")], [S("pop r1")], [S("ret")], [S("f: call f")], [S("l: push 1\njmp l")], [S("l: out 1\njmp l")],
    [S("mov r1, 1000000000001")], [S("mov r1, -1000000000000\nmov r2, 0001000000000000")], [S("r8: out r8")],
    [S("r7: halt")], [S("a:\na: halt")], [S("halt\nfoo")], [S("jmp nowhere\nfoo")], [S("mov r1 , r2 ;; c\n ; only comment")],
    [S("mov r1,")], [S(" : halt")], [S("cmp 1, 2\njlt a\nout 1\na: out 2")], [S("x::")], [S("loop: sub r0, 1\njmp loop")],
    [S("MOV r1, 1")], [S("out  1 ,")], [S("call f\nhalt\nf: out 3\nret")], [S("mov r0,3\nl:out r0\nsub r0,1\ncmp r0,0\njgt l")],
]
TASKS[-1]["gen"] = _gen_asm
TASKS[-1]["edges"] = _P01_EDGES
TASKS[-1]["brute"] = _asm_brute


# ================================================================ p02 spreadsheet
_SP_LIM = 10 ** 15
_SP_CELLS = [c + str(r) for r in range(1, 7) for c in "ABCDEF"]


class _SpErr(Exception):
    pass


def _sp_tokens(s):
    toks, i = [], 0
    while i < len(s):
        c = s[i]
        if c == " ":
            i += 1
        elif c.isdigit():
            j = i
            while j < len(s) and s[j].isdigit():
                j += 1
            if j - i > 15:
                raise _SpErr
            toks.append(("N", int(s[i:j])))
            i = j
        elif "A" <= c <= "Z":
            j = i
            while j < len(s) and ("A" <= s[j] <= "Z" or s[j].isdigit()):
                j += 1
            w = s[i:j]
            if w in ("SUM", "MIN", "MAX", "IF"):
                toks.append(("F", w))
            elif len(w) == 2 and "A" <= w[0] <= "F" and "1" <= w[1] <= "6":
                toks.append(("C", w))
            else:
                raise _SpErr
            i = j
        elif c in "+-*/(),:":
            toks.append((c, c))
            i += 1
        else:
            raise _SpErr
    return toks


def _sp_parse(s):
    """returns an AST: ('n',v) ('c',name) ('neg',e) ('bin',op,a,b) ('agg',f,[items]) ('if',c,a,b) ('rng',p,q)"""
    toks = _sp_tokens(s) + [("$", "$")]
    pos = [0]

    def peek(k=0):
        return toks[pos[0] + k][0]

    def take(kind):
        if peek() != kind:
            raise _SpErr
        pos[0] += 1
        return toks[pos[0] - 1][1]

    def expr():
        e = term()
        while peek() in "+-":
            op = take(peek())
            e = ("bin", op, e, term())
        return e

    def term():
        e = unary()
        while peek() in ("*", "/"):
            op = take(peek())
            e = ("bin", op, e, unary())
        return e

    def unary():
        if peek() == "-":
            take("-")
            return ("neg", unary())
        return primary()

    def primary():
        k = peek()
        if k == "N":
            return ("n", take("N"))
        if k == "C":
            return ("c", take("C"))
        if k == "(":
            take("(")
            e = expr()
            take(")")
            return e
        if k == "F":
            f = take("F")
            take("(")
            if f == "IF":
                c = expr()
                take(",")
                a = expr()
                take(",")
                b = expr()
                take(")")
                return ("if", c, a, b)
            items = [item()]
            while peek() == ",":
                take(",")
                items.append(item())
            take(")")
            return ("agg", f, items)
        raise _SpErr

    def item():
        if peek() == "C" and peek(1) == ":":
            p = take("C")
            take(":")
            return ("rng", p, take("C"))
        return expr()
    e = expr()
    take("$")
    return e


def _sp_rect(p, q):
    c0, c1 = sorted((p[0], q[0]))
    r0, r1 = sorted((p[1], q[1]))
    return [chr(c) + chr(r) for r in range(ord(r0), ord(r1) + 1) for c in range(ord(c0), ord(c1) + 1)]


def _sp_refs(e, acc):
    k = e[0]
    if k == "c":
        acc.add(e[1])
    elif k == "rng":
        acc.update(_sp_rect(e[1], e[2]))
    elif k == "neg":
        _sp_refs(e[1], acc)
    elif k == "bin":
        _sp_refs(e[2], acc)
        _sp_refs(e[3], acc)
    elif k == "if":
        for x in e[1:]:
            _sp_refs(x, acc)
    elif k == "agg":
        for x in e[2]:
            _sp_refs(x, acc)
    return acc


@task("p02", [("src", "[int]")], "[int]", """
Evaluate a small spreadsheet. `src` is the sheet as ASCII codes (only code
10, the newline, and codes 32..126 occur). The grid has columns A to F and
rows 1 to 6; a cell name is an uppercase letter A-F followed by one digit
1-6, such as C4.

Lines. Split src at every newline into lines numbered from 1. A line that is
empty or holds only spaces is ignored. Every other line defines one cell and
is checked in this order (the first failing check gives the line's code):
  1  the line has no '=', or the text before its first '=', with leading and
     trailing spaces removed, is not a cell name
  2  the same cell was already defined on an earlier line
  3  the text after the first '=' is not a valid expression (below)
If some line fails, return [-1, L, E] for the lowest-numbered failing line L
with its code E.

Expressions. The text is split into tokens; spaces between tokens are
ignored and no token contains a space. Tokens are:
- a number: a maximal run of digits, at most 15 digits long (leading zeros
  allowed); a longer run makes the expression invalid;
- a word: a maximal run of uppercase letters A-Z and digits that starts with
  a letter. It must be a cell name or one of SUM, MIN, MAX, IF; any other
  word makes the expression invalid;
- one of the symbols + - * / ( ) , :
Any other character makes the expression invalid. The tokens must form an
expr in this grammar (unary minus binds tighter than * and /):
  expr    = term { ("+" | "-") term }
  term    = unary { ("*" | "/") unary }
  unary   = "-" unary | primary
  primary = number | cell | "(" expr ")"
          | ("SUM" | "MIN" | "MAX") "(" item { "," item } ")"
          | "IF" "(" expr "," expr "," expr ")"
  item    = cell ":" cell | expr
A range P:Q stands for every cell in the rectangle with corners P and Q
(either corner may come first), listed row by row from the top row down,
each row from left to right.

Cycles. Cell X refers to cell Y if Y is named in X's expression, either
directly or as a cell of a range (both branches of IF count). A defined cell
is in a cycle if, following refers-to steps from it through defined cells,
one can get back to it (A1=A1 is a cycle).

Values. Every cell gets a number or an error code: 1 cycle, 2 division by
zero, 3 out of range. A cell that is not defined has the number 0. A cell in
a cycle has error 1. Any other cell has the value of its expression:
- a number token is its value; a cell name is that cell's value;
- -u: the error of u if u is an error, else the negation of u;
- a op b: if a is an error, a's error; otherwise if b is an error, b's
  error; otherwise if op is / and b is 0, error 2; otherwise the result,
  where / is integer division rounded toward negative infinity (so -7/2 is
  -4 and 7/-2 is -4);
- SUM, MIN, MAX: take the values of the items in order (a range gives the
  values of its cells in range order). If any is an error the result is the
  first error in that order; otherwise the total, the smallest or the
  largest of them;
- IF(c, a, b): if c is an error, c's error; otherwise the value of a if
  c is not 0, else the value of b (an error in the branch not taken does
  not matter).
A number result of +, -, *, / or SUM outside -10^15..10^15 (inclusive) is
error 3 instead.

Output: 72 numbers, two for each cell in the order A1, B1, ..., F1, A2, ...,
F6: [0, 0] if the cell is not defined, [1, v] if its value is the number v,
[2, e] if its value is error e.
Values: src length 0 to 300.
""", None, [], brute=None)
def spreadsheet(src):
    lines = _txt(src).split("\n")
    defs = {}
    for no, line in enumerate(lines, 1):
        if not line.strip(" "):
            continue
        k = line.find("=")
        if k < 0:
            return [-1, no, 1]
        name = line[:k].strip(" ")
        if name not in _SP_CELLS:
            return [-1, no, 1]
        if name in defs:
            return [-1, no, 2]
        try:
            defs[name] = _sp_parse(line[k + 1:])
        except _SpErr:
            return [-1, no, 3]
    refs = {c: _sp_refs(e, set()) & set(defs) for c, e in defs.items()}
    cyc = set()
    for c in defs:  # DFS from c: can we return to c?
        stack, seen = list(refs[c]), set()
        while stack:
            x = stack.pop()
            if x == c:
                cyc.add(c)
                break
            if x in seen:
                continue
            seen.add(x)
            stack.extend(refs[x])
    memo = {}

    def cell(c):
        if c not in defs:
            return 0
        if c in cyc:
            return ("E", 1)
        if c not in memo:
            memo[c] = ev(defs[c])
        return memo[c]

    def chk(v):
        return ("E", 3) if not -_SP_LIM <= v <= _SP_LIM else v

    def ev(e):
        k = e[0]
        if k == "n":
            return e[1]
        if k == "c":
            return cell(e[1])
        if k == "neg":
            v = ev(e[1])
            return v if isinstance(v, tuple) else -v
        if k == "bin":
            a = ev(e[2])
            if isinstance(a, tuple):
                return a
            b = ev(e[3])
            if isinstance(b, tuple):
                return b
            op = e[1]
            if op == "/":
                return ("E", 2) if b == 0 else chk(a // b)
            return chk(a + b if op == "+" else a - b if op == "-" else a * b)
        if k == "if":
            c = ev(e[1])
            if isinstance(c, tuple):
                return c
            return ev(e[2]) if c != 0 else ev(e[3])
        vals = []
        for it in e[2]:
            if it[0] == "rng":
                vals += [cell(x) for x in _sp_rect(it[1], it[2])]
            else:
                vals.append(ev(it))
        for v in vals:
            if isinstance(v, tuple):
                return v
        f = e[1]
        return chk(sum(vals)) if f == "SUM" else min(vals) if f == "MIN" else max(vals)
    out = []
    for c in _SP_CELLS:
        if c not in defs:
            out += [0, 0]
        else:
            v = cell(c)
            out += [2, v[1]] if isinstance(v, tuple) else [1, v]
    return out


# ---- p02 independent implementation: regex lexer, precedence climbing straight to values (eager),
#      cycles by transitive closure
_SB_TOK = re.compile(r" *(?:(\d+)|([A-Z][A-Z0-9]*)|([-+*/(),:]))")


def _sheet_brute(src):
    text = "".join(map(chr, src))
    cells = ["%s%d" % (c, r) for r in range(1, 7) for c in "ABCDEF"]
    formulas = {}
    for idx, line in enumerate(text.split("\n")):
        if line.strip(" ") == "":
            continue
        if "=" not in line:
            return [-1, idx + 1, 1]
        lhs, rhs = line.split("=", 1)
        lhs = lhs.strip(" ")
        if not re.fullmatch(r"[A-F][1-6]", lhs):
            return [-1, idx + 1, 1]
        if lhs in formulas:
            return [-1, idx + 1, 2]
        toks, p = [], 0
        rest = rhs.rstrip(" ")
        ok = True
        while p < len(rest):
            m = _SB_TOK.match(rest, p)
            if not m:
                ok = False
                break
            p = m.end()
            if m.group(1) is not None:
                if len(m.group(1)) > 15:
                    ok = False
                    break
                toks.append(("num", int(m.group(1))))
            elif m.group(2) is not None:
                w = m.group(2)
                if re.fullmatch(r"[A-F][1-6]", w):
                    toks.append(("cell", w))
                elif w in ("SUM", "MIN", "MAX", "IF"):
                    toks.append(("fn", w))
                else:
                    ok = False
                    break
            else:
                toks.append(("sym", m.group(3)))
        if not ok or not _sb_valid(toks):
            return [-1, idx + 1, 3]
        formulas[lhs] = toks
    # references
    def rect(a, b):
        cs = range(min(ord(a[0]), ord(b[0])), max(ord(a[0]), ord(b[0])) + 1)
        rs = range(min(int(a[1]), int(b[1])), max(int(a[1]), int(b[1])) + 1)
        return ["%s%d" % (chr(c), r) for r in rs for c in cs]
    direct = {}
    for c, toks in formulas.items():
        s = set()
        for i, t in enumerate(toks):
            if t[0] == "cell":
                s.add(t[1])
                if i + 2 < len(toks) and toks[i + 1] == ("sym", ":"):
                    s.update(rect(t[1], toks[i + 2][1]))
        direct[c] = {x for x in s if x in formulas}
    reach = {c: set(direct[c]) for c in formulas}
    changed = True
    while changed:
        changed = False
        for c in formulas:
            new = set(reach[c])
            for x in reach[c]:
                new |= reach[x]
            if new != reach[c]:
                reach[c] = new
                changed = True
    cyc = {c for c in formulas if c in reach[c]}
    vals = {}
    order = sorted(formulas, key=lambda c: len(reach[c]))
    # evaluate in an order where every needed non-cycle cell is ready: repeat until fixed point
    pend = [c for c in formulas if c not in cyc]
    while pend:
        nxt = []
        for c in pend:
            if all(x in vals or x in cyc for x in direct[c]):
                vals[c] = _sb_eval(formulas[c], lambda x: ("E", 1) if x in cyc else vals.get(x, 0), rect)
            else:
                nxt.append(c)
        assert len(nxt) < len(pend)
        pend = nxt
    out = []
    for c in cells:
        if c not in formulas:
            out += [0, 0]
        elif c in cyc:
            out += [2, 1]
        else:
            v = vals[c]
            out += [2, v[1]] if isinstance(v, tuple) else [1, v]
    return out


def _sb_valid(toks):
    try:
        _sb_eval(toks, lambda x: 0, lambda a, b: [a, b])
        return True
    except SyntaxError:
        return False


def _sb_eval(toks, get, rect):
    """precedence climbing; errors are values ('E', code); syntax problems raise SyntaxError"""
    toks = toks + [("end", None)]
    i = [0]
    E = lambda v: isinstance(v, tuple)

    def lim(v):
        return v if abs(v) <= 10 ** 15 else ("E", 3)

    def nxt():
        t = toks[i[0]]
        i[0] += 1
        return t

    def expect(sym):
        if nxt() != ("sym", sym):
            raise SyntaxError

    def binop(op, a, b):
        if E(a):
            return a
        if E(b):
            return b
        if op == "/":
            if b == 0:
                return ("E", 2)
            q = abs(a) // abs(b)
            if (a < 0) != (b < 0):
                q = -q if abs(a) % abs(b) == 0 else -q - 1
            return lim(q)
        return lim({"+": a + b, "-": a - b, "*": a * b}[op])

    def parse(minp):
        left = atom()
        while True:
            t = toks[i[0]]
            prec = {"+": 1, "-": 1, "*": 2, "/": 2}.get(t[1]) if t[0] == "sym" else None
            if prec is None or prec < minp:
                return left
            i[0] += 1
            right = parse(prec + 1)
            left = binop(t[1], left, right)

    def atom():
        t = nxt()
        if t == ("sym", "-"):
            v = atom()
            return v if E(v) else -v
        if t[0] == "num":
            return t[1]
        if t[0] == "cell":
            return get(t[1])
        if t == ("sym", "("):
            v = parse(1)
            expect(")")
            return v
        if t[0] == "fn":
            expect("(")
            if t[1] == "IF":
                c = parse(1)
                expect(",")
                a = parse(1)
                expect(",")
                b = parse(1)
                expect(")")
                return c if E(c) else (a if c != 0 else b)
            vs = []
            while True:
                if toks[i[0]][0] == "cell" and toks[i[0] + 1] == ("sym", ":"):
                    p = nxt()[1]
                    nxt()
                    q = nxt()
                    if q[0] != "cell":
                        raise SyntaxError
                    vs += [get(x) for x in rect(p, q[1])]
                else:
                    vs.append(parse(1))
                t2 = nxt()
                if t2 == ("sym", ")"):
                    break
                if t2 != ("sym", ","):
                    raise SyntaxError
            errs = [v for v in vs if E(v)]
            if errs:
                return errs[0]
            return lim(sum(vs)) if t[1] == "SUM" else (min(vs) if t[1] == "MIN" else max(vs))
        raise SyntaxError
    v = parse(1)
    if toks[i[0]][0] != "end":
        raise SyntaxError
    return v


# ---- p02 generator
def _gsp_expr(r, depth, names):
    c = r.random()
    if depth <= 0 or c < 0.3:
        k = r.random()
        if k < 0.5:
            return r.choice(names)
        if k < 0.9:
            return str(r.choice([0, 1, 2, 3, 5, 7, 10, 100, r.randint(0, 50), 0]))
        return r.choice(["999999999999999", "1000000000", "31622776", "000012", "500000000000000"])
    if c < 0.6:
        op = r.choice(["+", "-", "*", "/", "/", "*", "-"])
        return _gsp_expr(r, depth - 1, names) + r.choice(["", " "]) + op + r.choice(["", " "]) + _gsp_expr(r, depth - 1, names)
    if c < 0.7:
        return "-" + _gsp_expr(r, depth - 1, names)
    if c < 0.78:
        return "(" + _gsp_expr(r, depth - 1, names) + ")"
    if c < 0.9:
        f = r.choice(["SUM", "MIN", "MAX"])
        items = []
        for _ in range(r.randint(1, 3)):
            if r.random() < 0.5:
                items.append(r.choice(names) + ":" + r.choice(names))
            else:
                items.append(_gsp_expr(r, depth - 1, names))
        return f + "(" + ",".join(items) + ")"
    return "IF(" + ",".join(_gsp_expr(r, depth - 1, names) for _ in range(3)) + ")"


def _gen_sheet(r):
    cols = "ABCDEF"[:r.randint(1, 6)]
    rows = r.randint(1, 6)
    names = [c + str(k) for k in range(1, rows + 1) for c in cols]
    k = r.randint(0 if r.random() < 0.03 else 1, min(len(names), 12))
    defined = r.sample(names, k)
    if r.random() < 0.5:  # acyclic by construction: refer only to earlier cells in the list
        lines = []
        for i, c in enumerate(defined):
            pool = defined[:i] + [x for x in names if x not in defined][:3]
            lines.append(c + "=" + (_gsp_expr(r, r.randint(0, 3), pool) if pool else str(r.randint(0, 9))))
    else:
        lines = [c + r.choice(["=", " = ", "= "]) + _gsp_expr(r, r.randint(0, 3), names) for c in defined]
    if r.random() < 0.15:
        lines.insert(r.randrange(len(lines) + 1), r.choice(["", "   "]))
    if r.random() < 0.25:
        bad = r.choice(["A1", "G1=1", "a1=2", "A0=1", "A1==1", "B2=", "B2=1+", "B2=SUM()", "B2=SUM(A1:)",
                        "B2=A1:B2", "B2=IF(1,2)", "B2=FOO(1)", "B2=A7", "B2=1 2", "B2=(1", "B2=1)", "B2=SUM(A1:B2:C3)",
                        "B2=1234567890123456", "B2=--3", "B2=A 1", "B2=sum(A1)", "B2=MAX(A1:F6,)", "B2=2*-3",
                        "B2=IF(A1:B1,1,2)", "B2=3%2", "AB=1", " C3 = 4 "])
        if lines and r.random() < 0.3:
            bad = lines[r.randrange(len(lines))].split("=")[0] + "=7"
        lines.insert(r.randrange(len(lines) + 1), bad)
    s = "\n".join(lines)
    if len(s) > 300:
        s = s[:300]
    return [S(s)]


_P02_EDGES = [
    [S("")], [S("A1=1")], [S("A1=A1")], [S("A1=B1\nB1=A1\nC1=A1+1\nD1=IF(1,5,A1)")], [S("A1=IF(0,A1,3)")],
    [S("A1=-7/2\nB1=7/-2\nC1=-(7/2)\nD1=-7/-2\nE1=0/5\nF1=1/0")], [S("A1=1/0\nB1=A1+C1\nC1=D1/0\nD1=0")],
    [S("A1=999999999999999*2\nB1=999999999999999+1\nC1=-999999999999999-2\nD1=1000000000000000/1")],
    [S("A1=SUM(A2:F6)\nF6=999999999999999\nE6=999999999999999")], [S("A1=MIN(F6:A2)\nB3=-4\nC2=MAX(B3,B3)")],
    [S("A1=SUM(A1:A1)")], [S("A1=1\nA1=2")], [S("A1")], [S("=1")], [S("A1=")], [S("A1=1234567890123456")],
    [S("A1=123456789012345")], [S("A1=A7")], [S("A1=2*-3\nB1=--3\nC1=-A1/4")], [S("A1=SUM(B1:B1,1,C1:C2)\nC2=1/0\nB1=1/0")],
    [S("A1=IF(B1,1/0,7)\nB1=0\nC1=IF(1/0,1,2)")], [S("A1=MAX(B1:C1)\nB1=C1\nC1=B1")], [S("  \nA1 = 5 \n\n G6=1")],
    [S("A1=sum(B1)")], [S("A1=SUM (B1, 2)")], [S("A1=31622777*31622777")], [S("A1=1000000000000000-1")],
    [S("A1=SUM(F6:A1)\nB2=1\nC3=2")], [S("A1=B1*C1\nB1=1000000000\nC1=1000000000\nD1=A1*A1")], [S("A1=IF(1,2,3,4)")],
]
TASKS[-1]["gen"] = _gen_sheet
TASKS[-1]["edges"] = _P02_EDGES
TASKS[-1]["brute"] = _sheet_brute


# ================================================================ p03 query engine
_Q_KW = {"SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET", "AND", "OR", "NOT",
         "COUNT", "SUM", "MIN", "MAX"}
_Q_LIM = 10 ** 18


class _QSyn(Exception):
    def __init__(self, k):
        self.k = k


class _QOvf(Exception):
    pass


def _q_lex(s):
    """list of (kind, value, position); kind: NUM ID KW SYM BAD"""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c == " ":
            i += 1
            continue
        j = i
        if c.isdigit():
            while j < len(s) and s[j].isdigit():
                j += 1
            out.append(("NUM", int(s[i:j]), i))
        elif "a" <= c <= "z":
            while j < len(s) and "a" <= s[j] <= "z":
                j += 1
            out.append(("ID", s[i:j], i))
        elif "A" <= c <= "Z":
            while j < len(s) and "A" <= s[j] <= "Z":
                j += 1
            w = s[i:j]
            out.append(("KW" if w in _Q_KW else "BAD", w, i))
            if w not in _Q_KW:
                break
        elif s[i:i + 2] in ("<=", ">=", "<>"):
            j = i + 2
            out.append(("SYM", s[i:j], i))
        elif c in ",()*+-=<>":
            j = i + 1
            out.append(("SYM", c, i))
        else:
            j = i + 1
            out.append(("BAD", c, i))
            break  # nothing after an invalid token matters
        i = j
    return out


def _q_parse(toks):
    """recursive descent; raises _QSyn(index of the first token that cannot continue a valid query)"""
    T = toks + [("END", None, -1)]
    p = [0]

    def at(kind, val=None):
        t = T[p[0]]
        return t[0] == kind and (val is None or t[1] == val)

    def eat(kind, val=None):
        if not at(kind, val):
            raise _QSyn(p[0])
        p[0] += 1
        return T[p[0] - 1][1]

    def expr():
        e = term()
        while at("SYM", "+") or at("SYM", "-"):
            op = eat("SYM")
            e = ("bin", op, e, term())
        return e

    def term():
        e = factor()
        while at("SYM", "*"):
            eat("SYM")
            e = ("bin", "*", e, factor())
        return e

    def factor():
        if at("SYM", "-"):
            eat("SYM")
            return ("neg", factor())
        if at("NUM"):
            return ("num", eat("NUM"))
        if at("ID"):
            return ("col", eat("ID"))
        raise _QSyn(p[0])

    def cond():
        c = andc()
        while at("KW", "OR"):
            eat("KW")
            c = ("or", c, andc())
        return c

    def andc():
        c = notc()
        while at("KW", "AND"):
            eat("KW")
            c = ("and", c, notc())
        return c

    def notc():
        if at("KW", "NOT"):
            eat("KW")
            return ("not", notc())
        if at("SYM", "("):
            eat("SYM")
            c = cond()
            eat("SYM", ")")
            return c
        a = expr()
        for op in ("=", "<>", "<", "<=", ">", ">="):
            if at("SYM", op):
                eat("SYM")
                return ("cmp", op, a, expr())
        raise _QSyn(p[0])

    def item():
        if at("KW", "COUNT"):
            eat("KW")
            eat("SYM", "(")
            eat("SYM", "*")
            eat("SYM", ")")
            return ("agg", "COUNT", None)
        for f in ("SUM", "MIN", "MAX"):
            if at("KW", f):
                eat("KW")
                eat("SYM", "(")
                e = expr()
                eat("SYM", ")")
                return ("agg", f, e)
        return expr()
    q = {"where": None, "group": None, "order": [], "limit": None, "offset": None}
    eat("KW", "SELECT")
    if at("SYM", "*"):
        eat("SYM")
        q["items"] = None
    else:
        q["items"] = [item()]
        while at("SYM", ","):
            eat("SYM")
            q["items"].append(item())
    if at("KW", "WHERE"):
        eat("KW")
        q["where"] = cond()
    if at("KW", "GROUP"):
        eat("KW")
        eat("KW", "BY")
        q["group"] = [eat("ID")]
        while at("SYM", ","):
            eat("SYM")
            q["group"].append(eat("ID"))
    if at("KW", "ORDER"):
        eat("KW")
        eat("KW", "BY")
        while True:
            n = eat("NUM")
            d = 1
            if at("KW", "ASC"):
                eat("KW")
            elif at("KW", "DESC"):
                eat("KW")
                d = -1
            q["order"].append((n, d))
            if not at("SYM", ","):
                break
            eat("SYM")
    if at("KW", "LIMIT"):
        eat("KW")
        q["limit"] = eat("NUM")
        if at("KW", "OFFSET"):
            eat("KW")
            q["offset"] = eat("NUM")
    eat("END")
    return q


def _q_walk(e, acc):
    """collect ('col', name) and ('num', v) leaves of expressions/conditions"""
    if e is None:
        return acc
    if e[0] in ("col", "num"):
        acc.append(e)
    elif e[0] == "agg":
        _q_walk(e[2], acc)
    else:
        for x in e[1:]:
            if isinstance(x, tuple):
                _q_walk(x, acc)
    return acc


@task("p03", [("table", "[int]"), ("q", "[int]")], "[int]", """
Run a query over a table of integers. `table` is [c, v1, v2, ...]: c is the
number of columns (1 to 6) and the values follow row by row (so there are
(length - 1) / c rows, 0 to 40 of them). The columns are named a, b, c, ...
in order (the first c lowercase letters). `q` is the query as ASCII codes.
Return [k, n, followed by the n result rows of k values each, row by row],
or [-1, p] for a syntax error, [-2, e] for a semantic error, [-3] for an
arithmetic overflow (all described below).

Tokens. Spaces separate tokens and are otherwise ignored. Reading from the
left, the next token is: a number (a maximal run of digits); an identifier
(a maximal run of lowercase letters); a keyword (a maximal run of uppercase
letters that is one of SELECT WHERE GROUP BY ORDER ASC DESC LIMIT OFFSET AND
OR NOT COUNT SUM MIN MAX); one of the symbols <= >= <> (two characters,
taken in preference to < and >) or , ( ) * + - = < >. Anything else (any
other character, or a run of uppercase letters that is not a keyword) is an
invalid token, and tokenizing stops there.

Grammar ([x] optional, {x} zero or more times, quoted words are tokens):
  query  = "SELECT" select ["WHERE" cond] ["GROUP" "BY" ident {"," ident}]
           ["ORDER" "BY" okey {"," okey}] ["LIMIT" number ["OFFSET" number]]
  select = "*" | item {"," item}
  item   = "COUNT" "(" "*" ")" | ("SUM" | "MIN" | "MAX") "(" expr ")" | expr
  okey   = number ["ASC" | "DESC"]
  cond   = conj {"OR" conj}         conj = neg {"AND" neg}
  neg    = "NOT" neg | "(" cond ")" | expr cmp expr
  cmp    = "=" | "<>" | "<" | "<=" | ">" | ">="
  expr   = term {("+" | "-") term}  term = factor {"*" factor}
  factor = "-" factor | number | ident
(Parentheses exist only around conditions, not in arithmetic.) If the token
sequence is not a query, let Tk be the first token such that the tokens up
to and including Tk are not the start of any query (an invalid token never
is), and return [-1, p] with p the 0-based position in q of Tk's first
character. If every prefix is the start of some query but the sequence is
not a whole query, p is the length of q.

Semantic errors, for a query with correct syntax (if several apply, return
the smallest code):
  1  an identifier is not the name of one of the table's columns
  2  the query is an aggregate query (it has GROUP BY, or some item is
     COUNT, SUM, MIN or MAX) and its select is "*", or some item that is an
     expr is not a single identifier that appears in the GROUP BY list
     (without GROUP BY, no such item is allowed)
  3  an okey number is 0 or greater than the number of result columns k
  4  some number token anywhere in the query is greater than 1000000
Semantic errors are checked before anything is evaluated: [-3] is returned only for a query with
correct syntax and no semantic error.
Result columns: k = c for "*", otherwise the number of items.

Evaluation. Arithmetic is on integers; a - b, a + b, a * b, -a as usual.
1. WHERE keeps the rows (in table order) for which cond is true; NOT, AND,
   OR and the comparisons have their usual meaning.
2. Not an aggregate query: each kept row gives one result row ("*" means
   all columns in order).
3. Aggregate query: the kept rows are put into groups, rows with equal
   values in every GROUP BY column forming one group; groups are ordered by
   their first row. Without GROUP BY there is exactly one group, holding all
   kept rows (possibly none). Each group gives one result row: an ident item
   gives the group's value of that column; COUNT(*) the number of rows; SUM
   the total of expr over the rows (0 if the group has no rows); MIN and MAX
   the smallest and largest value of expr, or 0 if the group has no rows.
4. ORDER BY sorts the result rows by result column number okey (1-based),
   the first okey first; ASC (the default) ascending, DESC descending. Rows
   that are equal on every okey keep their order.
5. OFFSET m drops the first m rows (none if absent); then LIMIT n keeps at
   most the first n rows.
Overflow: WHERE's expressions are evaluated for every table row, and select
expressions (including inside SUM, MIN, MAX) for every kept row, even rows
that LIMIT or OFFSET later drop; AND and OR evaluate both sides. If any
result of +, -, * or unary - in these evaluations, or any running total of a
SUM (adding the group's rows in order), is outside -10^18..10^18, return
[-3].
Values: q length 0 to 120, codes 32..126; table values -10^6 to 10^6.
""", None, [], brute=None)
def sql_query(table, q):
    c = table[0]
    data = table[1:]
    rows = [data[i:i + c] for i in range(0, len(data), c)]
    s = _txt(q)
    toks = _q_lex(s)
    try:
        Q = _q_parse(toks)
    except _QSyn as e:
        return [-1, toks[e.k][2] if e.k < len(toks) else len(s)]
    cols = {chr(97 + i): i for i in range(c)}
    items = Q["items"]
    leaves = []
    for it in (items or []):
        _q_walk(it, leaves)
    _q_walk(Q["where"], leaves)
    idents = [x[1] for x in leaves if x[0] == "col"] + (Q["group"] or [])
    nums = [x[1] for x in leaves if x[0] == "num"] + [n for n, _ in Q["order"]] + \
        [x for x in (Q["limit"], Q["offset"]) if x is not None]
    agg = Q["group"] is not None or any(it[0] == "agg" for it in (items or []))
    k = c if items is None else len(items)
    errs = []
    if any(x not in cols for x in idents):
        errs.append(1)
    if agg and (items is None or any(it[0] != "agg" and not (it[0] == "col" and it[1] in (Q["group"] or []))
                                     for it in items)):
        errs.append(2)
    if any(n < 1 or n > k for n, _ in Q["order"]):
        errs.append(3)
    if any(n > 10 ** 6 for n in nums):
        errs.append(4)
    if errs:
        return [-2, min(errs)]

    def chk(v):
        if not -_Q_LIM <= v <= _Q_LIM:
            raise _QOvf
        return v

    def ev(e, row):
        t = e[0]
        if t == "num":
            return e[1]
        if t == "col":
            return row[cols[e[1]]]
        if t == "neg":
            return chk(-ev(e[1], row))
        a, b = ev(e[2], row), ev(e[3], row)
        return chk(a + b if e[1] == "+" else a - b if e[1] == "-" else a * b)

    def cnd(e, row):
        t = e[0]
        if t == "not":
            return not cnd(e[1], row)
        if t in ("and", "or"):
            x, y = cnd(e[1], row), cnd(e[2], row)
            return (x and y) if t == "and" else (x or y)
        a, b = ev(e[2], row), ev(e[3], row)
        return {"=": a == b, "<>": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[e[1]]
    try:
        kept = [row for row in rows if Q["where"] is None or cnd(Q["where"], row)]
        if not agg:
            res = [list(row) if items is None else [ev(it, row) for it in items] for row in kept]
        else:
            gcols = [cols[g] for g in (Q["group"] or [])]
            groups = {}
            for row in kept:
                groups.setdefault(tuple(row[i] for i in gcols), []).append(row)
            if Q["group"] is None:
                groups = {(): kept}
            res = []
            for key, grp in groups.items():
                out = []
                for it in items:
                    if it[0] == "col":
                        out.append(grp[0][cols[it[1]]])
                    elif it[1] == "COUNT":
                        out.append(len(grp))
                    else:
                        vals = [ev(it[2], row) for row in grp]
                        if it[1] == "SUM":
                            tot = 0
                            for v in vals:
                                tot = chk(tot + v)
                            out.append(tot)
                        else:
                            out.append((min(vals) if it[1] == "MIN" else max(vals)) if vals else 0)
                res.append(out)
    except _QOvf:
        return [-3]
    for n, d in reversed(Q["order"]):
        res.sort(key=lambda r_: d * r_[n - 1])
    off = Q["offset"] or 0
    res = res[off:]
    if Q["limit"] is not None:
        res = res[:Q["limit"]]
    return [k, len(res)] + [v for r_ in res for v in r_]


# ---- p03 independent implementation: Earley recognizer for syntax (checks the "first bad token" rule
#      without relying on LL(1)), regex lexer, evaluation through Python expressions with a checked int
_QG = {
    "Q": [["SELECT", "SL", "W", "G", "O", "L"]],
    "SL": [["*"], ["ITEMS"]], "ITEMS": [["ITEM"], ["ITEMS", ",", "ITEM"]],
    "ITEM": [["E"], ["COUNT", "(", "*", ")"], ["SUM", "(", "E", ")"], ["MIN", "(", "E", ")"], ["MAX", "(", "E", ")"]],
    "W": [[], ["WHERE", "C"]], "G": [[], ["GROUP", "BY", "IDS"]], "IDS": [["id"], ["IDS", ",", "id"]],
    "O": [[], ["ORDER", "BY", "OIS"]], "OIS": [["OI"], ["OIS", ",", "OI"]], "OI": [["num"], ["num", "ASC"], ["num", "DESC"]],
    "L": [[], ["LIMIT", "num"], ["LIMIT", "num", "OFFSET", "num"]],
    "C": [["A"], ["C", "OR", "A"]], "A": [["N"], ["A", "AND", "N"]],
    "N": [["NOT", "N"], ["(", "C", ")"], ["E", "CMP", "E"]],
    "CMP": [["="], ["<>"], ["<"], ["<="], [">"], [">="]],
    "E": [["T"], ["E", "+", "T"], ["E", "-", "T"]], "T": [["F"], ["T", "*", "F"]], "F": [["-", "F"], ["num"], ["id"]],
}


def _q_nullable():
    nul, ch = set(), True
    while ch:
        ch = False
        for a, alts in _QG.items():
            if a not in nul and any(all(x in nul for x in alt) for alt in alts):
                nul.add(a)
                ch = True
    return nul


_QNUL = _q_nullable()


def _q_earley(terms):
    """returns (k, complete): k = number of tokens that form a viable prefix"""
    sets = [set()]
    start = ("S'", ("Q",), 0, 0)
    sets[0].add(start)

    def closure(i):
        work = list(sets[i])
        while work:
            lhs, rhs, dot, org = work.pop()
            if dot < len(rhs) and rhs[dot] in _QG:
                nt = rhs[dot]
                for alt in _QG[nt]:
                    it = (nt, tuple(alt), 0, i)
                    if it not in sets[i]:
                        sets[i].add(it)
                        work.append(it)
                if nt in _QNUL:
                    it = (lhs, rhs, dot + 1, org)
                    if it not in sets[i]:
                        sets[i].add(it)
                        work.append(it)
            elif dot == len(rhs):
                for l2, r2, d2, o2 in list(sets[org]):
                    if d2 < len(r2) and r2[d2] == lhs:
                        it = (l2, r2, d2 + 1, o2)
                        if it not in sets[i]:
                            sets[i].add(it)
                            work.append(it)
    closure(0)
    for k, t in enumerate(terms):
        nxt = {(l, r, d + 1, o) for (l, r, d, o) in sets[k] if d < len(r) and r[d] == t}
        if not nxt:
            return k, False
        sets.append(nxt)
        closure(k + 1)
    return len(terms), ("S'", ("Q",), 1, 0) in sets[-1]


class _CkInt(int):
    def _c(self, v):
        if not -10 ** 18 <= v <= 10 ** 18:
            raise OverflowError
        return _CkInt(v)

    def __add__(self, o):
        return self._c(int(self) + int(o))

    def __sub__(self, o):
        return self._c(int(self) - int(o))

    def __mul__(self, o):
        return self._c(int(self) * int(o))

    def __neg__(self):
        return self._c(-int(self))
    __radd__ = __add__
    __rmul__ = __mul__

    def __rsub__(self, o):
        return self._c(int(o) - int(self))


_QB_RE = re.compile(r"(\d+)|([a-z]+)|([A-Z]+)|(<=|>=|<>|[,()*+\-=<>])")


def _sql_brute(table, q):
    text = "".join(map(chr, q))
    toks = []  # (terminal, text, pos)
    p = 0
    while p < len(text):
        if text[p] == " ":
            p += 1
            continue
        m = _QB_RE.match(text, p)
        if not m:
            toks.append(("BAD", text[p], p))
            break
        w = m.group(0)
        if m.group(1):
            toks.append(("num", w, p))
        elif m.group(2):
            toks.append(("id", w, p))
        elif m.group(3):
            if w in ("SELECT", "WHERE", "GROUP", "BY", "ORDER", "ASC", "DESC", "LIMIT", "OFFSET", "AND", "OR",
                     "NOT", "COUNT", "SUM", "MIN", "MAX"):
                toks.append((w, w, p))
            else:
                toks.append(("BAD", w, p))
                break
        else:
            toks.append((w, w, p))
        p = m.end()
    k, ok = _q_earley([t[0] for t in toks])
    if k < len(toks):
        return [-1, toks[k][2]]
    if not ok:
        return [-1, len(text)]
    words = [t[1] for t in toks]
    ncol = table[0]
    rows = [table[1 + i:1 + i + ncol] for i in range(0, len(table) - 1, ncol)]
    # split into clauses by top-level keywords
    clause, cur = {}, None
    i = 0
    while i < len(words):
        w = words[i]
        if w in ("SELECT", "WHERE", "LIMIT", "OFFSET"):
            cur = w
            clause[cur] = []
        elif w in ("GROUP", "ORDER") and i + 1 < len(words) and words[i + 1] == "BY":
            cur = w
            clause[cur] = []
            i += 1
        else:
            clause[cur].append(toks[i])
        i += 1

    def split_commas(ts):
        parts, cur_, depth = [], [], 0
        for t in ts:
            if t[1] == "(":
                depth += 1
            if t[1] == ")":
                depth -= 1
            if t[1] == "," and depth == 0:
                parts.append(cur_)
                cur_ = []
            else:
                cur_.append(t)
        parts.append(cur_)
        return parts
    sel = clause["SELECT"]
    star = len(sel) == 1 and sel[0][1] == "*"
    items = [] if star else split_commas(sel)
    groupby = [t[1] for t in clause.get("GROUP", []) if t[0] == "id"]
    okeys = []
    for part in (split_commas(clause["ORDER"]) if "ORDER" in clause else []):
        okeys.append((int(part[0][1]), -1 if len(part) > 1 and part[1][1] == "DESC" else 1))
    allids = [t[1] for t in toks if t[0] == "id"]
    allnums = [int(t[1]) for t in toks if t[0] == "num"]
    colnames = "abcdef"[:ncol]
    isagg = "GROUP" in clause or any(it[0][0] in ("COUNT", "SUM", "MIN", "MAX") for it in items)
    width = ncol if star else len(items)
    codes_ = []
    if any(len(x) != 1 or x not in colnames for x in allids):
        codes_.append(1)
    if isagg:
        if star:
            codes_.append(2)
        for it in items:
            if it[0][0] not in ("COUNT", "SUM", "MIN", "MAX"):
                if not (len(it) == 1 and it[0][0] == "id" and it[0][1] in groupby):
                    codes_.append(2)
    if any(n == 0 or n > width for n, _ in okeys):
        codes_.append(3)
    if any(n > 1000000 for n in allnums):
        codes_.append(4)
    if codes_:
        return [-2, min(codes_)]

    def pyexpr(ts):
        out = []
        for t in ts:
            if t[0] == "num":
                out.append("_CkInt(%s)" % int(t[1]))
            elif t[0] == "id":
                out.append("_CkInt(row[%d])" % colnames.index(t[1]))
            else:
                out.append(t[1])
        return " ".join(out)

    def pycond(ts):
        # every maximal run of arithmetic tokens becomes one checked evaluation, recorded in a list
        out, run, exprs = [], [], []
        def flush():
            if run:
                exprs.append(pyexpr(run))
                out.append("V[%d]" % (len(exprs) - 1))
                run.clear()
        conv = {"AND": "and", "OR": "or", "NOT": "not", "=": "==", "<>": "!="}
        for t in ts:
            if t[0] in ("num", "id") or t[1] in ("+", "*") or (t[1] == "-"):
                run.append(t)
            else:
                flush()
                out.append(conv.get(t[1], t[1]))
        flush()
        return " ".join(out), exprs
    try:
        if "WHERE" in clause:
            cs, exprs = pycond(clause["WHERE"])
            kept = []
            for row in rows:
                V = [eval(x, {"_CkInt": _CkInt, "row": row}) for x in exprs]
                if eval(cs, {"V": V}):
                    kept.append(row)
        else:
            kept = list(rows)
        if not isagg:
            res = [list(r) for r in kept] if star else \
                [[int(eval(pyexpr(it), {"_CkInt": _CkInt, "row": row})) for it in items] for row in kept]
        else:
            idx = [colnames.index(g) for g in groupby]
            keys = []
            for row in kept:
                kk = tuple(row[j] for j in idx)
                if kk not in keys:
                    keys.append(kk)
            if "GROUP" not in clause:
                keys = [()]
            res = []
            for kk in keys:
                grp = [row for row in kept if tuple(row[j] for j in idx) == kk]
                line = []
                for it in items:
                    f = it[0][0]
                    if f == "COUNT":
                        line.append(len(grp))
                    elif f in ("SUM", "MIN", "MAX"):
                        vals = [int(eval(pyexpr(it[2:-1]), {"_CkInt": _CkInt, "row": row})) for row in grp]
                        if f == "SUM":
                            acc = _CkInt(0)
                            for v in vals:
                                acc = acc + v
                            line.append(int(acc))
                        else:
                            line.append((min(vals) if f == "MIN" else max(vals)) if vals else 0)
                    else:
                        line.append(grp[0][colnames.index(it[0][1])])
                res.append(line)
    except OverflowError:
        return [-3]
    import functools

    def cmpf(x, y):
        for n, d in okeys:
            if x[n - 1] != y[n - 1]:
                return d if x[n - 1] > y[n - 1] else -d
        return 0
    res = sorted(res, key=functools.cmp_to_key(cmpf))
    if "OFFSET" in clause:
        res = res[int(clause["OFFSET"][0][1]):]
    if "LIMIT" in clause:
        res = res[:int(clause["LIMIT"][0][1])]
    return [width, len(res)] + [v for r in res for v in r]


# ---- p03 generator
def _gq_expr(r, cols, d=0):
    c = r.random()
    if d > 2 or c < 0.45:
        k = r.random()
        if k < 0.6:
            return r.choice(cols)
        if k < 0.95:
            return str(r.choice([0, 1, 2, 3, 5, 10, 100, r.randint(0, 20), 1000000]))
        return r.choice(["1000001", "999999", "0000003"])
    if c < 0.85:
        return _gq_expr(r, cols, d + 1) + r.choice([" + ", " - ", " * ", "*", "-", " * "]) + _gq_expr(r, cols, d + 1)
    return "-" + _gq_expr(r, cols, d + 1)


def _gq_cond(r, cols, d=0):
    c = r.random()
    if d > 2 or c < 0.5:
        return _gq_expr(r, cols, 1) + " " + r.choice(["=", "<>", "<", "<=", ">", ">="]) + " " + _gq_expr(r, cols, 1)
    if c < 0.7:
        return _gq_cond(r, cols, d + 1) + r.choice([" AND ", " OR "]) + _gq_cond(r, cols, d + 1)
    if c < 0.85:
        return "NOT " + _gq_cond(r, cols, d + 1)
    return "(" + _gq_cond(r, cols, d + 1) + ")"


def _gen_sql(r):
    nc = r.randint(1, 6)
    nr = r.choice([0, 1, 2, 3, r.randint(0, 12), r.randint(0, 40), r.randint(4, 10)])
    big = r.random() < 0.15
    vals = []
    for _ in range(nc * nr):
        if big:
            vals.append(r.choice([10 ** 6, -10 ** 6, r.randint(-10 ** 6, 10 ** 6)]))
        else:
            vals.append(r.choice([r.randint(-3, 5), r.randint(0, 9), r.randint(-50, 50)]))
    table = [nc] + vals
    cols = [chr(97 + i) for i in range(nc)] + (["z"] if r.random() < 0.05 else [])
    agg = r.random() < 0.4
    if agg:
        gb = r.sample(cols, r.randint(0, min(2, len(cols))))
        items = list(gb) if r.random() < 0.9 else gb + [r.choice(cols)]
        for _ in range(r.randint(1, 3)):
            f = r.choice(["COUNT", "SUM", "MIN", "MAX"])
            items.append("COUNT(*)" if f == "COUNT" else f + "(" + _gq_expr(r, cols) + ")")
        r.shuffle(items)
        q = "SELECT " + ", ".join(items)
    else:
        gb = []
        items = ["*"] if r.random() < 0.2 else [_gq_expr(r, cols) for _ in range(r.randint(1, 3))]
        q = "SELECT " + ", ".join(items)
    if r.random() < 0.6:
        q += " WHERE " + _gq_cond(r, cols)
    if gb:
        q += " GROUP BY " + ", ".join(gb)
    k = nc if items == ["*"] else len(items)
    if r.random() < 0.6:
        q += " ORDER BY " + ", ".join(str(r.randint(1, k) if r.random() < 0.93 else r.choice([0, k + 1])) +
                                      r.choice(["", "", " ASC", " DESC"]) for _ in range(r.randint(1, 2)))
    if r.random() < 0.4:
        q += " LIMIT " + str(r.choice([0, 1, 2, 3, 5, 100]))
        if r.random() < 0.4:
            q += " OFFSET " + str(r.choice([0, 1, 2, 7]))
    if big and r.random() < 0.6:
        prod = "*".join(r.choice(cols[:nc]) for _ in range(r.randint(2, 4)))
        if r.random() < 0.3:
            prod += r.choice(["*1000000", "*-1", "+1000000", "-1"])
        if agg:
            q = q.replace("SELECT ", "SELECT SUM(" + prod + "), ", 1)
        elif r.random() < 0.5:
            q = q.replace("SELECT ", "SELECT " + prod + ", ", 1)
        else:
            q = q + (" AND " if " WHERE " in q else " WHERE ") + prod + " > 0"
    if r.random() < 0.25:  # syntax damage
        w = q.split(" ")
        k = r.random()
        i = r.randrange(len(w))
        if k < 0.3:
            del w[i]
        elif k < 0.6:
            w.insert(i, r.choice(["(", ")", ",", "BY", "FROM", "#", "=", "AND", "*", "LIMIT", "select", "1", "a"]))
        elif k < 0.8:
            w[i] = w[i].lower() if r.random() < 0.5 else w[i] + r.choice(["(", ";", "<", "!"])
        else:
            w = w[:i]
        q = " ".join(w)
    if r.random() < 0.08:
        q = r.choice(["  ", ""]) + q + r.choice(["  ", ""])
    return [table, S(q[:120])]


_P03_T = [3, 1, 5, 2, 2, 5, 7, 1, 9, 9, 2, -4, 0, 3, 3, 1]
_P03_EDGES = [
    [_P03_T, S("")], [_P03_T, S("SELECT")], [_P03_T, S("SELECT *")], [_P03_T, S("SELECT * ")], [_P03_T, S("SELECT a b")],
    [_P03_T, S("SELECT a, c WHERE b > 1 ORDER BY 2 DESC, 1")], [_P03_T, S("SELECT a, COUNT(*), SUM(c), MIN(b), MAX(b-c) GROUP BY a ORDER BY 1")],
    [_P03_T, S("SELECT COUNT(*), SUM(a), MIN(a), MAX(a) WHERE a > 100")], [_P03_T, S("SELECT * GROUP BY a")],
    [_P03_T, S("SELECT b GROUP BY a")], [_P03_T, S("SELECT a, SUM(b)")], [_P03_T, S("SELECT d")], [_P03_T, S("SELECT ab")],
    [_P03_T, S("SELECT a ORDER BY 2")], [_P03_T, S("SELECT a ORDER BY 0")], [_P03_T, S("SELECT 1000001")],
    [_P03_T, S("SELECT a LIMIT 1000000 OFFSET 99999999999999999999999")], [_P03_T, S("SELECT a ORDER BY 3, 9 LIMIT 2000000")],
    [_P03_T, S("SELECT d ORDER BY 5")], [_P03_T, S("SELECT a WHERE (a = 1")], [_P03_T, S("SELECT a WHERE (a + 1) = 2")],
    [_P03_T, S("SELECT a WHERE NOT NOT a = 1 OR b >= 2 AND c <> 3")], [_P03_T, S("SELECT a WHERE a < b < c")],
    [_P03_T, S("SELECT a+b*c, -a, a--b, - -c LIMIT 3 OFFSET 1")], [_P03_T, S("SELECT a OFFSET 1")], [_P03_T, S("select a")],
    [_P03_T, S("SELECT a FROM t")], [_P03_T, S("SELECT a#")], [_P03_T, S("SELECT a WHERE a => 1")], [_P03_T, S("SELECT a WHERE a =< 1")],
    [[1, 1000000, -1000000, 7], S("SELECT a*a*a WHERE a = 7")], [[1, 1000000, -1000000, 7], S("SELECT a WHERE a*a*a*a > 0")],
    [[1, 1000000, -1000000, 7], S("SELECT a WHERE a = 7 OR a*a*a*a > 0")], [[1, 1000000, 1000000], S("SELECT SUM(a*a*a) ")],
    [[1, 1000000, 1000000], S("SELECT SUM(a*a*1000000) GROUP BY a")], [[1, 1000000, -1000000], S("SELECT a*a*1000000 LIMIT 0")],
    [[2], S("SELECT COUNT(*), MIN(a), MAX(b), SUM(a)")], [[2], S("SELECT a, COUNT(*) GROUP BY a")], [[2, 1, 2], S("SELECT COUNT (*) , a GROUP BY b , a")],
    [_P03_T, S("SELECT COUNT(a)")], [_P03_T, S("SELECT SUM(*)")], [_P03_T, S("SELECT a ORDER BY 1 ASC DESC")], [_P03_T, S("SELECT a WHERE")],
    [_P03_T, S("SELECTa")], [_P03_T, S("SELECT a ORDER BY 1,")], [_P03_T, S("SELECT a GROUP BY a, a ORDER BY 1 DESC")],
]
TASKS[-1]["gen"] = _gen_sql
TASKS[-1]["edges"] = _P03_EDGES
TASKS[-1]["brute"] = _sql_brute


# ================================================================ p04 elevator
@task("p04", [("floors", "int"), ("cap", "int"), ("reqs", "[int]")], "[int]", """
Simulate one elevator. Floors are numbered 0 to floors-1 and the car holds
at most cap people. `reqs` is a flat list of requests of four numbers each:
[time, from, to, patience] meaning a person appears at floor `from` at tick
`time`, wants to go to floor `to`, and gives up after waiting more than
`patience` ticks. Requests are numbered 0, 1, 2, ... in list order.
If the length of reqs is not a multiple of 4, return [-1]. A request is
invalid if time is not in 0..200, from or to is not in 0..floors-1,
from = to, or patience < 0; invalid requests take no part in the
simulation. Return [moves, stops, p0, d0, p1, d1, ...]: the number of
one-floor moves and of stops the car made, then for each request its pickup
tick and drop-off tick; both are -2 for an invalid request and both are -3
for a person who gave up.

State. The car starts at floor 0, empty, with direction IDLE (the other
directions are UP and DOWN). Each floor has a line of waiting people. A
person wants UP if their `to` is above their `from`, otherwise DOWN.

Ticks t = 0, 1, 2, ... are simulated in order. Before each tick, if every
valid request has been delivered or has given up, the simulation ends (so
with no valid requests no tick is simulated). Each tick has four steps; p is
the car's floor at that moment:
1. Give up: every person still waiting (not yet in the car) with
   t > time + patience leaves their line for good.
2. Arrive: every valid request with time = t joins the back of the line at
   its `from` floor, in request order.
3. Choose direction. Let "room" mean that the number of people in the car
   whose `to` is not p is less than cap. Let
     targetUp   = someone in the car has `to` above p, or someone is
                  waiting at a floor above p;
     targetDown = the same with "below";
     hereUp     = there is room and someone waiting at p wants UP;
     hereDown   = there is room and someone waiting at p wants DOWN.
   If the direction is UP: it stays UP if targetUp or hereUp; otherwise it
   becomes DOWN if targetDown or hereDown; otherwise IDLE.
   If it is DOWN: the mirror image (stays DOWN if targetDown or hereDown;
   else UP if targetUp or hereUp; else IDLE).
   If it is IDLE: if someone is waiting at p, it becomes what the first
   person in p's line wants; otherwise, if someone is waiting anywhere, it
   becomes UP or DOWN toward the nearest floor where someone is waiting (if
   two floors are equally near, the lower one); otherwise it stays IDLE.
4. Act. The car stops if someone in the car has `to` = p, or there is room
   and someone waiting at p wants the car's (new) direction. If it stops
   (count one stop): first everyone in the car with `to` = p gets out (their
   drop-off tick is t); then the people in p's line who want the car's
   direction get in, front to back, while the car holds fewer than cap
   people (their pickup tick is t); everyone else stays in line in the same
   order. If it does not stop and the direction is UP or DOWN, the car moves
   one floor that way (count one move). If IDLE, nothing happens.
Values: 2 <= floors <= 20; 1 <= cap <= 8; reqs length 0 to 160, every value
between -5 and 250.
""", None, [], brute=None)
def elevator(floors, cap, reqs):
    if len(reqs) % 4:
        return [-1]
    R = [reqs[i:i + 4] for i in range(0, len(reqs), 4)]
    n = len(R)
    res = [[-2, -2] for _ in range(n)]
    valid = [0 <= t <= 200 and 0 <= f < floors and 0 <= g < floors and f != g and pa >= 0 for t, f, g, pa in R]
    for i in range(n):
        if valid[i]:
            res[i] = [None, None]
    lines = [[] for _ in range(floors)]
    car = []
    p, d = 0, 0  # d: 1 up, -1 down, 0 idle
    moves = stops = 0
    left = sum(valid)
    want = lambda i: 1 if R[i][2] > R[i][1] else -1
    t = 0
    while left:
        assert t < 100000
        for f in range(floors):
            keep = []
            for i in lines[f]:
                if t > R[i][0] + R[i][3]:
                    res[i] = [-3, -3]
                    left -= 1
                else:
                    keep.append(i)
            lines[f] = keep
        for i in range(n):
            if valid[i] and R[i][0] == t:
                lines[R[i][1]].append(i)
        room = sum(1 for i in car if R[i][2] != p) < cap
        tu = any(R[i][2] > p for i in car) or any(lines[f] for f in range(p + 1, floors))
        td = any(R[i][2] < p for i in car) or any(lines[f] for f in range(p))
        hu = room and any(want(i) == 1 for i in lines[p])
        hd = room and any(want(i) == -1 for i in lines[p])
        if d == 1:
            d = 1 if tu or hu else -1 if td or hd else 0
        elif d == -1:
            d = -1 if td or hd else 1 if tu or hu else 0
        else:
            if lines[p]:
                d = want(lines[p][0])
            else:
                fl = [f for f in range(floors) if lines[f]]
                if fl:
                    best = min(fl, key=lambda f: (abs(f - p), f))
                    d = 1 if best > p else -1
        if any(R[i][2] == p for i in car) or (room and any(want(i) == d for i in lines[p])):
            stops += 1
            for i in car:
                if R[i][2] == p:
                    res[i][1] = t
                    left -= 1
            car = [i for i in car if R[i][2] != p]
            keep = []
            for i in lines[p]:
                if want(i) == d and len(car) < cap:
                    car.append(i)
                    res[i][0] = t
                else:
                    keep.append(i)
            lines[p] = keep
        elif d:
            p += d
            moves += 1
        t += 1
    return [moves, stops] + [x for pr in res for x in pr]


# ---- p04 independent implementation: per-person status array, line order recomputed by (time, index)
def _elev_brute(floors, cap, reqs):
    if len(reqs) % 4 != 0:
        return [-1]
    m = len(reqs) // 4
    T_ = reqs[0::4]
    F_ = reqs[1::4]
    G_ = reqs[2::4]
    P_ = reqs[3::4]
    ok = [(0 <= T_[i] <= 200) and (0 <= F_[i] <= floors - 1) and (0 <= G_[i] <= floors - 1) and F_[i] != G_[i]
          and P_[i] >= 0 for i in range(m)]
    # status: 'future', 'wait', 'ride', 'done', 'quit', 'bad'
    st = ["future" if ok[i] else "bad" for i in range(m)]
    pick = [-2] * m
    drop = [-2] * m
    pos, dirn, mv, sp = 0, "idle", 0, 0
    tick = 0
    while any(s in ("future", "wait", "ride") for s in st):
        for i in range(m):
            if st[i] == "wait" and tick > T_[i] + P_[i]:
                st[i] = "quit"
        for i in range(m):
            if st[i] == "future" and T_[i] == tick:
                st[i] = "wait"
        waiting = sorted([i for i in range(m) if st[i] == "wait"], key=lambda i: (T_[i], i))
        riding = [i for i in range(m) if st[i] == "ride"]
        up = lambda i: G_[i] > F_[i]
        free = len([i for i in riding if G_[i] != pos]) < cap
        here = [i for i in waiting if F_[i] == pos]
        tgt_up = any(G_[i] > pos for i in riding) or any(F_[i] > pos for i in waiting)
        tgt_dn = any(G_[i] < pos for i in riding) or any(F_[i] < pos for i in waiting)
        h_up = free and any(up(i) for i in here)
        h_dn = free and any(not up(i) for i in here)
        if dirn == "up":
            dirn = "up" if (tgt_up or h_up) else ("down" if (tgt_dn or h_dn) else "idle")
        elif dirn == "down":
            dirn = "down" if (tgt_dn or h_dn) else ("up" if (tgt_up or h_up) else "idle")
        elif here:
            dirn = "up" if up(here[0]) else "down"
        elif waiting:
            dist = min(abs(F_[i] - pos) for i in waiting)
            target = pos - dist if any(F_[i] == pos - dist for i in waiting) else pos + dist
            dirn = "up" if target > pos else "down"
        same = lambda i: (dirn == "up" and up(i)) or (dirn == "down" and not up(i))
        if any(G_[i] == pos for i in riding) or (free and any(same(i) for i in here)):
            sp += 1
            for i in riding:
                if G_[i] == pos:
                    st[i] = "done"
                    drop[i] = tick
            load = len([i for i in riding if G_[i] != pos])
            for i in here:
                if same(i) and load < cap:
                    st[i] = "ride"
                    pick[i] = tick
                    load += 1
        elif dirn != "idle":
            pos += 1 if dirn == "up" else -1
            mv += 1
        tick += 1
    out = [mv, sp]
    for i in range(m):
        if st[i] == "quit":
            out += [-3, -3]
        else:
            out += [pick[i], drop[i]]
    return out


def _gen_elev(r):
    floors = r.choice([2, 3, 5, 8, r.randint(2, 20), 20])
    cap = r.choice([1, 1, 2, 3, 4, r.randint(1, 8), 8])
    n = r.choice([r.randint(0, 1), 1, 2, r.randint(1, 8), r.randint(5, 20), r.randint(10, 40)])
    burst = r.random() < 0.5
    reqs = []
    for _ in range(n):
        t = r.randint(0, 6) if burst else r.choice([r.randint(0, 30), r.randint(0, 200), 200])
        f = r.randrange(floors)
        g = r.randrange(floors)
        if f == g and r.random() < 0.85:
            g = (f + r.randint(1, floors - 1)) % floors
        pa = r.choice([100, 250, 100, 250, r.randint(0, 10), r.randint(0, 40), 0, 3])
        if r.random() < 0.06:
            k = r.randrange(4)
            bad = r.choice([-1, -5, 201, 250, floors, 21])
            if k == 0:
                t = bad if bad != floors else 201
            elif k == 1:
                f = bad
            elif k == 2:
                g = bad
            else:
                pa = r.choice([-1, -5])
        reqs += [t, f, g, pa]
    if r.random() < 0.04 and reqs:
        reqs = reqs[:-r.randint(1, 3)]
    return [floors, cap, reqs]


_P04_EDGES = [
    [5, 1, []], [5, 1, [0, 0, 0, 5]], [5, 1, [1, 2]], [2, 1, [0, 0, 1, 0]], [2, 1, [0, 1, 0, 0]], [2, 1, [0, 1, 0, 1]],
    [5, 1, [0, 4, 0, 100, 0, 0, 3, 100]], [5, 1, [0, 2, 4, 100, 0, 2, 0, 100]], [5, 2, [0, 2, 4, 100, 0, 2, 0, 100, 0, 2, 3, 100]],
    [6, 1, [0, 3, 1, 100, 0, 3, 5, 100]], [6, 1, [0, 2, 5, 100, 0, 3, 1, 100, 0, 4, 0, 100]], [3, 1, [0, 1, 2, 100, 0, 2, 1, 100]],
    [4, 1, [0, 0, 3, 100, 0, 3, 0, 100, 1, 3, 0, 100]], [20, 8, [200, 19, 0, 250]], [20, 8, [201, 19, 0, 250]],
    [5, 1, [0, 1, 4, -1, 0, 5, 1, 2, 0, -1, 1, 2, -1, 1, 2, 3]], [7, 1, [0, 3, 6, 100, 0, 3, 6, 1, 0, 3, 0, 100]],
    [9, 2, [0, 4, 0, 100, 0, 4, 8, 100, 0, 4, 8, 100, 0, 4, 0, 100]], [5, 1, [3, 2, 0, 0, 0, 4, 1, 50]],
    [10, 3, [0, 5, 9, 100, 0, 5, 9, 100, 0, 5, 9, 100, 0, 5, 9, 100, 0, 5, 1, 100]],
]
TASKS[-1]["gen"] = _gen_elev
TASKS[-1]["edges"] = _P04_EDGES
TASKS[-1]["brute"] = _elev_brute


# ================================================================ p05 packet receiver
def _pk_parse(st):
    pk, i = [], 0
    while i < len(st):
        if i + 3 > len(st):
            return len(pk)
        ty, seq, n = st[i], st[i + 1], st[i + 2]
        if ty not in (1, 2, 3) or not 0 <= seq <= 255 or not 0 <= n <= 8 or (ty != 1 and n != 0):
            return len(pk)
        if i + 3 + n + 1 > len(st):
            return len(pk)
        data = st[i + 3:i + 3 + n]
        if any(not 0 <= x <= 255 for x in data):
            return len(pk)
        pk.append((ty, seq, data, st[i + 3 + n], st[i:i + 3 + n]))
        i += 4 + n
    return pk


@task("p05", [("stream", "[int]")], "[int]", """
Simulate the receiving side of a simple packet protocol. `stream` is a
sequence of packets placed one after another. Each packet is
  [type, seq, n, d1, ..., dn, chk]
with type 1 (DATA), 2 (FIN) or 3 (RST), sequence number seq in 0..255, n
data bytes (0 <= n <= 8; n must be 0 for FIN and RST), each data byte in
0..255, and a checksum chk (any integer).
Parsing. Split the stream into packets from the start. If at some point the
next packet is not well formed (type not 1, 2 or 3; seq not in 0..255; n not
in 0..8, or not 0 for FIN or RST; a data byte not in 0..255; or the stream
ends before the packet does), return [-1, k] where k is the number of
well-formed packets before it. Nothing is processed in that case.
Checksum. A packet's checksum is correct if chk equals (1*type + 2*seq +
3*n + 4*d1 + 5*d2 + ... + (n+3)*dn) mod 251 (each field is multiplied by its
1-based position in the packet).

Receiver state: next = 0 (the sequence number it expects), a buffer of
packets received early (empty), the connection open, and these counters,
all 0: bad, dup, oow, full, late, resets. Sequence numbers wrap around: all
arithmetic on them is mod 256. Process the packets in order:
1. If the connection is closed, late goes up by 1 and nothing else happens.
2. Otherwise, if the checksum is wrong, bad goes up by 1 and nothing else
   happens.
3. Otherwise, by type:
   RST: the buffer is emptied, next = seq, and resets goes up by 1.
   DATA or FIN: let off = (seq - next) mod 256 (a value 0..255).
   - off < 8 (in the window): if a packet with this seq is already in the
     buffer, dup goes up by 1. Otherwise, if off > 0 and the buffer already
     holds 4 packets, full goes up by 1. Otherwise the packet is put into
     the buffer. Then delivery: while the buffer holds a packet whose seq is
     next, remove it; if it is DATA append its data bytes to the delivered
     output; next = next + 1; and if it was FIN, the connection becomes
     closed, the buffer is emptied and delivery stops.
   - off >= 248 (one of the 8 numbers just before next): dup goes up by 1.
   - otherwise: oow goes up by 1.
   Then (for every type, even when the packet was counted as dup, full or
   oow) the receiver sends the acknowledgement number next (its value after
   this packet).
Return [closed, bad, dup, oow, full, late, resets, buffered, k, b1, ..., bk,
m, a1, ..., am]: closed is 1 if the connection ended closed and 0 otherwise;
buffered is the number of packets left in the buffer; b1..bk are the
delivered data bytes in order; a1..am the acknowledgement numbers in the
order they were sent.
Values: stream length 0 to 300, every value between -1 and 300.
""", None, [], brute=None)
def packet_rx(stream):
    pk = _pk_parse(stream)
    if isinstance(pk, int):
        return [-1, pk]
    nxt, buf, closed = 0, {}, False
    bad = dup = oow = full = late = resets = 0
    out, acks = [], []
    for ty, seq, data, chk, fields in pk:
        if closed:
            late += 1
            continue
        if chk != sum((i + 1) * v for i, v in enumerate(fields)) % 251:
            bad += 1
            continue
        if ty == 3:
            buf, nxt = {}, seq
            resets += 1
        else:
            off = (seq - nxt) % 256
            if off < 8:
                if seq in buf:
                    dup += 1
                elif off > 0 and len(buf) >= 4:
                    full += 1
                else:
                    buf[seq] = (ty, data)
                while nxt in buf:
                    t2, d2 = buf.pop(nxt)
                    nxt = (nxt + 1) % 256
                    if t2 == 1:
                        out += d2
                    else:
                        closed = True
                        buf = {}
                        break
            elif off >= 248:
                dup += 1
            else:
                oow += 1
        acks.append(nxt)
    return [int(closed), bad, dup, oow, full, late, resets, len(buf), len(out)] + out + [len(acks)] + acks


# ---- p05 independent implementation: index-walking parser, explicit window lists, sorted pending list
def _pkt_brute(stream):
    packets = []
    pos = 0
    while pos != len(stream):
        rest = stream[pos:]
        if len(rest) < 3 or rest[0] not in (1, 2, 3) or rest[1] < 0 or rest[1] > 255 or rest[2] < 0 or rest[2] > 8:
            return [-1, len(packets)]
        if rest[0] in (2, 3) and rest[2] != 0:
            return [-1, len(packets)]
        size = rest[2] + 4
        if len(rest) < size or min(rest[3:3 + rest[2]] + [0]) < 0 or max(rest[3:3 + rest[2]] + [0]) > 255:
            return [-1, len(packets)]
        packets.append(rest[:size])
        pos += size
    expect = 0
    pending = []  # list of (seq, type, data)
    is_closed = 0
    cnt = {"bad": 0, "dup": 0, "oow": 0, "full": 0, "late": 0, "rst": 0}
    delivered, acks = [], []
    for p in packets:
        if is_closed:
            cnt["late"] += 1
            continue
        weights = range(1, len(p))
        if sum(w * v for w, v in zip(weights, p[:-1])) % 251 != p[-1]:
            cnt["bad"] += 1
            continue
        typ, seq, data = p[0], p[1], p[3:-1]
        if typ == 3:
            pending = []
            expect = seq
            cnt["rst"] += 1
        else:
            window = [(expect + i) % 256 for i in range(8)]
            before = [(expect - i) % 256 for i in range(1, 9)]
            if seq in window:
                if any(q == seq for q, _, _ in pending):
                    cnt["dup"] += 1
                elif seq != expect and len(pending) == 4:
                    cnt["full"] += 1
                else:
                    pending.append((seq, typ, data))
                progress = True
                while progress and not is_closed:
                    progress = False
                    for j, (q, t2, d2) in enumerate(pending):
                        if q == expect:
                            del pending[j]
                            expect = (expect + 1) % 256
                            if t2 == 2:
                                is_closed = 1
                                pending = []
                            else:
                                delivered.extend(d2)
                            progress = True
                            break
            elif seq in before:
                cnt["dup"] += 1
            else:
                cnt["oow"] += 1
        acks.append(expect)
    return [is_closed, cnt["bad"], cnt["dup"], cnt["oow"], cnt["full"], cnt["late"], cnt["rst"], len(pending),
            len(delivered)] + delivered + [len(acks)] + acks


def _pk_make(ty, seq, data, good=True):
    f = [ty, seq, len(data)] + data
    c = sum((i + 1) * v for i, v in enumerate(f)) % 251
    return f + [c if good else (c + 1 + (seq % 7)) % 251]


def _gen_pkt(r):
    base = r.choice([0, 0, 0, 250, 252, 255, r.randint(0, 255)])
    pkts = []
    if base:
        pkts.append((3, base, []))
    k = r.randint(0, 14)
    for i in range(k):
        pkts.append((1, (base + i) % 256, [r.randint(0, 255) if r.random() < 0.3 else r.randint(0, 20)
                                            for _ in range(r.choice([0, 1, 2, 3, r.randint(0, 8)]))]))
    if r.random() < 0.6:
        pkts.append((2, (base + k) % 256, []))
    if r.random() < 0.15:
        pkts.insert(r.randrange(len(pkts) + 1), (3, r.choice([0, base, (base + 3) % 256, 255]), []))
    # disorder
    mode = r.random()
    if mode < 0.3:
        r.shuffle(pkts)
    elif mode < 0.7:
        for _ in range(r.randint(1, 4)):
            if len(pkts) >= 2:
                i = r.randrange(len(pkts) - 1)
                j = min(len(pkts) - 1, i + r.randint(1, 6))
                pkts[i], pkts[j] = pkts[j], pkts[i]
    if r.random() < 0.4 and pkts:
        for _ in range(r.randint(1, 3)):
            pkts.insert(r.randrange(len(pkts) + 1), r.choice(pkts))
    if r.random() < 0.2:
        pkts.append((1, (base + r.randint(9, 247)) % 256, [1]))
    if r.random() < 0.2 and pkts:
        del pkts[r.randrange(len(pkts))]
    if r.random() < 0.3 and pkts:
        pkts.append(r.choice(pkts))
    st = []
    for p in pkts:
        st += _pk_make(*p, good=r.random() > 0.1)
    if r.random() < 0.12:
        k = r.random()
        if k < 0.3 and st:
            st = st[:-r.randint(1, 3)]
        elif k < 0.6:
            st += r.choice([[4, 0, 0, 0], [1, 256, 0, 0], [2, 0, 1, 5, 0], [1, 0, 9], [1, 0, 1, 300, 0], [3, -1, 0, 0], [0]])
        else:
            i = r.randrange(len(st) + 1)
            st[i:i] = [r.choice([-1, 300, 9])]
    return [st[:300]]


_P05_EDGES = [
    [[]], [[1]], [[1, 0]], [[1, 0, 0]], [[1, 0, 0, 2]], [[1, 0, 0, 3]], [_pk_make(2, 0, [])], [_pk_make(1, 0, [255] * 8)],
    [[2, 0, 1, 5, 0]], [[1, 0, 9, 0]], [[1, 0, 1, 256, 0]], [[4, 0, 0, 4]], [[1, 256, 0, 0]],
    [_pk_make(1, 1, [1]) + _pk_make(1, 0, [2]) + _pk_make(2, 2, []) + _pk_make(1, 3, [9])],
    [_pk_make(3, 254, []) + _pk_make(1, 1, [1]) + _pk_make(1, 255, [2]) + _pk_make(1, 254, [3]) + _pk_make(1, 0, [4])],
    [_pk_make(1, 1, []) + _pk_make(1, 2, []) + _pk_make(1, 3, []) + _pk_make(1, 4, []) + _pk_make(1, 5, []) + _pk_make(1, 0, [7])],
    [_pk_make(1, 1, []) + _pk_make(1, 2, []) + _pk_make(1, 3, []) + _pk_make(1, 4, []) + _pk_make(1, 1, []) + _pk_make(1, 0, [7])],
    [_pk_make(1, 7, [1]) + _pk_make(1, 8, [1]) + _pk_make(1, 248, [1]) + _pk_make(1, 247, [1])],
    [_pk_make(3, 5, []) + _pk_make(1, 4, [1]) + _pk_make(1, 253, [1]) + _pk_make(1, 252, [1])],
    [_pk_make(1, 0, [1], False) + _pk_make(1, 0, [2])], [_pk_make(2, 0, []) + [9, 9, 9]], [_pk_make(2, 0, []) + _pk_make(1, 0, [1], False)],
    [_pk_make(1, 2, [5]) + _pk_make(2, 1, []) + _pk_make(1, 0, [6])], [_pk_make(1, 0, [1]) + _pk_make(1, 0, [1])],
]
TASKS[-1]["gen"] = _gen_pkt
TASKS[-1]["edges"] = _P05_EDGES
TASKS[-1]["brute"] = _pkt_brute


# ================================================================ p06 tiny Lisp
import sys as _sys
_sys.setrecursionlimit(max(_sys.getrecursionlimit(), 20000))
_L_KW = ("define", "lambda", "if", "let", "begin")
_L_SYM = set("abcdefghijklmnopqrstuvwxyz0123456789+-*/<>=?!_")
_L_BUILTIN = {"+": (2,), "-": (1, 2), "*": (2,), "/": (2,), "mod": (2,), "<": (2,), "=": (2,), "print": (1,)}


class _LErr(Exception):
    def __init__(self, code):
        self.code = code


def _l_read(s):
    """returns list of forms, or ('err', pos). Ints are int, symbols are str, lists are list."""
    stack, top, i = [], [], 0
    while i < len(s):
        c = s[i]
        if c in " \n":
            i += 1
        elif c == ";":
            while i < len(s) and s[i] != "\n":
                i += 1
        elif c == "(":
            stack.append((i, []))
            i += 1
        elif c == ")":
            if not stack:
                return ("err", i)
            _, lst = stack.pop()
            (stack[-1][1] if stack else top).append(lst)
            i += 1
        else:
            j = i
            while j < len(s) and s[j] not in " \n;()":
                j += 1
            tok = s[i:j]
            if re.fullmatch(r"-?[0-9]+", tok):
                v = int(tok)
                if abs(v) > 10 ** 12:
                    return ("err", i)
                x = v
            elif all(ch in _L_SYM for ch in tok):
                x = tok
            else:
                return ("err", i)
            (stack[-1][1] if stack else top).append(x)
            i = j
    if stack:
        return ("err", len(s))
    return top


class _LClo:
    def __init__(self, params, body, env):
        self.params, self.body, self.env = params, body, env


@task("p06", [("src", "[int]")], "[int]", """
Run a program in a tiny Lisp. `src` is the program as ASCII codes (only
code 10, the newline, and codes 32..126 occur). Return [-1, p] for a syntax
error, otherwise [code, v1, ..., vk]: v1..vk are the values printed (in
order) and code is 0 if the program finished, or the error code of the first
error (the values printed before the error are still returned).

Reading. Spaces and newlines separate tokens; ';' starts a comment that runs
to the end of the line. '(' and ')' are tokens on their own. Any other
token is a maximal run of characters that are not space, newline, ';', '('
or ')': if it is an optional '-' followed by one or more digits it is an
integer, and its value must be between -10^12 and 10^12; otherwise every
character must be one of a-z 0-9 + - * / < > = ? ! _ and it is a symbol.
A program is a sequence of forms; a form is an integer, a symbol, or '('
followed by forms and ')'. Syntax errors, found by reading left to right,
with p the 0-based position: a ')' with no matching '(' (its position); a
bad token, an integer out of range or a symbol with another character (the
token's first position); a '(' still open at the end (p = length of src).

Values are integers and functions. Top-level forms are evaluated in order;
their values are thrown away. Evaluating a form:
- an integer is itself;
- a symbol: one of define lambda if let begin (the keywords) is error 6;
  otherwise its value in the innermost scope that binds it, else in the
  global scope, else error 1. The global scope starts with the built-in
  functions + - * / mod < = print;
- () is error 6;
- a list whose first element is a keyword is a special form. Its shape is
  checked before anything in it is evaluated; a wrong shape is error 6.
  "name" below means a symbol that is not a keyword; the names in one
  parameter list or one let are all different.
    (define name e)            only as a top-level form (a define anywhere
                               else is error 6): evaluate e and bind name
                               to it in the global scope
    (define (name p1 ... pk) e)  same as (define name (lambda (p1 ... pk) e))
    (lambda (p1 ... pk) e)     a function of k >= 0 parameters (names)
                               that remembers the scopes it was made in
    (if c a b)                 evaluate c; error 2 if it is a function;
                               then evaluate a if c is not 0, else b
    (let ((n1 e1) ... (nk ek)) body)  k >= 0; evaluate e1..ek in order in
                               the current scope, then body in a new scope
                               binding each ni to its value
    (begin e1 ... ek)          k >= 1; evaluate in order, value of the last
- any other list (f a1 ... ak) is a call: evaluate f, then a1..ak in order;
  if f's value is not a function, error 2; if it takes a different number
  of arguments, error 3. A lambda function evaluates its e in a new scope,
  inside the scopes it was made in, binding each parameter to its argument.
  Built-ins (all arguments must be integers, else error 2; arity is checked
  first): (+ x y), (* x y), (- x y), (- x) negation, (/ x y) the quotient
  rounded toward zero, (mod x y) = x - y*(x/y) with that quotient, (< x y)
  and (= x y) give 1 if true and 0 if false, (print x) appends x to the
  printed values and gives x.
Errors: 1 unbound symbol; 2 type; 3 arity; 4 division or mod by 0; 5 a
result of +, -, *, / outside -2^63..2^63-1 (mod never overflows); 6 bad
form; 7 a call of a lambda function while 100 lambda calls are already in
progress; 8 a call of a lambda function after 2000 lambda calls have
already been made (7 is checked before 8, both after arity); 9 a print
when 30 values have already been printed.
Values: src length 0 to 300.
""", None, [], brute=None)
def lisp_eval(src):
    forms = _l_read(_txt(src))
    if isinstance(forms, tuple):
        return [-1, forms[1]]
    G = dict((k, ("B", k)) for k in _L_BUILTIN)
    out = []
    st = {"active": 0, "made": 0}
    LO, HI = -2 ** 63, 2 ** 63 - 1
    isname = lambda x: isinstance(x, str) and x not in _L_KW

    def params_ok(ps):
        return isinstance(ps, list) and all(isname(p) for p in ps) and len(set(ps)) == len(ps)

    def look(x, env):
        if x in _L_KW:
            raise _LErr(6)
        e = env
        while e is not None:
            if x in e[0]:
                return e[0][x]
            e = e[1]
        if x in G:
            return G[x]
        raise _LErr(1)

    def ev(x, env, top=False):
        if isinstance(x, int):
            return x
        if isinstance(x, str):
            return look(x, env)
        if not x:
            raise _LErr(6)
        h = x[0]
        if isinstance(h, str) and h in _L_KW:
            if h == "define":
                if not top or len(x) != 3:
                    raise _LErr(6)
                if isname(x[1]):
                    G[x[1]] = ev(x[2], env)
                elif isinstance(x[1], list) and x[1] and isname(x[1][0]) and params_ok(x[1][1:]):
                    G[x[1][0]] = _LClo(x[1][1:], x[2], env)
                else:
                    raise _LErr(6)
                return None
            if h == "lambda":
                if len(x) != 3 or not params_ok(x[1]):
                    raise _LErr(6)
                return _LClo(x[1], x[2], env)
            if h == "if":
                if len(x) != 4:
                    raise _LErr(6)
                c = ev(x[1], env)
                if not isinstance(c, int):
                    raise _LErr(2)
                return ev(x[2] if c != 0 else x[3], env)
            if h == "let":
                if len(x) != 3 or not isinstance(x[1], list) or \
                        not all(isinstance(b, list) and len(b) == 2 and isname(b[0]) for b in x[1]) or \
                        len({b[0] for b in x[1]}) != len(x[1]):
                    raise _LErr(6)
                vals = [ev(b[1], env) for b in x[1]]
                return ev(x[2], ({b[0]: v for b, v in zip(x[1], vals)}, env))
            if len(x) < 2:
                raise _LErr(6)
            v = None
            for y in x[1:]:
                v = ev(y, env)
            return v
        f = ev(h, env)
        args = [ev(y, env) for y in x[1:]]
        if isinstance(f, _LClo):
            if len(args) != len(f.params):
                raise _LErr(3)
            if st["active"] >= 100:
                raise _LErr(7)
            if st["made"] >= 2000:
                raise _LErr(8)
            st["active"] += 1
            st["made"] += 1
            try:
                return ev(f.body, (dict(zip(f.params, args)), f.env))
            finally:
                st["active"] -= 1
        if not (isinstance(f, tuple) and f[0] == "B"):
            raise _LErr(2)
        name = f[1]
        if len(args) not in _L_BUILTIN[name]:
            raise _LErr(3)
        if not all(isinstance(a, int) for a in args):
            raise _LErr(2)
        if name == "print":
            if len(out) >= 30:
                raise _LErr(9)
            out.append(args[0])
            return args[0]
        if name == "-" and len(args) == 1:
            r = -args[0]
        else:
            a, b = args
            if name in ("/", "mod") and b == 0:
                raise _LErr(4)
            if name == "<":
                return int(a < b)
            if name == "=":
                return int(a == b)
            if name == "mod":
                return a - b * _rtrunc(a, b)
            r = {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: _rtrunc(a, b)}[name]()
        if not LO <= r <= HI:
            raise _LErr(5)
        return r
    try:
        for f in forms:
            ev(f, None, True)
    except _LErr as e:
        return [e.code] + out
    return [0] + out


# ---- p06 independent implementation: regex reader, compile forms to Python closures with deferred errors
class _LB(Exception):
    pass


def _lisp_brute(src):
    s = "".join(map(chr, src))
    # reader
    tokens = []
    for m in re.finditer(r";[^\n]*|[ \n]+|\(|\)|[^ \n;()]+", s):
        t = m.group(0)
        if t[0] in " \n;":
            continue
        tokens.append((t, m.start()))
    out_forms, stk = [], [[]]
    for t, p in tokens:
        if t == "(":
            stk.append([])
        elif t == ")":
            if len(stk) == 1:
                return [-1, p]
            done = stk.pop()
            stk[-1].append(("list", done))
        elif re.fullmatch(r"-?\d+", t):
            if not -10 ** 12 <= int(t) <= 10 ** 12:
                return [-1, p]
            stk[-1].append(("int", int(t)))
        elif re.fullmatch(r"[a-z0-9+\-*/<>=?!_]+", t):
            stk[-1].append(("sym", t))
        else:
            return [-1, p]
    if len(stk) > 1:
        return [-1, len(s)]
    KW = {"define", "lambda", "if", "let", "begin"}
    printed = []
    counters = [0, 0]  # in progress, total

    class Fn:
        def __init__(self, n, run):
            self.n, self.run = n, run

    def fail(code):
        def r(env):
            raise _LB(code)
        return r

    def err(code):
        raise _LB(code)

    def is_name(node):
        return node[0] == "sym" and node[1] not in KW

    def plist(node):
        if node[0] != "list" or not all(is_name(q) for q in node[1]):
            return None
        names = [q[1] for q in node[1]]
        return names if len(set(names)) == len(names) else None

    def make_fn(names, body_code, env):
        def run(args):
            if counters[0] >= 100:
                err(7)
            if counters[1] >= 2000:
                err(8)
            counters[0] += 1
            counters[1] += 1
            try:
                return body_code([dict(zip(names, args))] + env)
            finally:
                counters[0] -= 1
        return Fn(len(names), run)

    def builtin(name):
        def chk(v):
            if v < -(1 << 63) or v > (1 << 63) - 1:
                err(5)
            return v

        def q(a, b):
            if b == 0:
                err(4)
            t = abs(a) // abs(b)
            return t if (a < 0) == (b < 0) else -t

        def run(args):
            ar = {"-": (1, 2), "print": (1,)}.get(name, (2,))
            if len(args) not in ar:
                err(3)
            if any(isinstance(a, Fn) for a in args):
                err(2)
            if name == "print":
                if len(printed) == 30:
                    err(9)
                printed.append(args[0])
                return args[0]
            if name == "-":
                return chk(-args[0]) if len(args) == 1 else chk(args[0] - args[1])
            a, b = args
            if name == "+":
                return chk(a + b)
            if name == "*":
                return chk(a * b)
            if name == "/":
                return chk(q(a, b))
            if name == "mod":
                return a - b * q(a, b)
            if name == "<":
                return 1 if a < b else 0
            return 1 if a == b else 0
        f = Fn(-1, run)
        f.builtin = True
        return f
    globals_ = {n: builtin(n) for n in ["+", "-", "*", "/", "mod", "<", "=", "print"]}

    def comp(node, top=False):
        kind, val = node
        if kind == "int":
            return lambda env: val
        if kind == "sym":
            if val in KW:
                return fail(6)

            def get(env):
                for fr in env:
                    if val in fr:
                        return fr[val]
                if val in globals_:
                    return globals_[val]
                err(1)
            return get
        items = val
        if not items:
            return fail(6)
        head = items[0]
        if head[0] == "sym" and head[1] in KW:
            k = head[1]
            if k == "define":
                if not top or len(items) != 3:
                    return fail(6)
                target = items[1]
                if is_name(target):
                    body = comp(items[2])

                    def d(env):
                        globals_[target[1]] = body(env)
                    return d
                if target[0] == "list" and target[1] and is_name(target[1][0]):
                    names = plist(("list", target[1][1:]))
                    if names is None:
                        return fail(6)
                    body = comp(items[2])

                    def d2(env):
                        globals_[target[1][0][1]] = make_fn(names, body, env)
                    return d2
                return fail(6)
            if k == "lambda":
                if len(items) != 3:
                    return fail(6)
                names = plist(items[1])
                if names is None:
                    return fail(6)
                body = comp(items[2])
                return lambda env: make_fn(names, body, env)
            if k == "if":
                if len(items) != 4:
                    return fail(6)
                c, a, b = comp(items[1]), comp(items[2]), comp(items[3])

                def iff(env):
                    cv = c(env)
                    if isinstance(cv, Fn):
                        err(2)
                    return a(env) if cv else b(env)
                return iff
            if k == "let":
                if len(items) != 3 or items[1][0] != "list":
                    return fail(6)
                binds = items[1][1]
                if not all(b[0] == "list" and len(b[1]) == 2 and is_name(b[1][0]) for b in binds):
                    return fail(6)
                names = [b[1][0][1] for b in binds]
                if len(set(names)) != len(names):
                    return fail(6)
                codes_ = [comp(b[1][1]) for b in binds]
                body = comp(items[2])

                def let(env):
                    vals = [cd(env) for cd in codes_]
                    return body([dict(zip(names, vals))] + env)
                return let
            if len(items) < 2:
                return fail(6)
            seq = [comp(x) for x in items[1:]]

            def begin(env):
                v = None
                for cd in seq:
                    v = cd(env)
                return v
            return begin
        fcode = comp(head)
        acodes = [comp(x) for x in items[1:]]

        def call(env):
            f = fcode(env)
            args = [cd(env) for cd in acodes]
            if not isinstance(f, Fn):
                err(2)
            if not getattr(f, "builtin", False) and f.n != len(args):
                err(3)
            return f.run(args)
        return call
    try:
        for form in out_forms or stk[0]:
            comp(form, True)([])
    except _LB as e:
        return [e.args[0]] + printed
    return [0] + printed


# ---- p06 generator
_LP_PROGS = [
    "(define (fact n) (if (< n 2) 1 (* n (fact (- n 1)))))\n(print (fact {a}))",
    "(define (fib n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2)))))\n(print (fib {a}))",
    "(define (loop i) (if (< i {a}) (begin (print i) (loop (+ i 1))) 0))\n(loop {b})",
    "(define (down n) (if (= n 0) 0 (down (- n 1))))\n(print (down {c}))",
    "(define make (lambda (k) (lambda (x) (+ x k))))\n(define f (make {a}))\n(print (f {b}))\n(print ((make {b}) {c}))",
    "(define (compose f g) (lambda (x) (f (g x))))\n(print ((compose (lambda (x) (* x {a})) (lambda (y) (- y {b}))) {c}))",
    "(print (let ((x {a}) (y {b})) (let ((x y) (y x)) (- x y))))",
    "(print (/ {a} {b}))\n(print (mod {a} {b}))\n(print (/ (- {c}) {b}))\n(print (mod (- {c}) {b}))",
    "(define x {a})\n(define (f) x)\n(define x {b})\n(print (f))",
    "(define (sum n acc) (if (< 0 n) (sum (- n 1) (+ acc n)) acc))\n(print (sum {c} 0))",
    "(print (* {big} {big}))\n(print (+ {big} 1))",
    "(define (pow b e) (if (= e 0) 1 (* b (pow b (- e 1)))))\n(print (pow {a} {c}))",
    "(print ((lambda (f) (f f {a})) (lambda (g n) (if (= n 0) 1 (* n (g g (- n 1)))))))",
    "(define (ack m n) (if (= m 0) (+ n 1) (if (= n 0) (ack (- m 1) 1) (ack (- m 1) (ack m (- n 1))))))\n(print (ack {s} {s}))",
    "(define (count n) (if (= n 0) 0 (+ 1 (count (- n 1)))))\n(print (count {d}))",
    "(define (p n) (begin (print n) (if (< 0 n) (p (- n 1)) n)))\n(p {d})",
]


def _gen_lisp(r):
    vals = {"a": r.choice([0, 1, 2, 3, 5, 7, 10, 12, -3, 20, 21]), "b": r.choice([0, 1, 2, 3, -2, 4, 7]),
            "c": r.choice([0, 1, 5, 9, 30, 99, 100, 150, -4, 2001]), "d": r.choice([5, 29, 30, 31, 98, 99, 100, 101]),
            "big": r.choice(["3037000499", "3037000500", "1000000000000", "-1000000000000", "4294967296"]),
            "s": r.choice([0, 1, 2])}
    c = r.random()
    if c < 0.65:
        src = r.choice(_LP_PROGS).format(**vals)
    else:
        src = r.choice([
            "(print (+ 1 2 3))", "(print (- 5))", "(print x)", "(define y (print 4))\n(print (+ y y))", "(print (1 2))",
            "(print (+ 1 (lambda (x) x)))", "(print ((lambda (x y) x) 1))", "(if (lambda () 1) 2 3)", "(define 5 3)",
            "(let ((x 1) (x 2)) x)", "(lambda (x x) x)", "(begin)", "(print (begin 1 2 3))", "()", "(print if)",
            "(define if 3)", "(let ((x 1) y) x)", "(print (let () 7))", "(define (f) 1)\n(print (f 1))", "(begin (define z 1))",
            "(print (if 0 (car) 9))", "(print (/ 7 0))", "(print (mod 7 0))", "(print (mod -9223372036854775807 -1))",
            "(print (- (- 0 4611686018427387904) 4611686018427387904))\n(print (/ (- (- 0 4611686018427387904) 4611686018427387904) -1))",
            "(print 1000000000001)", "(print -1000000000000)", "(print a#b)", "(print 1))", "((print 1)", "(print (print (print 3)))",
            "(define (f x) (g x))\n(define (g x) (* x 2))\n(print (f 21))", "(print (= 1 1))\n(print (< 2 1))\n(print +)",
        ])
    if r.random() < 0.15:
        i = r.randrange(len(src) + 1)
        src = src[:i] + r.choice([")", "(", " ;", "#", "\n", " x ", "A"]) + src[i:]
    return [S(src[:300])]


_P06_EDGES = [[S(x)] for x in [
    "", "1", "(", ")", "(print 1)", "(print -0)", "; only a comment", "(print 1) ; c\n(print 2)", "foo", "(print foo)",
    "(define (f n) (f n))\n(f 1)", "(define (fib n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2)))))\n(print (fib 15))\n(print 5)",
    "(define (fib n) (if (< n 2) n (+ (fib (- n 1)) (fib (- n 2)))))\n(print (fib 16))", "(define (f n) (if (= n 0) 0 (+ 1 (f (- n 1)))))\n(print (f 99))",
    "(define (f n) (if (= n 0) 0 (+ 1 (f (- n 1)))))\n(print (f 100))", "(define (f n) (begin (print n) (f (+ n 1))))\n(f 0)",
    "(print (/ -7 2))\n(print (mod -7 2))\n(print (mod 7 -2))", "(print (* 3037000500 3037000500))", "(print (- 9223372036854775807))",
    "(print (+ 1000000000000 1))", "(print 99999999999999999999)", "(print A)", "(print (lambda (x) x))", "(print ((lambda () 3)))",
    "(define (f a b) a)\n(f 1)", "(print (if 1 2))", "(print (begin 1))", "(let ((x 1)) (print x))", "(let (x 1) x)",
    "(print 1)\n(print (+ 1 2 3))\n(print 3)", "(print (- 1 2 3))", "(define x 1)(print x)", "(print (print))",
]]
TASKS[-1]["gen"] = _gen_lisp
TASKS[-1]["edges"] = _P06_EDGES
TASKS[-1]["brute"] = _lisp_brute
