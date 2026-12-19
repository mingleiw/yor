"""Program-scale held-out set (q01-q06): each task is a small program of several interacting parts.

Every task has a reference (the decorated function) and an independent second
implementation (`brute`) written in a different style; harness.py gen asserts they agree
on every generated input."""
from common import *
import re
import sys as _sys

_sys.setrecursionlimit(max(_sys.getrecursionlimit(), 20000))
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


def _earley(G, start, terms):
    """Generic Earley recognizer. Returns (k, complete): k = length of the longest viable prefix."""
    nul, ch = set(), True
    while ch:
        ch = False
        for a, alts in G.items():
            if a not in nul and any(all(x in nul for x in alt) for alt in alts):
                nul.add(a)
                ch = True
    sets = [{("^", (start,), 0, 0)}]

    def closure(i):
        work = list(sets[i])
        while work:
            lhs, rhs, dot, org = work.pop()
            if dot < len(rhs) and rhs[dot] in G:
                nt = rhs[dot]
                new = [(nt, tuple(alt), 0, i) for alt in G[nt]]
                if nt in nul:
                    new.append((lhs, rhs, dot + 1, org))
            elif dot == len(rhs):
                new = [(l2, r2, d2 + 1, o2) for (l2, r2, d2, o2) in list(sets[org]) if d2 < len(r2) and r2[d2] == lhs]
            else:
                new = []
            for it in new:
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
    return len(terms), ("^", (start,), 1, 0) in sets[-1]


def _fdiv(a, b):
    return a // b


# ================================================================ q01 tiny imperative language
_M_KW = {"if", "else", "while", "print", "break"}
_M_SYM2 = ("==", "!=", "<=", ">=", "&&", "||")
_M_SYM1 = "=<>+-*/%!(){};"


def _m_lex(s):
    """[(kind, value, pos)] kind: num name kw sym bad; stops after the first bad token"""
    out, i = [], 0
    while i < len(s):
        c = s[i]
        if c in " \n":
            i += 1
            continue
        j = i + 1
        if c.isdigit():
            while j < len(s) and s[j].isdigit():
                j += 1
            v = int(s[i:j])
            if v > 10 ** 12:
                out.append(("bad", None, i))
                break
            out.append(("num", v, i))
        elif "a" <= c <= "z":
            while j < len(s) and ("a" <= s[j] <= "z" or s[j].isdigit()):
                j += 1
            w = s[i:j]
            out.append(("kw" if w in _M_KW else "name", w, i))
        elif s[i:i + 2] in _M_SYM2:
            j = i + 2
            out.append(("sym", s[i:j], i))
        elif c in _M_SYM1:
            out.append(("sym", c, i))
        else:
            out.append(("bad", None, i))
            break
        i = j
    return out


class _MSyn(Exception):
    def __init__(self, k):
        self.k = k


class _MRun(Exception):
    def __init__(self, code):
        self.code = code


class _MBreak(Exception):
    pass


def _m_parse(toks):
    T = toks + [("end", None, -1)]
    p = [0]

    def at(kind, val=None):
        t = T[p[0]]
        return t[0] == kind and (val is None or t[1] == val)

    def eat(kind, val=None):
        if not at(kind, val):
            raise _MSyn(p[0])
        p[0] += 1
        return T[p[0] - 1][1]

    def block(inloop):
        eat("sym", "{")
        body = []
        while not at("sym", "}"):
            body.append(stmt(inloop))
        eat("sym", "}")
        return body

    def stmt(inloop):
        if at("name"):
            n = eat("name")
            eat("sym", "=")
            e = expr()
            eat("sym", ";")
            return ("set", n, e)
        if at("kw", "print"):
            eat("kw")
            e = expr()
            eat("sym", ";")
            return ("print", e)
        if at("kw", "if"):
            eat("kw")
            c = expr()
            a = block(inloop)
            b = None
            if at("kw", "else"):
                eat("kw")
                b = block(inloop)
            return ("if", c, a, b)
        if at("kw", "while"):
            eat("kw")
            c = expr()
            return ("while", c, block(True))
        if inloop and at("kw", "break"):
            eat("kw")
            eat("sym", ";")
            return ("break",)
        raise _MSyn(p[0])

    levels = [("||",), ("&&",), ("==", "!="), ("<", "<=", ">", ">="), ("+", "-"), ("*", "/", "%")]

    def binary(lv):
        if lv == len(levels):
            return unary()
        e = binary(lv + 1)
        while T[p[0]][0] == "sym" and T[p[0]][1] in levels[lv]:
            op = eat("sym")
            e = (op, e, binary(lv + 1))
        return e

    def unary():
        if at("sym", "-") or at("sym", "!"):
            op = eat("sym")
            return ("u" + op, unary())
        if at("num"):
            return ("num", eat("num"))
        if at("name"):
            return ("var", eat("name"))
        if at("sym", "("):
            eat("sym")
            e = binary(0)
            eat("sym", ")")
            return e
        raise _MSyn(p[0])

    def expr():
        return binary(0)
    prog = []
    while not at("end"):
        prog.append(stmt(False))
    return prog


@task("q01", [("src", "[int]")], "[int]", """
Run a program in a tiny imperative language. `src` is the program as ASCII
codes (only code 10, the newline, and codes 32..126 occur). Return [-1, p]
for a syntax error, otherwise [code, v1, ..., vk] where v1..vk are the
values printed, in order, and code is 0 if the program finished or the code
of the first runtime error (values printed before it are still returned).

Tokens. Spaces and newlines separate tokens and are otherwise ignored.
Reading from the left, the next token is: a number (a maximal run of digits;
if its value is above 10^12 it is an invalid token); a word (a lowercase
letter followed by a maximal run of lowercase letters and digits), which is
a keyword if it is one of if else while print break and a variable name
otherwise; one of the symbols == != <= >= && || (taken in preference to a
one-character symbol); or one of the symbols = < > + - * / % ! ( ) { } ;.
Any other character is an invalid token, and tokenizing stops there.

Grammar ({x} means zero or more times, [x] optional):
  program = {stmt}
  stmt    = name "=" expr ";" | "print" expr ";"
          | "if" expr block ["else" block] | "while" expr block
          | "break" ";"
  block   = "{" {stmt} "}"
  expr    = and {"||" and}            and = eq {"&&" eq}
  eq      = rel {("==" | "!=") rel}   rel = add {("<" | "<=" | ">" | ">=") add}
  add     = mul {("+" | "-") mul}     mul = unary {("*" | "/" | "%") unary}
  unary   = ("-" | "!") unary | number | name | "(" expr ")"
A break statement is allowed only somewhere inside the block of a while
(directly, or inside if blocks or other while blocks within it). If the
tokens are not a program, let Tk be the first token such that the tokens up
to and including Tk are not the start of any program (an invalid token
never is, nor is a break outside a while) and return [-1, p] with p the
0-based position in src of Tk's first character; if every prefix is the
start of some program but the whole is not a program, p is the length of
src.

Running. Variables hold integers and start unassigned. Statements run in
order:
- name = expr: evaluate expr, then store it in the variable.
- print expr: evaluate expr; error 5 if 30 values were already printed;
  otherwise append the value to the printed values.
- if: evaluate expr; run the first block if it is not 0, else the else
  block (if any).
- while: evaluate expr; if it is not 0, run the block and repeat
  (evaluating expr again); stop when it is 0 or a break runs.
- break: leave the innermost while that is running.
Steps: before each statement starts (every kind, including if, while and
break) and before each evaluation of a while's expr, one step is counted;
if 5000 steps have already been counted, error 4 happens instead.
Expressions: a number is its value; reading a variable that is unassigned
is error 1. Binary operators evaluate the left operand, then the right,
except && and ||: a && b is 0 if a is 0 (b is not evaluated), otherwise 1
if b is not 0, else 0; a || b is 1 if a is not 0 (b is not evaluated),
otherwise 1 if b is not 0, else 0. Comparisons give 1 if true, 0 if false.
!x is 1 if x is 0, else 0. / is integer division rounded toward negative
infinity (7 / -2 is -4) and a % b is a - b * (a / b) (so -7 % 2 is 1 and
7 % -2 is -1); both are error 2 if b is 0. Error 3 if a result of +, -, *,
/ or unary - is outside -2^63..2^63-1 (% never fails this way:
-2^63 % -1 is 0).
Values: src length 0 to 300.
""", None, [], brute=None)
def mini_lang(src):
    s = _txt(src)
    toks = _m_lex(s)
    try:
        prog = _m_parse(toks)
    except _MSyn as e:
        return [-1, toks[e.k][2] if e.k < len(toks) else len(s)]
    env, out, steps = {}, [], [0]

    def step():
        if steps[0] >= 5000:
            raise _MRun(4)
        steps[0] += 1

    def chk(v):
        if not I64_MIN <= v <= I64_MAX:
            raise _MRun(3)
        return v

    def ev(e):
        k = e[0]
        if k == "num":
            return e[1]
        if k == "var":
            if e[1] not in env:
                raise _MRun(1)
            return env[e[1]]
        if k == "u-":
            return chk(-ev(e[1]))
        if k == "u!":
            return int(ev(e[1]) == 0)
        if k == "&&":
            return int(ev(e[1]) != 0 and ev(e[2]) != 0)
        if k == "||":
            return int(ev(e[1]) != 0 or ev(e[2]) != 0)
        a, b = ev(e[1]), ev(e[2])
        if k in ("/", "%"):
            if b == 0:
                raise _MRun(2)
            return chk(a // b) if k == "/" else a - b * (a // b)
        if k in ("+", "-", "*"):
            return chk(a + b if k == "+" else a - b if k == "-" else a * b)
        return int({"==": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[k])

    def run(body):
        for st in body:
            step()
            k = st[0]
            if k == "set":
                env[st[1]] = ev(st[2])
            elif k == "print":
                v = ev(st[1])
                if len(out) >= 30:
                    raise _MRun(5)
                out.append(v)
            elif k == "if":
                if ev(st[1]) != 0:
                    run(st[2])
                elif st[3] is not None:
                    run(st[3])
            elif k == "while":
                while True:
                    step()
                    if ev(st[1]) == 0:
                        break
                    try:
                        run(st[2])
                    except _MBreak:
                        break
            else:
                raise _MBreak
    try:
        run(prog)
    except _MRun as e:
        return [e.code] + out
    return [0] + out


# ---- q01 independent implementation: Earley recognizer for syntax, compile to stack bytecode, run on a VM
_MG = {
    "P": [[], ["P", "S"]], "L": [[], ["L", "LS"]],
    "S": [["name", "=", "E", ";"], ["print", "E", ";"], ["if", "E", "B"], ["if", "E", "B", "else", "B"],
          ["while", "E", "LB"]],
    "LS": [["name", "=", "E", ";"], ["print", "E", ";"], ["if", "E", "LB"], ["if", "E", "LB", "else", "LB"],
           ["while", "E", "LB"], ["break", ";"]],
    "B": [["{", "P", "}"]], "LB": [["{", "L", "}"]],
    "E": [["A"], ["E", "||", "A"]], "A": [["Q"], ["A", "&&", "Q"]], "Q": [["R"], ["Q", "==", "R"], ["Q", "!=", "R"]],
    "R": [["D"], ["R", "<", "D"], ["R", "<=", "D"], ["R", ">", "D"], ["R", ">=", "D"]],
    "D": [["M"], ["D", "+", "M"], ["D", "-", "M"]], "M": [["U"], ["M", "*", "U"], ["M", "/", "U"], ["M", "%", "U"]],
    "U": [["-", "U"], ["!", "U"], ["num"], ["name"], ["(", "E", ")"]],
}
_MB_RE = re.compile(r"(\d+)|([a-z][a-z0-9]*)|(==|!=|<=|>=|&&|\|\||[=<>+\-*/%!(){};])")


def _mini_brute(src):
    s = "".join(map(chr, src))
    toks = []
    i = 0
    while i < len(s):
        if s[i] in " \n":
            i += 1
            continue
        m = _MB_RE.match(s, i)
        if not m or (m.group(1) and int(m.group(1)) > 10 ** 12):
            toks.append(("BAD", None, i))
            break
        w = m.group(0)
        if m.group(1):
            toks.append(("num", int(w), i))
        elif m.group(2):
            toks.append((w if w in ("if", "else", "while", "print", "break") else "name", w, i))
        else:
            toks.append((w, w, i))
        i = m.end()
    k, ok = _earley(_MG, "P", [t[0] for t in toks])
    if k < len(toks):
        return [-1, toks[k][2]]
    if not ok:
        return [-1, len(s)]
    # compiler (grammar is known valid: a lax recursive descent suffices)
    code = []
    pos = [0]
    loops = []  # stack of lists of break-jump indices

    def peek():
        return toks[pos[0]][0] if pos[0] < len(toks) else "EOF"

    def take():
        pos[0] += 1
        return toks[pos[0] - 1]

    def emit(*ins):
        code.append(list(ins))
        return len(code) - 1
    prec = [["||"], ["&&"], ["==", "!="], ["<", "<=", ">", ">="], ["+", "-"], ["*", "/", "%"]]

    def cexpr(level=0):
        if level == 6:
            t = take()
            if t[0] in ("-", "!"):
                cexpr(6)
                emit("NEG" if t[0] == "-" else "NOT")
            elif t[0] == "num":
                emit("PUSH", t[1])
            elif t[0] == "name":
                emit("LOAD", t[1])
            else:
                cexpr(0)
                take()
            return
        cexpr(level + 1)
        while peek() in prec[level]:
            op = take()[0]
            if op in ("&&", "||"):
                j = emit("JZ_KEEP" if op == "&&" else "JNZ_KEEP", None)
                cexpr(level + 1)
                emit("BOOL")
                code[j][1] = len(code)
            else:
                cexpr(level + 1)
                emit("BIN", op)

    def cblock():
        take()  # {
        while peek() != "}":
            cstmt()
        take()

    def cstmt():
        emit("STEP")
        t = take()
        if t[0] == "name":
            take()
            cexpr()
            take()
            emit("STORE", t[1])
        elif t[0] == "print":
            cexpr()
            take()
            emit("PRINT")
        elif t[0] == "if":
            cexpr()
            jf = emit("JZ", None)
            cblock()
            if peek() == "else":
                take()
                je = emit("JMP", None)
                code[jf][1] = len(code)
                cblock()
                code[je][1] = len(code)
            else:
                code[jf][1] = len(code)
        elif t[0] == "while":
            top = len(code)
            emit("STEP")
            cexpr()
            jf = emit("JZ", None)
            loops.append([])
            cblock()
            emit("JMP", top)
            code[jf][1] = len(code)
            for b in loops.pop():
                code[b][1] = len(code)
        else:  # break
            take()
            loops[-1].append(emit("JMP", None))
    while pos[0] < len(toks):
        cstmt()
    # VM
    stack, mem, printed = [], {}, []
    pc, nsteps = 0, 0
    MIN, MAX = -(1 << 63), (1 << 63) - 1
    try:
        while pc < len(code):
            op = code[pc]
            pc += 1
            if op[0] == "STEP":
                if nsteps == 5000:
                    raise _MRun(4)
                nsteps += 1
            elif op[0] == "PUSH":
                stack.append(op[1])
            elif op[0] == "LOAD":
                if op[1] not in mem:
                    raise _MRun(1)
                stack.append(mem[op[1]])
            elif op[0] == "STORE":
                mem[op[1]] = stack.pop()
            elif op[0] == "PRINT":
                v = stack.pop()
                if len(printed) == 30:
                    raise _MRun(5)
                printed.append(v)
            elif op[0] == "NEG":
                v = -stack.pop()
                if v > MAX:
                    raise _MRun(3)
                stack.append(v)
            elif op[0] == "NOT":
                stack.append(1 if stack.pop() == 0 else 0)
            elif op[0] == "BOOL":
                stack.append(0 if stack.pop() == 0 else 1)
            elif op[0] in ("JZ_KEEP", "JNZ_KEEP"):
                v = stack.pop()
                if (op[0] == "JZ_KEEP") == (v == 0):
                    stack.append(0 if v == 0 else 1)
                    pc = op[1]
            elif op[0] == "JZ":
                if stack.pop() == 0:
                    pc = op[1]
            elif op[0] == "JMP":
                pc = op[1]
            else:
                b = stack.pop()
                a = stack.pop()
                o = op[1]
                if o in ("/", "%"):
                    if b == 0:
                        raise _MRun(2)
                    q = a // b
                    if o == "%":
                        stack.append(a - b * q)
                        continue
                    r = q
                elif o == "+":
                    r = a + b
                elif o == "-":
                    r = a - b
                elif o == "*":
                    r = a * b
                else:
                    stack.append(int({"==": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[o]))
                    continue
                if r < MIN or r > MAX:
                    raise _MRun(3)
                stack.append(r)
    except _MRun as e:
        return [e.code] + printed
    return [0] + printed


# ---- q01 generator
_MQ_PROGS = [
    "i = 0;\nwhile i < {n} {{ print i * {k}; i = i + 1; }}",
    "a = {k}; b = {m};\nwhile b != 0 {{ t = a % b; a = b; b = t; }}\nprint a;",
    "n = {n}; f = 1;\nwhile n > 1 {{ f = f * n; n = n - 1; }}\nprint f;",
    "x = {k};\nwhile 1 {{ if x % 2 == 0 {{ x = x / 2; }} else {{ x = 3 * x + 1; }} print x; if x == 1 {{ break; }} }}",
    "s = 0; i = {n};\nwhile i {{ s = s + i; i = i - 1; }}\nprint s; print s / {m}; print s % {m};",
    "print {k} / {m}; print {k} % {m}; print -{k} / {m}; print -{k} % {m};",
    "x = {big}; y = x * x; print y;",
    "if {k} > {m} && {m} != 0 {{ print {k} / {m}; }} else {{ print 0; }}",
    "if {m} == 0 || {k} / {m} > 1 {{ print 1; }} print 2;",
    "i = 0;\nwhile i < {n} {{ j = 0; while j < i {{ if j == {m} {{ break; }} print j; j = j + 1; }} i = i + 1; }}",
    "a = 1; while a < 1000000000000 * 1000000 {{ a = a * {k}; }} print a;",
    "print !{k}; print !!{k}; print -(-{k}); print {k} < {m} == 1;",
    "x = 0; while x < {big} {{ x = x + 1; }}",
    "print y;", "x = 1; if x {{ print z; }}",
    "i = 0; while i < 40 {{ print i; i = i + 1; }}",
    "a = (0 - 4294967296) * 2147483648; b = a + 1; print b - 1; print b - 2;",
    "a = (0 - 4294967296) * 2147483648; print a; print a % -1; print a / -1;",
    "a = (0 - 4294967296) * 2147483648; print a / 1; print -a;",
]


def _gen_mini(r):
    vals = {"n": r.choice([0, 1, 3, 5, 10, 25, 31, 40]), "k": r.choice([0, 1, 2, 3, 7, 10, 27, -5, 100]),
            "m": r.choice([0, 1, 2, 3, -2, 5, 7]), "big": r.choice(["3037000499", "3037000500", "1000000000000", "10000", "2000"])}
    c = r.random()
    if c < 0.7:
        src = r.choice(_MQ_PROGS).format(**vals)
    else:
        src = r.choice([
            "break;", "while 1 { if 1 { break; } } break;", "if 1 { break; }", "x = ;", "x = 1", "print 1 + ;",
            "x == 1;", "print (1;", "print 1);", "if x { } else", "while { }", "x = 1; print x x;", "print 1 +* 2;",
            "print 1000000000001;", "print 1000000000000;", "print 1 # 2;", "X = 1;", "print 1;;", "else { }",
            "while 0 { } print 5;", "if 0 { print 1; } else { print 2; }", "x = 5; print x < 3 < 1;", "print --3;",
            "print 1 && 0 || 1;", "print 0 || 0 && 1;", "a = 1;\nb = 2;\nprint a+b*3-4/2%3;", "{ print 1; }",
            "print 3 >= 3; print 3 <= 2; print 3 != 3;", "while 1 { }", "if1 = 2; print if1;", "print 12ab;",
        ])
    if r.random() < 0.15:
        i = r.randrange(len(src) + 1)
        src = src[:i] + r.choice([";", "}", "{", " break; ", "&", "@", "else", "("]) + src[i:]
    if r.random() < 0.1:
        src = src.replace(";", ";\n").replace("{", "{\n  ")
    return [S(src[:300])]


_Q01_EDGES = [[S(x)] for x in [
    "", " \n ", "print 1;", "print", "print 1", "break;", "while 1 { break; }", "if 1 { break; }", "while 1 { if 1 { break; } }",
    "while 1 { while 1 { break; } break; }", "x = 1; while x { x = 0; } print x;", "print y;", "print 1 / 0;", "print 1 % 0;",
    "print 0 && 1 / 0;", "print 1 || 1 / 0;", "print 1 && 1 / 0;", "print -7 / 2; print -7 % 2; print 7 % -2; print 7 / -2;",
    "x = 3037000500 * 3037000500;", "x = (0 - 4294967296) * 2147483648; print x % -1; print x / -1;", "x = (0 - 4294967296) * 2147483648; print -x;",
    "x = 0 - 4294967296 * 2147483648;",
    "while 1 { }", "i = 0; while 1 { i = i + 1; }", "while 0 { } while 0 { }", "i = 0; while i < 31 { print i; i = i + 1; }",
    "i = 0; while i < 30 { print i; i = i + 1; }", "print 1000000000000;", "print 1000000000001;", "print 99999999999999999999999;",
    "x = 1 x = 2;", "if 1 { } else { } else { }", "print 1 2;", "print (((1)));", "print !0 + !5;", "print 2 < 3 < 1;", "~",
    "if 1 {print 1;} else {print 2;}", "x=1;\nwhile x<5{x=x*2;}\nprint x;", "print a b", "printx;",
]]
TASKS[-1]["gen"] = _gen_mini
TASKS[-1]["edges"] = _Q01_EDGES
TASKS[-1]["brute"] = _mini_brute


# ================================================================ q02 build planner
def _mk_parse(src):
    """returns (deps, oodeps, phony, has_rule) or ('err', line)"""
    deps = {}
    oo = {}
    phony = set()
    var = {}
    for no, line in enumerate(_txt(src).split("\n"), 1):
        k = line.find("#")
        if k >= 0:
            line = line[:k]
        if not line.strip(" "):
            continue
        ic, ie = line.find(":"), line.find("=")
        if ie >= 0 and (ic < 0 or ie < ic):
            kind, left, right = "var", line[:ie].strip(" "), line[ie + 1:]
        elif ic >= 0:
            kind, left, right = "rule", line[:ic].strip(" "), line[ic + 1:]
        else:
            return ("err", no)
        toks = []
        for w in right.split(" "):
            if not w:
                continue
            if len(w) == 1 and "a" <= w <= "z":
                toks.append(w)
            elif w == "|" and kind == "rule":
                toks.append(w)
            elif len(w) == 2 and w[0] == "$" and "A" <= w[1] <= "Z":
                if w[1] not in var:
                    return ("err", no)
                toks += var[w[1]]
            else:
                return ("err", no)
        if kind == "var":
            if not (len(left) == 1 and "A" <= left <= "Z"):
                return ("err", no)
            var[left] = toks
        elif left == ".PHONY":
            if "|" in toks:
                return ("err", no)
            phony.update(toks)
        elif len(left) == 1 and "a" <= left <= "z":
            if toks.count("|") > 1:
                return ("err", no)
            if "|" in toks:
                b = toks.index("|")
                n, o = toks[:b], toks[b + 1:]
            else:
                n, o = toks, []
            deps.setdefault(left, []).extend(n)
            oo.setdefault(left, []).extend(o)
        else:
            return ("err", no)
    return deps, oo, phony


@task("q02", [("src", "[int]"), ("times", "[int]"), ("goals", "[int]")], "[int]", """
Decide what a small build tool rebuilds. Targets and files are named by
single lowercase letters a..z, numbered 0..25 (a = 0). `times` has 26
entries: times[i] is the modification time of the file named by letter i,
or -1 if that file does not exist. `src` is the build description as ASCII
codes (only code 10, the newline, and codes 32..126 occur); `goals` lists
the targets to build, by number, in order.
Return [-1, L] if line L of src is invalid (the lowest-numbered invalid
line), [-2, x, y] if target x cannot be made (y is the target that needed
it, or -1 if x is a goal), [-3, x] for a dependency cycle at x, and
otherwise [k, r1, ..., rk, t1, ..., tg]: r1..rk are the numbers of the
targets rebuilt, in the order they were rebuilt, and t1..tg are the final
modification times of the goals, in goal order.

Lines. Split src at newlines into lines numbered from 1. In each line, '#'
and everything after it is a comment and is removed. A line that is then
empty or only spaces is ignored. Otherwise:
- If the line contains '=' and has no ':' before its first '=', it is a
  variable line: the text before the first '=' (spaces removed at both ends)
  must be one uppercase letter V, and the text after it is V's value.
- Otherwise, if the line contains ':', it is a rule line: the text before
  the first ':' (spaces removed at both ends) must be one lowercase letter
  (the target) or exactly .PHONY, and the text after it is its list.
- Otherwise the line is invalid.
A value or list is split at spaces into words (empty words between spaces
are skipped). Each word must be a single lowercase letter, or $V where V is
an uppercase letter that has a value from an earlier line (it stands for the
letters of V's value at this point), or, in a rule line only, the word |.
Anything else makes the line invalid. A variable line sets V's value to its
letters (with $ words replaced), replacing any earlier value. A .PHONY line
marks each of its letters as phony and must not contain |. A rule line with
a target may contain at most one |: the letters before it are normal
dependencies and the letters after it are order-only dependencies. Several
rule lines for the same target add their dependencies, in line order, to
the end of that target's lists. A target "has a rule" if at least one rule
line names it as its target.

Building starts after all lines have been read (so a .PHONY line counts
wherever it is). clock starts at 1 + the largest value in times. Each goal is
made in order with "make(goal, needed by -1)"; everything already made
stays made for later goals. make(x, needed by y):
1. If x has already been made, do nothing.
2. If x is being made right now (it is waiting for its dependencies), stop
   with [-3, x].
3. If x has no rule and is not phony: if times[x] >= 0, x counts as made;
   otherwise stop with [-2, x, y].
4. Otherwise (x has a rule or is phony): make each normal dependency in
   order, then each order-only dependency in order (each with "needed by
   x"). Then x is rebuilt if x is phony, or times[x] = -1, or some normal
   dependency d has times[d] > times[x] (using the times as they are now).
   Rebuilding x appends x to the rebuilt list, sets times[x] = clock and
   adds 1 to clock. x now counts as made.
The first stop ends everything (nothing else is returned).
Values: src length 0 to 300; times has exactly 26 entries, each -1 to 1000;
goals length 1 to 10, each 0 to 25.
""", None, [], brute=None)
def make_build(src, times, goals):
    P = _mk_parse(src)
    if P[0] == "err":
        return [-1, P[1]]
    deps, oo, phony = P
    T = list(times)
    clock = [1 + max(T)]
    state = {}
    built = []
    idx = lambda ch: ord(ch) - 97

    class Stop(Exception):
        pass
    res = [None]

    def make(x, y):
        if state.get(x) == "done":
            return
        if state.get(x) == "busy":
            res[0] = [-3, idx(x)]
            raise Stop
        if x not in deps and x not in phony:
            if T[idx(x)] >= 0:
                state[x] = "done"
                return
            res[0] = [-2, idx(x), -1 if y is None else idx(y)]
            raise Stop
        state[x] = "busy"
        for d in deps.get(x, []) + oo.get(x, []):
            make(d, x)
        if x in phony or T[idx(x)] == -1 or any(T[idx(d)] > T[idx(x)] for d in deps.get(x, [])):
            built.append(idx(x))
            T[idx(x)] = clock[0]
            clock[0] += 1
        state[x] = "done"
    try:
        for g in goals:
            make(chr(97 + g), None)
    except Stop:
        return res[0]
    return [len(built)] + built + [T[g] for g in goals]


# ---- q02 independent implementation: regex line classifier, explicit-stack DFS with colors
def _make_brute(src, times, goals):
    text = "".join(map(chr, src))
    variables = {}
    rules = {}  # letter -> [normal, orderonly]
    phon = set()
    for n, raw in enumerate(text.split("\n")):
        line = raw.split("#", 1)[0]
        if re.fullmatch(r" *", line):
            continue
        m = re.match(r"([^:=]*)([:=])(.*)\Z", line, re.S)
        if not m:
            return [-1, n + 1]
        lhs, sep, rhs = m.group(1).strip(" "), m.group(2), m.group(3)
        words = []
        bad = False
        for w in re.split(r" +", rhs.strip(" ")) if rhs.strip(" ") else []:
            if re.fullmatch(r"[a-z]", w) or (w == "|" and sep == ":"):
                words.append(w)
            elif re.fullmatch(r"\$[A-Z]", w) and w[1] in variables:
                words.extend(variables[w[1]])
            else:
                bad = True
        if bad:
            return [-1, n + 1]
        if sep == "=":
            if not re.fullmatch(r"[A-Z]", lhs):
                return [-1, n + 1]
            variables[lhs] = words
            continue
        if lhs == ".PHONY":
            if "|" in words:
                return [-1, n + 1]
            phon |= set(words)
            continue
        if not re.fullmatch(r"[a-z]", lhs) or words.count("|") > 1:
            return [-1, n + 1]
        cut = words.index("|") if "|" in words else len(words)
        r = rules.setdefault(lhs, [[], []])
        r[0] += words[:cut]
        r[1] += words[cut + 1:]
    tm = {chr(97 + i): times[i] for i in range(26)}
    clk = max(times) + 1
    color = {}
    order = []
    for g in goals:
        root = chr(97 + g)
        stack = [(root, None, 0)]  # (node, parent, next child index)
        while stack:
            x, par, i = stack.pop()
            if i == 0:
                c = color.get(x, "white")
                if c == "black":
                    continue
                if c == "grey":
                    return [-3, ord(x) - 97]
                if x not in rules and x not in phon:
                    if tm[x] < 0:
                        return [-2, ord(x) - 97, -1 if par is None else ord(par) - 97]
                    color[x] = "black"
                    continue
                color[x] = "grey"
            kids = rules.get(x, [[], []])[0] + rules.get(x, [[], []])[1]
            if i < len(kids):
                stack.append((x, par, i + 1))
                stack.append((kids[i], x, 0))
                continue
            normal = rules.get(x, [[], []])[0]
            if x in phon or tm[x] < 0 or max([tm[d] for d in normal] + [-2]) > tm[x]:
                order.append(ord(x) - 97)
                tm[x] = clk
                clk += 1
            color[x] = "black"
    return [len(order)] + order + [tm[chr(97 + g)] for g in goals]


def _gen_make(r):
    L = "abcdefgh"[:r.randint(2, 8)]
    times = [-1] * 26
    for ch in "abcdefghijklmnopqrstuvwxyz":
        if r.random() < 0.78:
            times[ord(ch) - 97] = r.choice([0, 1, 5, 10, r.randint(0, 50), r.randint(0, 1000), 1000])
    lines = []
    usevar = r.random() < 0.3
    if usevar:
        lines.append(r.choice("XYZ") + " = " + " ".join(r.sample(L, r.randint(0, min(3, len(L))))))
    targets = r.sample(L, r.randint(1, len(L)))
    acyclic = r.random() < 0.78
    for i, t in enumerate(targets):
        pool = targets[i + 1:] + [c for c in L if c not in targets] if acyclic else list(L)
        normal = [r.choice(pool) for _ in range(r.randint(0, 3))] if pool else []
        if usevar and r.random() < 0.4:
            normal.append("$" + lines[0][0])
        w = " ".join(normal)
        if r.random() < 0.25 and pool:
            w += " | " + " ".join(r.choice(pool) for _ in range(r.randint(0, 2)))
        lines.append(t + r.choice([":", " : ", ": "]) + w + (r.choice(["", " # c", "#x:y"]) if r.random() < 0.15 else ""))
        if r.random() < 0.1:
            lines.append(t + ": " + r.choice(L))
    if r.random() < 0.3:
        lines.insert(r.randrange(len(lines) + 1), ".PHONY: " + " ".join(r.sample(L, r.randint(1, 2))))
    if r.random() < 0.15:
        lines.insert(r.randrange(len(lines) + 1), r.choice(["", "  ", "# comment", "a b: c", "ab: c", "A: b", "x: $Q",
                                                             "x: | a | b", ".PHONY: | a", "a: b=c", "a = b", "AB = c", "x y",
                                                             "a: B", "a: $", ": b", "X = a | b", "a:b", "a: bc"]))
    r.shuffle(lines) if r.random() < 0.2 else None
    goals = [ord(r.choice(targets if r.random() < 0.85 else L + "z")) - 97 for _ in range(r.randint(1, 3))]
    return [S("\n".join(lines)[:300]), times, goals]


_Q02_T = [5, 3, -1, 8, 0, -1] + [-1] * 20
_Q02_EDGES = [
    [S(""), _Q02_T, [0]], [S(""), _Q02_T, [2]], [S("a: b"), _Q02_T, [0]], [S("b: a"), _Q02_T, [1]], [S("a: a"), _Q02_T, [0]],
    [S("a: b\nb: c\nc: a"), _Q02_T, [0]], [S("c: a b"), _Q02_T, [2, 2]], [S("a: d"), _Q02_T, [0]], [S("a: | d"), _Q02_T, [0]],
    [S("e: a\n.PHONY: e"), _Q02_T, [4, 4]], [S(".PHONY: z"), _Q02_T, [25]], [S("z:"), _Q02_T, [25]], [S("a:"), _Q02_T, [0]],
    [S("X = a b\nc: $X\nd: $X | c"), _Q02_T, [3]], [S("c: $X"), _Q02_T, [2]], [S("X = $X"), _Q02_T, [0]], [S("X = a\nX = $X b\nc: $X"), _Q02_T, [2]],
    [S("a = b"), _Q02_T, [0]], [S("a b: c"), _Q02_T, [0]], [S("c: a | b | d"), _Q02_T, [2]], [S(".PHONY: a | b"), _Q02_T, [0]],
    [S("c: a=b"), _Q02_T, [2]], [S("X: a"), _Q02_T, [0]], [S("junk"), _Q02_T, [0]], [S("# c: a\n\n   \nc: a # :="), _Q02_T, [2]],
    [S("c: b\nc: | f\nf: e"), _Q02_T, [2]], [S("a: b\nb: | a"), _Q02_T, [0]], [S("d: a b c\nc: a\nb: a"), [1000] * 26, [3]],
    [S("d: a\na: f"), _Q02_T, [3]], [S("b: e\nd: b"), [0, 4, 0, 4, 4] + [-1] * 21, [3]], [S("b: e\nd: b"), [0, 3, 0, 4, 4] + [-1] * 21, [3]],
    [S("c:\nb: c"), _Q02_T, [1, 2]], [S(" a : b "), _Q02_T, [0]], [S("Y =\nc: $Y"), _Q02_T, [2]],
]
TASKS[-1]["gen"] = _gen_make
TASKS[-1]["edges"] = _Q02_EDGES
TASKS[-1]["brute"] = _make_brute


# ================================================================ q03 key-value store with transactions
_KV_LIM = 10 ** 12


def _kv_key(w):
    return 1 <= len(w) <= 8 and all("a" <= c <= "z" for c in w)


def _kv_num(w, lo, hi):
    s = w[1:] if w.startswith("-") else w
    if not s or not all("0" <= c <= "9" for c in s):
        return None
    v = int(w)
    return v if lo <= v <= hi else None


@task("q03", [("script", "[int]")], "[int]", """
Run a script of commands against a key-value store with nested
transactions and expiring keys. `script` is ASCII codes (only code 10, the
newline, and codes 32..126 occur). Split it at newlines into lines; a line
that is empty or only spaces is skipped and gives no output. Every other
line is one command and gives two numbers [status, value]. After all lines,
append [number of live keys, transaction depth]. Return the whole list.

Words. A line is split at spaces into words (leading, trailing and repeated
spaces are ignored). The first word is the command (uppercase, exact). A key
is 1 to 8 lowercase letters a-z. A number is an optional '-' followed by one
or more digits; each command below states the allowed range of its number.
If the command is unknown, the number of arguments is wrong, a key is not a
valid key, or a number is not a number or out of its range, the result is
[4, 0] and nothing changes.

State. The store maps keys to entries (a value and an optional deadline).
There is a clock, starting at 0. An entry is live if it has no deadline or
its deadline is greater than the clock; otherwise it counts as absent
everywhere (it is not removed, but no command can see it). "absent" below
means there is no live entry for the key.

Commands (n in -10^12..10^12 unless stated):
  SET k n      k gets value n and no deadline. [0, 0]
  GET k        [0, value], or [1, 0] if k is absent
  DEL k        removes k: [0, old value], or [1, 0] if k is absent
  INCR k       same as INCR k 1
  INCR k n     new = (k's value, or 0 if absent) + n. If new is outside
               -10^12..10^12: [2, 0] and nothing changes. Otherwise k gets
               value new (keeping its deadline if k was live, no deadline if
               it was absent): [0, new]
  RENAME a b   [1, 0] if a is absent. Otherwise, if a and b differ, b gets
               a's value and deadline and a is removed; [0, value]
  EXPIRE k t   t in 1..10^12. [1, 0] if k is absent; otherwise k's deadline
               becomes clock + t: [0, clock + t]
  TTL k        [1, 0] if k is absent; [0, -1] if k has no deadline;
               otherwise [0, deadline - clock]
  TICK n       n in 0..10^12. clock goes up by n: [0, new clock]
  COUNT n      [0, the number of live keys whose value is n]
  SUMPRE p     p is a key; [0, the sum of the values of the live keys that
               start with p (including p itself)]
  KEYS         [0, the number of live keys]
  BEGIN        starts a transaction: [5, 0] if 5 transactions are already
               open, otherwise [0, new depth]
  COMMIT       [3, 0] if no transaction is open; otherwise closes the
               innermost one, keeping its changes (they now belong to the
               enclosing transaction, if any): [0, new depth]
  ROLLBACK     [3, 0] if no transaction is open; otherwise closes the
               innermost one and puts back every key's entry (value and
               deadline, or no entry) exactly as it was when that
               transaction began: [0, new depth]
The transaction depth is the number of open transactions. The clock is not
part of a transaction: ROLLBACK does not change it (so an entry put back by
ROLLBACK may already be expired). At the end, open transactions stay open
and their changes count for the final number of live keys.
Values: script length 0 to 300.
""", None, [], brute=None)
def kv_store(script):
    data = {}  # key -> (value, deadline or None)
    undo = []  # per open transaction: {key: previous entry or None}, first change wins
    clock = 0
    out = []

    def live(k):
        e = data.get(k)
        return e is not None and (e[1] is None or e[1] > clock)

    def put(k, e):
        if undo and k not in undo[-1]:
            undo[-1][k] = data.get(k)
        if e is None:
            data.pop(k, None)
        else:
            data[k] = e
    for line in _txt(script).split("\n"):
        w = [x for x in line.split(" ") if x]
        if not w:
            continue
        cmd, a = w[0], w[1:]
        res = [4, 0]
        if cmd in ("SET", "INCR") and len(a) in ((2,) if cmd == "SET" else (1, 2)) and _kv_key(a[0]):
            n = _kv_num(a[1], -_KV_LIM, _KV_LIM) if len(a) == 2 else 1
            if n is not None:
                if cmd == "SET":
                    put(a[0], (n, None))
                    res = [0, 0]
                else:
                    old = data[a[0]] if live(a[0]) else (0, None)
                    new = old[0] + n
                    if abs(new) > _KV_LIM:
                        res = [2, 0]
                    else:
                        put(a[0], (new, old[1]))
                        res = [0, new]
        elif cmd in ("GET", "DEL", "TTL") and len(a) == 1 and _kv_key(a[0]):
            k = a[0]
            if not live(k):
                res = [1, 0]
            elif cmd == "GET":
                res = [0, data[k][0]]
            elif cmd == "DEL":
                res = [0, data[k][0]]
                put(k, None)
            else:
                res = [0, -1 if data[k][1] is None else data[k][1] - clock]
        elif cmd == "RENAME" and len(a) == 2 and _kv_key(a[0]) and _kv_key(a[1]):
            if not live(a[0]):
                res = [1, 0]
            else:
                e = data[a[0]]
                if a[0] != a[1]:
                    put(a[1], e)
                    put(a[0], None)
                res = [0, e[0]]
        elif cmd == "EXPIRE" and len(a) == 2 and _kv_key(a[0]) and _kv_num(a[1], 1, _KV_LIM) is not None:
            if not live(a[0]):
                res = [1, 0]
            else:
                d = clock + _kv_num(a[1], 1, _KV_LIM)
                put(a[0], (data[a[0]][0], d))
                res = [0, d]
        elif cmd == "TICK" and len(a) == 1 and _kv_num(a[0], 0, _KV_LIM) is not None:
            clock += _kv_num(a[0], 0, _KV_LIM)
            res = [0, clock]
        elif cmd == "COUNT" and len(a) == 1 and _kv_num(a[0], -_KV_LIM, _KV_LIM) is not None:
            n = _kv_num(a[0], -_KV_LIM, _KV_LIM)
            res = [0, sum(1 for k in data if live(k) and data[k][0] == n)]
        elif cmd == "SUMPRE" and len(a) == 1 and _kv_key(a[0]):
            res = [0, sum(data[k][0] for k in data if live(k) and k.startswith(a[0]))]
        elif cmd == "KEYS" and not a:
            res = [0, sum(1 for k in data if live(k))]
        elif cmd == "BEGIN" and not a:
            if len(undo) >= 5:
                res = [5, 0]
            else:
                undo.append({})
                res = [0, len(undo)]
        elif cmd in ("COMMIT", "ROLLBACK") and not a:
            if not undo:
                res = [3, 0]
            else:
                log = undo.pop()
                if cmd == "COMMIT":
                    if undo:
                        for k, e in log.items():
                            undo[-1].setdefault(k, e)
                else:
                    for k, e in log.items():
                        if e is None:
                            data.pop(k, None)
                        else:
                            data[k] = e
                res = [0, len(undo)]
        out += res
    return out + [sum(1 for k in data if live(k)), len(undo)]


# ---- q03 independent implementation: stack of full snapshots, regex argument checks, expiry by filtering
def _kv_brute(script):
    snaps = []
    store = {}
    now = 0
    res = []
    KEY = r"[a-z]{1,8}"
    NUM = r"-?[0-9]+"

    def visible():
        return {k: e for k, e in store.items() if e[1] < 0 or e[1] > now}
    for line in "".join(map(chr, script)).split("\n"):
        parts = line.split()
        if not parts:
            continue
        sig = parts[0] + " " + " ".join("K" if re.fullmatch(KEY, x) else "N" if re.fullmatch(NUM, x) else "?"
                                         for x in parts[1:])
        sig = sig.strip()
        nums = [int(x) for x in parts[1:] if re.fullmatch(NUM, x)]
        vis = visible()

        def inr(v, lo=-10 ** 12, hi=10 ** 12):
            return lo <= v <= hi
        r = (4, 0)
        if sig == "SET K N" and inr(nums[0]):
            store[parts[1]] = (nums[0], -1)
            r = (0, 0)
        elif sig in ("INCR K", "INCR K N") and (sig == "INCR K" or inr(nums[0])):
            add = 1 if sig == "INCR K" else nums[0]
            cur = vis.get(parts[1], (0, -1))
            if not inr(cur[0] + add):
                r = (2, 0)
            else:
                store[parts[1]] = (cur[0] + add, cur[1])
                r = (0, cur[0] + add)
        elif sig == "GET K":
            r = (0, vis[parts[1]][0]) if parts[1] in vis else (1, 0)
        elif sig == "DEL K":
            if parts[1] in vis:
                r = (0, vis[parts[1]][0])
                del store[parts[1]]
            else:
                r = (1, 0)
        elif sig == "TTL K":
            if parts[1] not in vis:
                r = (1, 0)
            else:
                d = vis[parts[1]][1]
                r = (0, -1 if d < 0 else d - now)
        elif sig == "RENAME K K":
            src_, dst = parts[1], parts[2]
            if src_ not in vis:
                r = (1, 0)
            else:
                ent = vis[src_]
                if src_ != dst:
                    store.pop(src_)
                    store[dst] = ent
                r = (0, ent[0])
        elif sig == "EXPIRE K N" and inr(nums[0], 1):
            if parts[1] not in vis:
                r = (1, 0)
            else:
                store[parts[1]] = (vis[parts[1]][0], now + nums[0])
                r = (0, now + nums[0])
        elif sig == "TICK N" and inr(nums[0], 0):
            now += nums[0]
            r = (0, now)
        elif sig == "COUNT N" and inr(nums[0]):
            r = (0, len([1 for e in vis.values() if e[0] == nums[0]]))
        elif sig == "SUMPRE K":
            r = (0, sum(e[0] for k, e in vis.items() if k[:len(parts[1])] == parts[1]))
        elif sig == "KEYS":
            r = (0, len(vis))
        elif sig == "BEGIN":
            if len(snaps) == 5:
                r = (5, 0)
            else:
                snaps.append(dict(store))
                r = (0, len(snaps))
        elif sig == "COMMIT":
            if not snaps:
                r = (3, 0)
            else:
                snaps.pop()  # keep the current store: its changes now belong to the enclosing snapshot
                r = (0, len(snaps))
        elif sig == "ROLLBACK":
            if not snaps:
                r = (3, 0)
            else:
                store = snaps.pop()
                r = (0, len(snaps))
        res += list(r)
    return res + [len(visible()), len(snaps)]


def _gen_kv(r):
    keys = r.sample(["a", "b", "ab", "abc", "x", "key", "kz", "b"], r.randint(1, 4))
    lines = []
    for _ in range(r.randint(0, 22)):
        k = r.choice(keys)
        c = r.random()
        n = r.choice([0, 1, 2, 5, -3, 7, r.randint(-100, 100), 10 ** 12, -10 ** 12, 999999999999])
        if c < 0.16:
            lines.append("SET %s %d" % (k, n))
        elif c < 0.24:
            lines.append("GET " + k)
        elif c < 0.3:
            lines.append("DEL " + k)
        elif c < 0.4:
            lines.append("INCR " + k + ("" if r.random() < 0.4 else " %d" % n))
        elif c < 0.44:
            lines.append("RENAME %s %s" % (k, r.choice(keys)))
        elif c < 0.5:
            lines.append("EXPIRE %s %d" % (k, r.choice([1, 2, 5, 10, 0])))
        elif c < 0.55:
            lines.append("TTL " + k)
        elif c < 0.62:
            lines.append("TICK %d" % r.choice([0, 1, 2, 3, 5, 10]))
        elif c < 0.66:
            lines.append("COUNT %d" % n)
        elif c < 0.7:
            lines.append("SUMPRE " + r.choice(keys + ["a", "k"]))
        elif c < 0.73:
            lines.append("KEYS")
        elif c < 0.84:
            lines.append("BEGIN")
        elif c < 0.9:
            lines.append("COMMIT")
        elif c < 0.96:
            lines.append("ROLLBACK")
        else:
            lines.append(r.choice(["set a 1", "SET A 1", "SET a", "SET a 1 2", "GET", "GET abcdefghi", "INCR a b",
                                   "TICK -1", "EXPIRE a 0", "SET a 1000000000001", "SET a 1.5", "KEYS 1", "BEGIN x",
                                   "SET a --1", "SET a -", "NOPE", "COUNT", "SUMPRE A", "RENAME a", "TTL 5", "", "   "]))
    if r.random() < 0.06:
        lines = ["BEGIN"] * r.randint(5, 7) + lines
    s = "\n".join((" " * r.randint(0, 2) + x.replace(" ", " " * r.randint(1, 2))) if r.random() < 0.1 else x for x in lines)
    return [S(s[:300])]


_Q03_EDGES = [[S(x)] for x in [
    "", "\n  \n", "GET a", "SET a 5\nGET a", "SET a 5\nBEGIN\nSET a 6\nROLLBACK\nGET a", "BEGIN\nSET a 1\nBEGIN\nDEL a\nCOMMIT\nROLLBACK\nGET a",
    "SET a 1\nEXPIRE a 3\nTICK 2\nTTL a\nTICK 1\nGET a\nKEYS", "SET a 1\nBEGIN\nEXPIRE a 2\nTICK 5\nROLLBACK\nGET a\nTTL a",
    "SET a 1\nEXPIRE a 2\nBEGIN\nTICK 5\nROLLBACK\nGET a", "INCR a\nINCR a 1000000000000\nGET a", "INCR a -1000000000000\nINCR a -1",
    "SET a 2\nEXPIRE a 1\nTICK 1\nINCR a\nTTL a", "SET a 2\nEXPIRE a 9\nINCR a 3\nTTL a", "SET a 1\nRENAME a b\nGET a\nGET b",
    "SET a 1\nRENAME a a\nGET a", "RENAME a b", "SET a 1\nEXPIRE a 4\nRENAME a b\nTTL b", "COMMIT\nROLLBACK",
    "BEGIN\nBEGIN\nBEGIN\nBEGIN\nBEGIN\nBEGIN\nSET a 1", "SET ab 1\nSET abc 2\nSET b 4\nSUMPRE ab\nSUMPRE a\nSUMPRE abcd",
    "SET a 7\nSET b 7\nCOUNT 7\nDEL a\nCOUNT 7", "SET a 1000000000001", "SET a -1000000000000\nGET a", "SET abcdefghi 1",
    "TICK 1000000000000\nTICK 1000000000000", "EXPIRE a 1", "SET a 1\nEXPIRE a 1000000000001", "set a 1", "  SET   a   3  \nGET a",
    "BEGIN\nSET a 1\nBEGIN\nSET a 2\nCOMMIT\nGET a\nROLLBACK\nGET a", "BEGIN\nSET q 1", "SET a 1\nDEL a\nDEL a", "KEYS x",
    "SET a 01\nGET a", "SET a -0\nINCR a -0", "TTL a\nSET a 1\nTTL a",
]]
TASKS[-1]["gen"] = _gen_kv
TASKS[-1]["edges"] = _Q03_EDGES
TASKS[-1]["brute"] = _kv_brute


# ================================================================ q04 multilevel feedback queue scheduler
_SC_Q = (2, 4, None)


def _sc_parse(a):
    ps, i = [], 0
    while i < len(a):
        if i + 2 > len(a):
            return len(ps)
        arr, n = a[i], a[i + 1]
        if not 0 <= arr <= 100 or not 1 <= n <= 9 or n % 2 == 0 or i + 2 + n > len(a):
            return len(ps)
        b = a[i + 2:i + 2 + n]
        if any(not 1 <= x <= 20 for x in b):
            return len(ps)
        ps.append((arr, b))
        i += 2 + n
    return ps


@task("q04", [("procs", "[int]")], "[int]", """
Simulate a CPU scheduler with three feedback queues. `procs` describes
processes one after another, each as [arrival, n, b1, ..., bn]: the
process arrives at tick `arrival` (0..100) and then alternates n bursts
(n odd, 1 <= n <= 9): CPU b1, I/O b2, CPU b3, ..., CPU bn, every burst
length between 1 and 20. Processes are numbered 0, 1, 2, ... in list
order. If procs cannot be split this way from the start (a value out of
range, n even, or the list ends inside a description), return [-1, k]
where k is the number of complete, valid descriptions before the problem.
Otherwise return [dispatches, f0, w0, l0, f1, w1, l1, ...]: the number of
dispatches, then for each process its finish tick, its total waiting time
and its final queue level.

Queues 0, 1 and 2 hold ready processes in order (front to back). Queue 0
has quantum 2, queue 1 quantum 4, and queue 2 no quantum. Each process has
a level (the queue it belongs to), starting at 0. At most one process runs
at a time; processes doing I/O are neither running nor in a queue (any
number can do I/O at once).

Ticks t = 0, 1, 2, ... are simulated in order. Before each tick, if every
process has finished, the simulation ends. Each tick:
1. Every process that becomes ready at t, in process-number order, joins
   the back of the queue of its level. A process becomes ready when it
   arrives, and when an I/O burst ends.
2. If a process is running and some queue with a smaller number than its
   level is not empty, the running process is preempted: it stops running
   and joins the back of the queue of its level (its level is unchanged).
3. If no process is running, the process at the front of the
   smallest-numbered non-empty queue is removed from it and starts running
   (one dispatch). Its quantum use starts at 0.
4. The running process (if any) runs during this tick: the remaining length
   of its current CPU burst and its quantum use each change by 1. Every
   process that is in a queue during this tick adds 1 to its waiting time.
5. At the end of the tick (time t+1), for the running process: if its
   current CPU burst is complete, it stops running; if that was its last
   burst it finishes at t+1, otherwise it starts its next I/O burst of
   length L and becomes ready at t+1+L. Otherwise, if its level is 0 or 1
   and its quantum use equals that level's quantum, it stops running, its
   level goes up by 1, and it joins the back of the queue of its new level
   right away (so before any process that becomes ready at t+1).
Values: procs length 0 to 300, every value between -1 and 120.
""", None, [], brute=None)
def cpu_sched(procs):
    P = _sc_parse(procs)
    if isinstance(P, int):
        return [-1, P]
    n = len(P)
    level = [0] * n
    burst = [0] * n  # index of current burst
    rem = [P[i][1][0] for i in range(n)]
    ready_at = [P[i][0] for i in range(n)]
    finish = [None] * n
    wait = [0] * n
    queues = [[], [], []]
    run, used = None, 0
    disp = 0
    t = 0
    while any(f is None for f in finish):
        for i in range(n):
            if ready_at[i] == t:
                queues[level[i]].append(i)
                ready_at[i] = None
        if run is not None and any(queues[q] for q in range(level[run])):
            queues[level[run]].append(run)
            run = None
        if run is None:
            for q in range(3):
                if queues[q]:
                    run = queues[q].pop(0)
                    used = 0
                    disp += 1
                    break
        for q in range(3):
            for i in queues[q]:
                wait[i] += 1
        if run is not None:
            rem[run] -= 1
            used += 1
            if rem[run] == 0:
                b = P[run][1]
                if burst[run] == len(b) - 1:
                    finish[run] = t + 1
                else:
                    ready_at[run] = t + 1 + b[burst[run] + 1]
                    burst[run] += 2
                    rem[run] = b[burst[run]]
                run = None
            elif level[run] < 2 and used == _SC_Q[level[run]]:
                level[run] += 1
                queues[level[run]].append(run)
                run = None
        t += 1
    out = [disp]
    for i in range(n):
        out += [finish[i], wait[i], level[i]]
    return out


# ---- q04 independent implementation: per-process state machine, queue order by (level, ticket)
def _sched_brute(procs):
    descr = []
    p = 0
    while p < len(procs):
        if len(procs) - p < 2:
            return [-1, len(descr)]
        a, k = procs[p], procs[p + 1]
        if a < 0 or a > 100 or k < 1 or k > 9 or k % 2 != 1 or len(procs) - p - 2 < k:
            return [-1, len(descr)]
        bs = procs[p + 2:p + 2 + k]
        if min(bs) < 1 or max(bs) > 20:
            return [-1, len(descr)]
        descr.append({"arr": a, "bursts": list(bs)})
        p += 2 + k
    for d in descr:
        d.update(state="new", lvl=0, pos=0, left=d["bursts"][0], wake=d["arr"], ticket=0, w=0, fin=-1)
    ticket = 0
    cur = None
    q_used = 0
    count = 0
    clock = 0
    quanta = {0: 2, 1: 4}
    while not all(d["state"] == "done" for d in descr):
        for d in descr:
            if d["state"] in ("new", "io") and d["wake"] == clock:
                ticket += 1
                d["state"], d["ticket"] = "ready", ticket
        if cur is not None:
            better = [d for d in descr if d["state"] == "ready" and d["lvl"] < cur["lvl"]]
            if better:
                ticket += 1
                cur["state"], cur["ticket"] = "ready", ticket
                cur = None
        if cur is None:
            cands = [d for d in descr if d["state"] == "ready"]
            if cands:
                cur = min(cands, key=lambda d: (d["lvl"], d["ticket"]))
                cur["state"] = "run"
                q_used = 0
                count += 1
        for d in descr:
            if d["state"] == "ready":
                d["w"] += 1
        if cur is not None:
            cur["left"] -= 1
            q_used += 1
            if cur["left"] == 0:
                if cur["pos"] + 1 == len(cur["bursts"]):
                    cur["state"], cur["fin"] = "done", clock + 1
                else:
                    cur["state"] = "io"
                    cur["wake"] = clock + 1 + cur["bursts"][cur["pos"] + 1]
                    cur["pos"] += 2
                    cur["left"] = cur["bursts"][cur["pos"]]
                cur = None
            elif cur["lvl"] in quanta and q_used == quanta[cur["lvl"]]:
                cur["lvl"] += 1
                ticket += 1
                cur["state"], cur["ticket"] = "ready", ticket
                cur = None
        clock += 1
    res = [count]
    for d in descr:
        res += [d["fin"], d["w"], d["lvl"]]
    return res


def _gen_sched(r):
    k = r.choice([r.randint(0, 2), 1, 2, 3, r.randint(1, 6), r.randint(4, 12), r.randint(8, 25)])
    burst_arr = r.random() < 0.5
    out = []
    for _ in range(k):
        arr = r.randint(0, 5) if burst_arr else r.choice([0, r.randint(0, 30), r.randint(0, 100), 100])
        n = r.choice([1, 1, 3, 3, 5, 7, 9])
        bs = [r.choice([1, 2, 3, 4, 5, r.randint(1, 20), 20]) for _ in range(n)]
        out += [arr, n] + bs
    if r.random() < 0.1:
        c = r.random()
        if c < 0.3 and out:
            out = out[:-r.randint(1, 3)]
        elif c < 0.6:
            out += r.choice([[0, 2, 1, 1], [101, 1, 1], [-1, 1, 1], [0, 0], [0, 1, 0], [0, 1, 21], [0, 11, 1], [5]])
        else:
            pos = r.randrange(len(out) + 1)
            out[pos:pos] = [r.choice([0, 2, 21, -1, 120])]
    return [out[:300]]


_Q04_EDGES = [
    [[]], [[0]], [[0, 1, 5]], [[0, 2, 1, 1]], [[0, 1, 0]], [[0, 1, 21]], [[101, 1, 1]], [[100, 1, 20]], [[0, 11, 1]],
    [[0, 1, 1, 0, 1, 1]], [[0, 1, 3, 0, 1, 3]], [[0, 1, 10, 3, 1, 1]], [[0, 1, 10, 7, 1, 1]], [[0, 3, 1, 5, 1, 0, 1, 20]],
    [[0, 1, 7, 0, 1, 7, 0, 1, 7]], [[0, 3, 2, 1, 2, 0, 3, 2, 1, 2]], [[5, 1, 1]], [[0, 9, 1, 1, 1, 1, 1, 1, 1, 1, 1]],
    [[0, 1, 20, 1, 1, 20, 2, 1, 20, 3, 1, 1]], [[0, 3, 3, 2, 3, 1, 1, 4]], [[0, 1, 6, 6, 1, 1]], [[0, 1, 2, 2, 1, 1]],
]
TASKS[-1]["gen"] = _gen_sched
TASKS[-1]["edges"] = _Q04_EDGES
TASKS[-1]["brute"] = _sched_brute


# ================================================================ q05 heap allocator
_HP_ARGS = {1: 1, 2: 1, 3: 2, 4: 2}


@task("q05", [("size", "int"), ("ops", "[int]")], "[int]", """
Simulate a memory allocator managing a heap of `size` units (addresses 0 to
size-1). `ops` is a flat list of commands, each an opcode and its
arguments:
  1 n       ALLOC n units
  2 a       FREE the block at address a
  3 a n     REALLOC the block at address a to n units
  4 al n    ALIGNED ALLOC of n units at an address that is a multiple of al
If ops cannot be split from the start into such commands (an unknown opcode
where an opcode is expected, or a command cut off by the end of the list),
return [-1, k] where k is the number of complete commands before the
problem; nothing is simulated then. Otherwise run the commands in order and
return one result per command, followed by the final free list:
[r1, ..., rm, f, a1, l1, ..., af, lf, used] where f is the number of free
blocks, (ai, li) their start addresses and lengths in increasing address
order, and used the total length of all allocated blocks.

The heap is always divided into consecutive blocks, each free or allocated;
initially it is one free block [0, size). Two free blocks are never next to
each other: whenever a block becomes free (or a free part is created) it is
merged with a free block directly before or after it. Block lengths are
always multiples of 4: a request of n units uses m = n rounded up to a
multiple of 4.
Placement (best fit): among the free blocks that can hold the request,
choose the one with the smallest length; if several have that length, the
one with the lowest address. For ALLOC, a free block can hold it if its
length is at least m, and the new block starts at the free block's start.
For ALIGNED ALLOC, let s be the free block's start rounded up to a multiple
of al; it can hold the request if s + m is at most the free block's end, and
the new block is [s, s+m). The unused parts of the chosen free block before
and after the new block (if not empty) stay free.
Commands:
- ALLOC n: -3 if n < 1. Otherwise -1 if no free block can hold it, else the
  new block's address.
- ALIGNED ALLOC al n: -3 if al is not one of 4, 8, 16, 32, 64, or n < 1.
  Otherwise -1 if no free block can hold it, else the new block's address.
- FREE a: -2 if a is not the start address of an allocated block. Otherwise
  the block becomes free; result 0.
- REALLOC a n: -2 if a is not the start address of an allocated block;
  otherwise -3 if n < 1. Otherwise, with c the block's length:
  - m = c: nothing changes; result a.
  - m < c: the block keeps its start and gets length m; the rest becomes
    free; result a.
  - m > c and the block directly after it is free and c plus its length is
    at least m: the block grows in place to length m, taking the space from
    the start of that free block; result a.
  - otherwise: find a free block for m units by the ALLOC rule while the old
    block is still allocated. If there is none, result -1 and nothing
    changes. Otherwise the new block is placed there, then the old block
    becomes free; result the new address.
Values: size is a multiple of 4 between 4 and 400; ops length 0 to 200,
every value between -5 and 500.
""", None, [], brute=None)
def heap_sim(size, ops):
    cmds, i = [], 0
    while i < len(ops):
        o = ops[i]
        if o not in _HP_ARGS or i + _HP_ARGS[o] >= len(ops):
            return [-1, len(cmds)]
        cmds.append(ops[i:i + 1 + _HP_ARGS[o]])
        i += 1 + _HP_ARGS[o]
    blocks = [[0, size, False]]  # [start, length, allocated], in address order

    def norm():
        out = []
        for b in blocks:
            if b[1] == 0:
                continue
            if out and not out[-1][2] and not b[2]:
                out[-1][1] += b[1]
            else:
                out.append(b)
        blocks[:] = out

    def place(m, al):
        best = None
        for j, (st, ln, used) in enumerate(blocks):
            if used:
                continue
            s = -(-st // al) * al
            if s + m <= st + ln and (best is None or ln < blocks[best][1]):
                best = j
        if best is None:
            return -1
        st, ln, _ = blocks[best]
        s = -(-st // al) * al
        blocks[best:best + 1] = [[st, s - st, False], [s, m, True], [s + m, st + ln - s - m, False]]
        norm()
        return s

    def find(a):
        for j, b in enumerate(blocks):
            if b[0] == a and b[2]:
                return j
        return None
    res = []
    for c in cmds:
        o = c[0]
        if o == 1:
            res.append(-3 if c[1] < 1 else place(-(-c[1] // 4) * 4, 4))
        elif o == 4:
            al, n = c[1], c[2]
            res.append(-3 if al not in (4, 8, 16, 32, 64) or n < 1 else place(-(-n // 4) * 4, al))
        elif o == 2:
            j = find(c[1])
            if j is None:
                res.append(-2)
            else:
                blocks[j][2] = False
                norm()
                res.append(0)
        else:
            a, n = c[1], c[2]
            j = find(a)
            if j is None:
                res.append(-2)
                continue
            if n < 1:
                res.append(-3)
                continue
            m = -(-n // 4) * 4
            cl = blocks[j][1]
            if m == cl:
                res.append(a)
            elif m < cl:
                blocks[j:j + 1] = [[a, m, True], [a + m, cl - m, False]]
                norm()
                res.append(a)
            elif j + 1 < len(blocks) and not blocks[j + 1][2] and cl + blocks[j + 1][1] >= m:
                nb = blocks[j + 1]
                take = m - cl
                blocks[j][1] = m
                nb[0] += take
                nb[1] -= take
                norm()
                res.append(a)
            else:
                s = place(m, 4)
                if s >= 0:
                    j = find(a)
                    blocks[j][2] = False
                    norm()
                res.append(s)
    free = [(b[0], b[1]) for b in blocks if not b[2]]
    return res + [len(free)] + [x for fb in free for x in fb] + [sum(b[1] for b in blocks if b[2])]


# ---- q05 independent implementation: one owner cell per heap unit, free runs recomputed by scanning
def _heap_brute(size, ops):
    seq, p = [], 0
    arity = {1: 2, 2: 2, 3: 3, 4: 3}
    while p < len(ops):
        if ops[p] not in arity or p + arity[ops[p]] > len(ops):
            return [-1, len(seq)]
        seq.append(tuple(ops[p:p + arity[ops[p]]]))
        p += arity[ops[p]]
    owner = [0] * size  # 0 free, else block id
    start_of = {}  # block id -> start
    nid = [0]

    def runs():
        out, x = [], 0
        while x < size:
            if owner[x] == 0:
                y = x
                while y < size and owner[y] == 0:
                    y += 1
                out.append((x, y - x))
                x = y
            else:
                x += 1
        return out

    def blen(bid):
        return sum(1 for v in owner if v == bid)

    def rnd(n):
        return (n + 3) // 4 * 4

    def alloc(m, al):
        cand = []
        for st, ln in runs():
            s = st if st % al == 0 else st + (al - st % al)
            if s + m <= st + ln:
                cand.append((ln, st, s))
        if not cand:
            return -1
        ln, st, s = min(cand)
        nid[0] += 1
        for x in range(s, s + m):
            owner[x] = nid[0]
        start_of[nid[0]] = s
        return s

    def at(a):
        if 0 <= a < size and owner[a] != 0 and start_of[owner[a]] == a:
            return owner[a]
        return None
    out = []
    for cmd in seq:
        if cmd[0] == 1:
            out.append(alloc(rnd(cmd[1]), 4) if cmd[1] >= 1 else -3)
        elif cmd[0] == 4:
            if cmd[1] in (4, 8, 16, 32, 64) and cmd[2] >= 1:
                out.append(alloc(rnd(cmd[2]), cmd[1]))
            else:
                out.append(-3)
        elif cmd[0] == 2:
            b = at(cmd[1])
            if b is None:
                out.append(-2)
            else:
                for x in range(size):
                    if owner[x] == b:
                        owner[x] = 0
                del start_of[b]
                out.append(0)
        else:
            b = at(cmd[1])
            if b is None:
                out.append(-2)
                continue
            if cmd[2] < 1:
                out.append(-3)
                continue
            a, m, c = cmd[1], rnd(cmd[2]), blen(b)
            if m <= c:
                for x in range(a + m, a + c):
                    owner[x] = 0
                out.append(a)
                continue
            after = a + c
            room = 0
            while after + room < size and owner[after + room] == 0:
                room += 1
            if c + room >= m:
                for x in range(a, a + m):
                    owner[x] = b
                out.append(a)
                continue
            s = alloc(m, 4)
            if s >= 0:
                for x in range(size):
                    if owner[x] == b:
                        owner[x] = 0
                del start_of[b]
            out.append(s)
    fr = runs()
    return out + [len(fr)] + [v for f in fr for v in f] + [sum(1 for v in owner if v)]


def _gen_heap(r):
    size = r.choice([4, 8, 16, 32, 40, 64, 100, 128, 256, 400, 4 * r.randint(1, 100)])
    ops = []
    addrs = [0]
    for _ in range(r.randint(0, 40)):
        c = r.random()
        n = r.choice([1, 2, 3, 4, 5, 8, 12, 16, r.randint(1, 40), r.randint(1, size), 0, -1, size, size + 1])
        if c < 0.35:
            ops += [1, n]
        elif c < 0.6:
            ops += [2, r.choice(addrs + [r.randint(-1, size), 1])]
        elif c < 0.8:
            ops += [3, r.choice(addrs), n]
        else:
            ops += [4, r.choice([4, 8, 16, 32, 64, 4, 8, 16, 2, 0, 12, 128]), n]
        addrs.append(r.choice([4 * r.randint(0, size // 4), 0, 4, 8, 16, 32, 64]))
        if len(ops) > 190:
            break
    if r.random() < 0.06:
        k = r.random()
        if k < 0.5 and ops:
            ops = ops[:-1]
        else:
            ops.insert(r.randrange(len(ops) + 1), r.choice([0, 5, -1]))
    return [size, ops[:200]]


def _heap_smart(r):
    """generator whose FREE/REALLOC addresses come from earlier results"""
    size = r.choice([16, 32, 64, 100, 128, 200, 256, 400])
    ops = []
    live = []
    for _ in range(r.randint(2, 45)):
        c = r.random()
        n = r.choice([1, 3, 4, 5, 8, 13, 16, 20, 32, r.randint(1, size // 2)])
        if c < 0.4 or not live:
            ops += [1, n] if r.random() < 0.75 else [4, r.choice([8, 16, 32, 64]), n]
        elif c < 0.7:
            ops += [2, r.choice(live)]
        else:
            ops += [3, r.choice(live), n]
        res = heap_sim(size, ops)
        k = sum(1 for _ in _iter_cmds(ops))
        live = sorted({x for x in res[:k] if x >= 0 and x % 4 == 0} | ({0} if res[:k] else set()))
        if len(ops) > 190:
            break
    return [size, ops[:200]]


def _iter_cmds(ops):
    i = 0
    while i < len(ops):
        yield ops[i]
        i += 1 + _HP_ARGS[ops[i]]


def _gen_heap2(r):
    return _gen_heap(r) if r.random() < 0.45 else _heap_smart(r)


_Q05_EDGES = [
    [4, []], [4, [1]], [4, [9, 1]], [4, [1, 1]], [4, [1, 5]], [4, [1, 0]], [4, [1, 4, 1, 1]], [8, [1, 4, 1, 4, 2, 0, 2, 4]],
    [16, [1, 4, 1, 4, 1, 4, 2, 4, 2, 0, 2, 8]], [16, [1, 4, 1, 4, 1, 4, 2, 0, 2, 8, 1, 4]], [32, [1, 8, 1, 4, 1, 8, 1, 4, 2, 0, 2, 8, 1, 4]],
    [32, [1, 4, 4, 16, 4]], [32, [1, 4, 4, 16, 20, 4, 8, 1]], [32, [4, 3, 4, 4, 0, 4, 4, -1, 4, 64, 4]], [64, [1, 4, 4, 64, 4]],
    [16, [1, 8, 3, 0, 4]], [16, [1, 8, 3, 0, 8]], [16, [1, 8, 3, 0, 12]], [16, [1, 8, 1, 4, 3, 0, 12]], [16, [1, 8, 1, 4, 3, 0, 16]],
    [16, [1, 4, 1, 4, 2, 0, 3, 4, 8]], [24, [1, 4, 1, 4, 1, 4, 2, 0, 3, 4, 8]], [16, [3, 0, 4]], [16, [1, 4, 3, 0, 0]], [16, [1, 4, 3, 4, 0]],
    [16, [1, 4, 2, 0, 2, 0]], [16, [2, 3]], [400, [1, 400, 2, 0, 1, 401]], [12, [4, 8, 4, 4, 8, 4]], [12, [1, 4, 1, 4, 1, 4, 2, 4, 3, 0, 8]],
]
TASKS[-1]["gen"] = _gen_heap2
TASKS[-1]["edges"] = _Q05_EDGES
TASKS[-1]["brute"] = _heap_brute


# ================================================================ q06 JSON subset + path query
class _JErr(Exception):
    def __init__(self, p):
        self.p = p


def _j_parse(s):
    """recursive descent over characters; values: ('num',v) ('str',text) ('bool',b) ('null',) ('arr',[..]) ('obj',[(k,v)..])"""
    n = len(s)
    i = [0]

    def ws():
        while i[0] < n and s[i[0]] in " \n":
            i[0] += 1

    def fail():
        raise _JErr(i[0])

    def peek():
        return s[i[0]] if i[0] < n else None

    def lit(word, val):
        for ch in word:
            if peek() != ch:
                fail()
            i[0] += 1
        return val

    def string():
        i[0] += 1  # opening quote
        out = []
        while True:
            c = peek()
            if c is None or c == "\n":
                fail()
            if c == '"':
                i[0] += 1
                return "".join(out)
            if c == "\\":
                i[0] += 1
                e = peek()
                if e not in ('"', "\\", "n"):
                    fail()
                out.append("\n" if e == "n" else e)
                i[0] += 1
            else:
                out.append(c)
                i[0] += 1

    def number():
        st = i[0]
        if peek() == "-":
            i[0] += 1
        c = peek()
        if c is None or not c.isdigit():
            fail()
        if c == "0":
            i[0] += 1
            if peek() is not None and peek().isdigit():
                fail()
        else:
            while peek() is not None and peek().isdigit():
                i[0] += 1
        v = int(s[st:i[0]])
        if abs(v) > 10 ** 15:
            raise _JErr(st)
        return ("num", v)

    def value():
        c = peek()
        if c == "{":
            i[0] += 1
            ws()
            mem, keys = [], set()
            if peek() == "}":
                i[0] += 1
                return ("obj", mem)
            while True:
                if peek() != '"':
                    fail()
                kp = i[0]
                k = string()
                if k in keys:
                    raise _JErr(kp)
                keys.add(k)
                ws()
                if peek() != ":":
                    fail()
                i[0] += 1
                ws()
                mem.append((k, value()))
                ws()
                if peek() == ",":
                    i[0] += 1
                    ws()
                elif peek() == "}":
                    i[0] += 1
                    return ("obj", mem)
                else:
                    fail()
        if c == "[":
            i[0] += 1
            ws()
            el = []
            if peek() == "]":
                i[0] += 1
                return ("arr", el)
            while True:
                el.append(value())
                ws()
                if peek() == ",":
                    i[0] += 1
                    ws()
                elif peek() == "]":
                    i[0] += 1
                    return ("arr", el)
                else:
                    fail()
        if c == '"':
            return ("str", string())
        if c == "t":
            return lit("true", ("bool", True))
        if c == "f":
            return lit("false", ("bool", False))
        if c == "n":
            return lit("null", ("null",))
        if c == "-" or (c is not None and c.isdigit()):
            return number()
        fail()
    ws()
    v = value()
    ws()
    if i[0] < n:
        fail()
    return v


def _j_path(s):
    """returns list of steps or raises _JErr"""
    n = len(s)
    i = 0
    if n == 0 or s[0] != "$":
        raise _JErr(0)
    i = 1
    steps = []
    isname = lambda c: c is not None and (c.isalnum() and c.isascii() or c == "_")
    at = lambda k: s[k] if k < n else None
    while i < n:
        c = s[i]
        if c == ".":
            if at(i + 1) == ".":
                j = i + 2
                if not isname(at(j)):
                    raise _JErr(j)
                while isname(at(j)):
                    j += 1
                steps.append(("desc", s[i + 2:j]))
                i = j
            elif at(i + 1) == "*":
                steps.append(("all",))
                i += 2
            else:
                j = i + 1
                if not isname(at(j)):
                    raise _JErr(j)
                while isname(at(j)):
                    j += 1
                steps.append(("key", s[i + 1:j]))
                i = j
        elif c == "[":
            j = i + 1
            if at(j) == "*":
                if at(j + 1) != "]":
                    raise _JErr(j + 1)
                steps.append(("all",))
                i = j + 2
                continue
            st = j
            if at(j) == "-":
                j += 1
            d0 = j
            while at(j) is not None and at(j).isdigit():
                if j - d0 == 9:
                    raise _JErr(j)
                j += 1
            if j == d0:
                raise _JErr(j)
            if at(j) != "]":
                raise _JErr(j)
            steps.append(("idx", int(s[st:j])))
            i = j + 1
        else:
            raise _JErr(i)
    return steps


def _j_kind(v):
    k = v[0]
    if k == "num":
        return [0, v[1]]
    if k == "str":
        return [1, len(v[1])]
    if k == "bool":
        return [2, int(v[1])]
    if k == "null":
        return [3, 0]
    return [4 if k == "arr" else 5, len(v[1])]


@task("q06", [("doc", "[int]"), ("path", "[int]")], "[int]", """
Parse a document in a small JSON-like format and evaluate a path query on
it. `doc` and `path` are ASCII codes (doc: only code 10, the newline, and
codes 32..126; path: codes 32..126). Return [-1, p] if the document is
invalid, else [-2, p] if the path is invalid, else [count, k1, v1, ...,
kc, vc] describing the selected values in order (kinds below).

Document grammar. Whitespace is spaces and newlines; it may appear at the
start and end and between any two tokens, and nowhere else.
  value  = object | array | string | number | true | false | null
  object = "{" [ string ":" value { "," string ":" value } ] "}"
  array  = "[" [ value { "," value } ] "]"
A string is '"', then any number of characters, then '"'. A character is
any code 32..126 other than '"' and '\\', or an escape: '\\' followed by '"',
'\\' or 'n' (standing for '"', '\\' and a newline). A number is an optional
'-' followed by either the digit 0 alone or a digit 1-9 followed by any
number of digits (so no leading zeros, fractions or exponents); its value
must be between -10^15 and 10^15. The string before ':' is a member's key;
keys are compared after replacing escapes, and an object must not have two
members with the same key. The document is exactly one value.
Error position: read the document from left to right and report the first
of these problems:
- a character that cannot continue a valid document (as far as the grammar
  goes): p is its 0-based position; if the text ends where a document
  cannot end, p is the length of doc;
- a number whose value is out of range: p is the position of its first
  character, reported when the number ends (at the first character after
  it that is not a digit, or the end of the text, before looking at that
  character);
- a key equal to an earlier key of the same object: p is the position of
  its opening '"', reported when its closing '"' is read.

Path grammar: "$" followed by zero or more steps, with no spaces anywhere:
  .name    the member of an object with key name
  .*  or [*]   all members' values of an object, or all elements of an
           array, in document order
  ..name   every value anywhere inside the current value (at any depth,
           not the current value itself) that is the value of a member
           with key name, in the order they start in the document
  [i]      element i of an array (0 is the first; a negative i counts from
           the end, -1 being the last)
name is one or more of the characters A-Z a-z 0-9 _. i is an optional '-'
followed by 1 to 9 digits (leading zeros allowed). If the path is invalid,
p is the 0-based position of the first character that cannot continue a
valid path, or the length of the path if it ends too early.
Evaluation: start with the list [the whole document]. Each step is applied
to every value of the current list in order and the results are put
together in that order to form the next list. A step that does not apply
(a name that is not a key, an index out of range, a key step on a
non-object, an index step on a non-array, * on a value that is neither)
gives nothing for that value. Selected values are described by two numbers
[kind, v]: number [0, value]; string [1, its number of characters, an
escape counting as one]; true [2, 1]; false [2, 0]; null [3, 0]; array
[4, number of elements]; object [5, number of members].
Values: doc length 0 to 300; path length 0 to 60.
""", None, [], brute=None)
def json_query(doc, path):
    try:
        root = _j_parse(_txt(doc))
    except _JErr as e:
        return [-1, e.p]
    try:
        steps = _j_path(_txt(path))
    except _JErr as e:
        return [-2, e.p]
    cur = [root]

    def desc(v, name, acc):
        if v[0] == "obj":
            for k, x in v[1]:
                if k == name:
                    acc.append(x)
                desc(x, name, acc)
        elif v[0] == "arr":
            for x in v[1]:
                desc(x, name, acc)
        return acc
    for st in steps:
        nxt = []
        for v in cur:
            if st[0] == "key":
                if v[0] == "obj":
                    nxt += [x for k, x in v[1] if k == st[1]]
            elif st[0] == "all":
                if v[0] == "obj":
                    nxt += [x for _, x in v[1]]
                elif v[0] == "arr":
                    nxt += list(v[1])
            elif st[0] == "idx":
                if v[0] == "arr":
                    j = st[1] + len(v[1]) if st[1] < 0 else st[1]
                    if 0 <= j < len(v[1]):
                        nxt.append(v[1][j])
            else:
                nxt += desc(v, st[1], [])
        cur = nxt
    return [len(cur)] + [x for v in cur for x in _j_kind(v)]


# ---- q06 independent implementation
_JP_RE = re.compile(r"\$(?:\.[A-Za-z0-9_]+|\.\*|\.\.[A-Za-z0-9_]+|\[\*\]|\[-?[0-9]{1,9}\])*\Z")


def _json_brute(doc, path):
    s = "".join(map(chr, doc))
    n = len(s)
    # node: dict(kind=..., pos=start, val=..., items=[...]) ; items for obj: list of (key, node)
    stack = []  # frames: [node, state, keyset, pending_key]
    root = None
    p = 0

    def bad(q):
        return [-1, q]

    def attach(node):
        nonlocal root
        if not stack:
            root = node
            return
        fr = stack[-1]
        if fr[0]["kind"] == "arr":
            fr[0]["items"].append(node)
        else:
            fr[0]["items"].append((fr[3], node))
        fr[1] = "after"
    expecting_value = True  # at top: need a value
    done_top = False
    while True:
        while p < n and s[p] in " \n":
            p += 1
        if p == n:
            if done_top:
                break
            return bad(n)
        c = s[p]
        if done_top:
            return bad(p)
        fr = stack[-1] if stack else None
        st = fr[1] if fr else ("value" if expecting_value else None)
        if st in ("after",):
            closer = "]" if fr[0]["kind"] == "arr" else "}"
            if c == ",":
                fr[1] = "value" if fr[0]["kind"] == "arr" else "key"
                p += 1
                continue
            if c == closer:
                p += 1
                node = stack.pop()[0]
                attach(node)
                if not stack:
                    done_top = True
                continue
            return bad(p)
        if st in ("key", "firstkey"):
            if c == "}" and st == "firstkey":
                p += 1
                node = stack.pop()[0]
                attach(node)
                if not stack:
                    done_top = True
                continue
            if c != '"':
                return bad(p)
            kpos = p
            m = re.compile(r'"((?:[ !#-\[\]-~]|\\["\\n])*)"').match(s, p)
            if not m:
                # find where the string goes wrong
                q = p + 1
                while q < n:
                    if s[q] == '"':
                        break
                    if s[q] == "\\":
                        if q + 1 >= n or s[q + 1] not in '"\\n':
                            return bad(min(q + 1, n))
                        q += 2
                        continue
                    if not (32 <= ord(s[q]) <= 126):
                        return bad(q)
                    q += 1
                return bad(q)
            key = m.group(1).replace("\\\\", "\0").replace('\\"', '"').replace("\\n", "\n").replace("\0", "\\")
            if key in fr[2]:
                return bad(kpos)
            fr[2].add(key)
            fr[3] = key
            fr[1] = "colon"
            p = m.end()
            continue
        if st == "colon":
            if c != ":":
                return bad(p)
            fr[1] = "value"
            p += 1
            continue
        # a value is expected (st is "value" or "firstvalue")
        if st == "firstvalue" and c == "]":
            p += 1
            node = stack.pop()[0]
            attach(node)
            if not stack:
                done_top = True
            continue
        start = p
        if c == "[":
            node = {"kind": "arr", "pos": start, "items": []}
            stack.append([node, "firstvalue", None, None])
            p += 1
            continue
        if c == "{":
            node = {"kind": "obj", "pos": start, "items": []}
            stack.append([node, "firstkey", set(), None])
            p += 1
            continue
        if c == '"':
            q = p + 1
            chars = 0
            while True:
                if q >= n:
                    return bad(n)
                if s[q] == '"':
                    break
                if s[q] == "\\":
                    if q + 1 >= n:
                        return bad(n)
                    if s[q + 1] not in '"\\n':
                        return bad(q + 1)
                    q += 2
                elif s[q] == "\n":
                    return bad(q)
                else:
                    q += 1
                chars += 1
            node = {"kind": "str", "pos": start, "val": chars}
            p = q + 1
        elif c in "tfn":
            word = {"t": "true", "f": "false", "n": "null"}[c]
            for k, ch in enumerate(word):
                if p + k >= n:
                    return bad(n)
                if s[p + k] != ch:
                    return bad(p + k)
            node = {"kind": {"t": "true", "f": "false", "n": "null"}[c], "pos": start}
            p += len(word)
        elif c == "-" or c.isdigit():
            m = re.compile(r"-?(0|[1-9][0-9]*)").match(s, p)
            if not m:
                return bad(min(p + 1, n))
            e = m.end()
            if abs(int(m.group(0))) > 10 ** 15:
                return bad(p)
            if m.group(1) == "0" and e < n and s[e].isdigit():
                return bad(e)
            node = {"kind": "num", "pos": start, "val": int(m.group(0))}
            p = e
        else:
            return bad(p)
        attach(node)
        if not stack:
            done_top = True
    # path
    t = "".join(map(chr, path))
    if not _JP_RE.match(t):
        viable = lambda u: any(_JP_RE.match(u + c) for c in ("", "a", "]", "0]", "*]"))
        k = 0
        while k < len(t) and viable(t[:k + 1]):
            k += 1
        return [-2, k]
    steps = re.findall(r"\.\.[A-Za-z0-9_]+|\.\*|\.[A-Za-z0-9_]+|\[\*\]|\[-?[0-9]+\]", t[1:])

    def every(node):
        """all (key, node) member pairs strictly inside node"""
        out = []
        if node["kind"] == "obj":
            for k, x in node["items"]:
                out.append((k, x))
                out += every(x)
        elif node["kind"] == "arr":
            for x in node["items"]:
                out += every(x)
        return out
    cur = [root]
    for stp in steps:
        res = []
        for node in cur:
            if stp.startswith(".."):
                hits = [x for k, x in every(node) if k == stp[2:]]
                res += sorted(hits, key=lambda x: x["pos"])
            elif stp in (".*", "[*]"):
                if node["kind"] == "obj":
                    res += [x for _, x in node["items"]]
                elif node["kind"] == "arr":
                    res += node["items"]
            elif stp.startswith("["):
                if node["kind"] == "arr":
                    i = int(stp[1:-1])
                    L = len(node["items"])
                    if -L <= i < L:
                        res.append(node["items"][i])
            else:
                if node["kind"] == "obj":
                    res += [x for k, x in node["items"] if k == stp[1:]]
        cur = res
    out = [len(cur)]
    for x in cur:
        k = x["kind"]
        out += {"num": [0, x.get("val")], "str": [1, x.get("val")], "true": [2, 1], "false": [2, 0], "null": [3, 0],
                "arr": [4, len(x.get("items", []))], "obj": [5, len(x.get("items", []))]}[k]
    return out


# ---- q06 generator
_JG_KEYS = ["a", "b", "id", "x", "items", "n_1", "A", "a b", 'q"t', "k\\", "nl\n"]


def _jg_value(r, d):
    c = r.random()
    if d > 3 or c < 0.35:
        k = r.random()
        if k < 0.45:
            return r.choice([0, 1, -1, 7, 42, -300, 10 ** 15, -10 ** 15, r.randint(-1000, 1000)])
        if k < 0.75:
            return r.choice(["", "hi", "a\"b", "x\\y", "line\nbreak", "  ", "abc"])
        return r.choice([True, False, None])
    if c < 0.65:
        return [_jg_value(r, d + 1) for _ in range(r.randint(0, 4))]
    keys = r.sample(_JG_KEYS[:8] if r.random() < 0.8 else _JG_KEYS, r.randint(0, 4))
    return [(k, _jg_value(r, d + 1)) for k in keys], "obj"


def _jg_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def _jg_dump(r, v, sp):
    w = lambda: r.choice(["", "", "", " ", "\n", "  "]) if sp else ""
    if isinstance(v, tuple):
        return "{" + w() + ("," + w()).join(_jg_str(k) + w() + ":" + w() + _jg_dump(r, x, sp) + w() for k, x in v[0]) + "}"
    if isinstance(v, list):
        return "[" + w() + ("," + w()).join(_jg_dump(r, x, sp) + w() for x in v) + "]"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if v is None:
        return "null"
    if isinstance(v, str):
        return _jg_str(v)
    return str(v)


def _jg_keys(v, acc):
    if isinstance(v, tuple):
        for k, x in v[0]:
            acc.append(k)
            _jg_keys(x, acc)
    elif isinstance(v, list):
        for x in v:
            _jg_keys(x, acc)
    return acc


def _jg_walk(r, v, names):
    """a path that mostly follows the document's real structure"""
    steps = []
    cur = [v]
    for _ in range(r.randint(0, 4)):
        objs = [x for x in cur if isinstance(x, tuple) and x[0]]
        arrs = [x for x in cur if isinstance(x, list) and x]
        if not objs and not arrs and r.random() < 0.85:
            break
        c = r.random()
        if c < 0.12:
            steps.append(".." + r.choice(names))
            break
        if c < 0.25:
            steps.append(r.choice([".*", "[*]"]))
            cur = [y for x in cur for y in (x if isinstance(x, list) else [z for _, z in x[0]] if isinstance(x, tuple) else [])]
        elif objs and (not arrs or r.random() < 0.5):
            o = r.choice(objs)
            k = r.choice([k for k, _ in o[0]])
            if not re.fullmatch(r"[A-Za-z0-9_]+", k):
                steps.append("." + r.choice(names))
                break
            steps.append("." + k)
            cur = [z for x in cur if isinstance(x, tuple) for kk, z in x[0] if kk == k]
        elif arrs:
            a = r.choice(arrs)
            i = r.randrange(len(a)) - (len(a) if r.random() < 0.3 else 0)
            steps.append("[%d]" % i)
            cur = [x[i] for x in cur if isinstance(x, list) and -len(x) <= i < len(x)]
        else:
            steps.append(r.choice(["[0]", ".a", ".*", "[-1]"]))
            break
    return "$" + "".join(steps)


def _gen_json(r):
    for _ in range(20):
        v = _jg_value(r, 0) if r.random() < 0.85 else _jg_value(r, -2)
        s = _jg_dump(r, v, r.random() < 0.5)
        scalar = not isinstance(v, (list, tuple)) or not (v[0] if isinstance(v, tuple) else v)
        if len(s) <= 300 and (not scalar or r.random() < 0.25):
            break
    if r.random() < 0.1:
        s = r.choice(["", " ", "\n"]) + s + r.choice(["", " ", "\n"])
    if r.random() < 0.28:
        k = r.random()
        i = r.randrange(len(s) + 1)
        if k < 0.3:
            s = s[:i] + s[i + 1:]
        elif k < 0.6:
            s = s[:i] + r.choice([",", "]", "}", ":", '"', "0", "-", "\\", "x", " ", "\n", "{", "[", "1"]) + s[i:]
        elif k < 0.75:
            s = s[:i]
        else:
            s = r.choice(['{"a":1,"a":2}', '[01]', '[-]', '[1,]', '{"a" 1}', '"\\u0041"', '[tru]', 'nul', '[1 2]',
                          '{"a":1,}', '1234567890123456', '[-1000000000000001]', '{"x":{"y":1,"y":2}}', '{"a\\"":1,"a\\"":2}',
                          '[1]x', '{,}', '"tab\\qhere"', '[1000000000000000,-0]', '{"k":[]," k":{}}', '"abc'])
    keys = _jg_keys(v, [])
    names = [k for k in keys if re.fullmatch(r"[A-Za-z0-9_]+", k)] or ["a"]
    if r.random() < 0.75:
        pth = _jg_walk(r, v, names)
    else:
        steps = []
        for _ in range(r.randint(0, 4)):
            c = r.random()
            if c < 0.35:
                steps.append("." + r.choice(names + ["zz"]))
            elif c < 0.5:
                steps.append(r.choice([".*", "[*]"]))
            elif c < 0.7:
                steps.append("[" + str(r.choice([0, 1, 2, -1, -2, 3, -5, 10])) + "]")
            else:
                steps.append(".." + r.choice(names))
        pth = "$" + "".join(steps)
    if r.random() < 0.15:
        pth = r.choice(["", "a", "$.", "$..", "$..*", "$[", "$[1", "$[-]", "$[1234567890]", "$[000000001]", "$.a b",
                        "$[*", "$.*.", "$x", "$.a.", "$[ 1]", "$.-a", "$[--1]", "$..a..", "$ .a", "$.a[0]]"])
    return [S(s[:300]), S(pth[:60])]


_Q06_EDGES = [[S(d), S(p)] for d, p in [
    ("", "$"), (" ", "$"), ("1", "$"), ("1", ""), ("1", "x"), ("[1,2,3]", "$[0]"), ("[1,2,3]", "$[-1]"), ("[1,2,3]", "$[-4]"),
    ("[1,2,3]", "$[3]"), ("[1,2,3]", "$.*"), ("{\"a\":1}", "$[0]"), ("[[1,2],[3]]", "$[*][*]"), ("[[1,2],[3]]", "$.*[-1]"),
    ('{"a":{"a":{"a":1}}}', "$..a"), ('{"a":{"a":{"a":1}}}', "$..a..a"), ('{"b":[{"a":1},{"a":[2,{"a":3}]}],"a":4}', "$..a"),
    ('{"a":1,"a":2}', "$"), ('{"a\\"":1,"a\\"":2}', "$"), ('{"a":1,"b":{"a":2,"a":3}}', "$"), ("[01]", "$"), ("[-]", "$"),
    ("[-0]", "$[0]"), ("[1,]", "$"), ("{,}", "$"), ("[tru]", "$"), ("nul", "$"), ("nulx", "$"), ("[1 2]", "$"), ("1 2", "$"),
    ("1000000000000000", "$"), ("-1000000000000000", "$"), ("1000000000000001", "$"), ("[1000000000000001x", "$"),
    ('"a\\nb\\\\c\\"d"', "$"), ('"a\\tb"', "$"), ('"abc', "$"), ('"ab\nc"', "$"), ('{"x":[]}', "$.x"), ('{"x":{}}', "$.x"),
    ("[true,false,null]", "$[*]"), ('{"a":1}', "$."), ('{"a":1}', "$.."), ('{"a":1}', "$..*"), ('{"a":1}', "$[1234567890]"),
    ('[1]', "$[000000000]"), ('[1]', "$[-000000001]"), ('{"a":1}', "$.a.b"), ('{"a b":1}', "$.a"), ('{ "a" : [ 1 , 2 ] }', "$.a[1]"),
    ("{}", "$.*"), ("[]", "$[0]"), ("[{}]", "$..a"), ('{"a":[1,{"a":2}]}', "$.a..a"), ('{"a":1}', "$[*"), ('{"a":1}', "$ .a"),
]]
TASKS[-1]["gen"] = _gen_json
TASKS[-1]["edges"] = _Q06_EDGES
TASKS[-1]["brute"] = _json_brute
