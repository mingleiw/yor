"""Hard held-out set: medium tasks, only for scoring after fixes."""
from common import *
import math, datetime, base64, re, ipaddress
from tasks_harddev import roman, _dim

TASKS = []


def task(id, params, ret, spec, gen, edges, brute=None):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, gen=gen, edges=edges, brute=brute))
        return f
    return deco


def S(s):
    return codes(s)


# ---------------------------------------------------------------- 1 utf16
def _gen_u16(r):
    out = []
    for _ in range(r.randint(0, 8)):
        c = r.random()
        if c < 0.5:
            out.append(r.choice([0, 0x41, 0xD7FF, 0xE000, 0xFFFF, r.randint(0, 0xD7FF), r.randint(0xE000, 0xFFFF)]))
        elif c < 0.8:
            cp = r.choice([0x10000, 0x10FFFF, r.randint(0x10000, 0x10FFFF)]) - 0x10000
            out += [0xD800 + (cp >> 10), 0xDC00 + (cp & 0x3FF)]
        elif c < 0.9:
            out.append(r.choice([0xD800, 0xDBFF, r.randint(0xD800, 0xDBFF)]))
        else:
            out.append(r.choice([0xDC00, 0xDFFF, r.randint(0xDC00, 0xDFFF)]))
    return [out]

@task("y01", [("u", "[int]")], "int", """
`u` is a sequence of UTF-16 code units (each 0..65535). If it is valid UTF-16,
return the number of code points it encodes; otherwise return -1.
A unit outside 0xD800..0xDFFF is one code point by itself. A high surrogate
(0xD800..0xDBFF) must be followed immediately by a low surrogate
(0xDC00..0xDFFF), and the pair is one code point. A low surrogate that does
not directly follow a high surrogate, or a high surrogate not followed by a
low one (including at the end), makes the input invalid. Empty input: 0.
Values: length 0 to 30.
""", _gen_u16, [[[]], [[0xD800]], [[0xDC00]], [[0xD800, 0xDC00]], [[0xDC00, 0xD800]], [[0xD800, 0xD800, 0xDC00]], [[0xFFFF, 0xE000]], [[0xDBFF, 0xDFFF, 0x41]]])
def utf16_count(u):
    try:
        return len(b"".join(x.to_bytes(2, "little") for x in u).decode("utf-16-le", "strict"))
    except UnicodeDecodeError:
        return -1


# ---------------------------------------------------------------- 2 roman add
def _rv(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return 0
    for v in range(1, 4000):
        if roman(v) == t:
            return v
    return 0

def _gen_radd(r):
    def one():
        c = r.random()
        if c < 0.88:
            return roman(r.choice([1, 4, 9, 1999, 2000, 3999, r.randint(1, 3999), r.randint(1, 50), r.randint(1, 1999), r.randint(1, 1999), r.randint(1, 500)]))
        return r.choice(["", "IIII", "IC", "iv", "MMMM", "VX", "XM", "I V"])
    return [S(one()), S(one())]

@task("y02", [("a", "[int]"), ("b", "[int]")], "[int]", """
`a` and `b` are strings (ASCII codes). If both are standard Roman numerals and
their values add up to at most 3999, return the standard Roman numeral of the
sum as ASCII codes; otherwise return [] (empty).
The standard numeral of a value 1..3999 is written, from left to right, as
its thousands, hundreds, tens and ones digit, each in exactly this form:
- thousands 0..3: "", M, MM, MMM
- hundreds 0..9: "", C, CC, CCC, CD, D, DC, DCC, DCCC, CM
- tens 0..9: "", X, XX, XXX, XL, L, LX, LXX, LXXX, XC
- ones 0..9: "", I, II, III, IV, V, VI, VII, VIII, IX
Any other string (empty, lowercase, other characters, or another arrangement
such as IIII or IC) is not standard.
Values: each length 0 to 20; codes 0..127.
""", _gen_radd, [[S("I"), S("I")], [S("MMMCMXCIX"), S("I")], [S("MMM"), S("CMXCIX")], [S(""), S("I")], [S("IV"), S("IIII")], [S("XLIX"), S("LI")], [S("iv"), S("I")]])
def roman_add(a, b):
    x, y = _rv(a), _rv(b)
    if x == 0 or y == 0 or x + y > 3999:
        return []
    return S(roman(x + y))


# ---------------------------------------------------------------- 3 RPN
def _gen_rpn(r):
    if r.random() < 0.6:
        def build(d):
            if d <= 0 or r.random() < 0.35:
                return [r.choice([str(r.randint(-9, 9)), str(r.randint(-1000, 1000)), "0", "-0", "007", "9223372036854775807", "-9223372036854775808", "3037000500", "-3037000500"])]
            return build(d - 1) + build(d - 1) + [r.choice(["+", "-", "*", "/", "%"])]
        return [S(" ".join(build(r.randint(0, 4))))]
    def num():
        c = r.random()
        if c < 0.6:
            return str(r.randint(-9, 9))
        if c < 0.8:
            return str(r.randint(-1000, 1000))
        return r.choice(["9223372036854775807", "9223372036854775808", "-9223372036854775808", "-9223372036854775809", "4611686018427387904", "-0", "00", "-", "+3", "3-", "1a"])
    toks = []
    depth = 0
    for _ in range(r.randint(0, 9)):
        if depth >= 2 and r.random() < 0.5:
            toks.append(r.choice(["+", "-", "*", "/", "%"])); depth -= 1
        elif r.random() < 0.08:
            toks.append(r.choice(["+", "-", "*", "/", "%", "x", "//", ""]))
        else:
            toks.append(num()); depth += 1
    sep = " " if r.random() < 0.85 else r.choice(["  ", "\t", ","])
    return [S(sep.join(toks))]

@task("y03", [("s", "[int]")], "[int]", """
Evaluate an expression in reverse Polish notation. `s` (ASCII codes) is a
list of tokens separated by single spaces (code 32); no leading or trailing
space. A token is either an integer literal (an optional '-' followed by one
or more digits, leading zeros allowed) or one of the operators + - * / %.
Process tokens left to right with a stack: a literal is pushed; an operator
pops b (top) then a, and pushes a op b. When everything is processed the
stack must hold exactly one value, which is the result.
Return [0, value] on success or [code, 0] on error. Errors (the first error
met while processing left to right stops everything, and its code is returned):
- 1: a token that is not a literal or operator (including an empty token from
  doubled, leading or trailing spaces, or an empty string overall), an
  operator with fewer than two values on the stack, or, at the end, a stack
  holding other than exactly one value;
- 2: division or remainder by zero;
- 3: a literal, or the result of an operation, outside -2^63..2^63-1.
/ rounds down (toward negative infinity); a % b = a - b * (a / b).
Values: length 0 to 120; codes 0..127.
""", _gen_rpn, [[S("")], [S("1")], [S("1 2 +")], [S("1 +")], [S("1 0 / x")], [S("x 1 0 /")], [S("1 2")], [S("7 -2 /")], [S("7 -2 %")], [S("-9223372036854775808")], [S("9223372036854775808")], [S("-9223372036854775808 -1 /")], [S("-")], [S("1  2 +")], [S("-0")], [S(" 1")]])
def rpn(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return [1, 0]
    toks = t.split(" ")
    st = []
    for tok in toks:
        if re.fullmatch(r"-?[0-9]+", tok):
            v = int(tok)
            if not (I64_MIN <= v <= I64_MAX):
                return [3, 0]
            st.append(v)
        elif tok in ("+", "-", "*", "/", "%"):
            if len(st) < 2:
                return [1, 0]
            b = st.pop(); a = st.pop()
            if tok in "/%" and b == 0:
                return [2, 0]
            v = {"+": a + b, "-": a - b, "*": a * b, "/": a // b if b else 0, "%": a % b if b else 0}[tok]
            if not (I64_MIN <= v <= I64_MAX):
                return [3, 0]
            st.append(v)
        else:
            return [1, 0]
    if len(st) != 1:
        return [1, 0]
    return [0, st[0]]


# ---------------------------------------------------------------- 4 ipv6
def _gen_v6(r):
    if r.random() < 0.45:
        g = [format(r.choice([0, 0, 1, 0xFFFF, r.randint(0, 0xFFFF)]), r.choice(["x", "X", "04x"])) for _ in range(8)]
        if r.random() < 0.6:
            i = r.randint(0, 7); j = r.randint(i + 1, 8)
            return [S(":".join(g[:i]) + "::" + ":".join(g[j:]))]
        return [S(":".join(g))]
    def grp():
        c = r.random()
        if c < 0.7:
            return format(r.randint(0, 0xFFFF), r.choice(["x", "X", "04x"]))
        return r.choice(["0", "00000", "g", "", "12345", "fFfF", "-1", " 1"])
    c = r.random()
    if c < 0.5:
        gs = [grp() for _ in range(r.choice([8, 8, 7, 9]))]
        s = ":".join(gs)
    else:
        n1, n2 = r.randint(0, 7), r.randint(0, 7)
        s = ":".join(grp() for _ in range(n1)) + "::" + ":".join(grp() for _ in range(n2))
    if r.random() < 0.1:
        s = r.choice([":", "::", ":::", "1:::2", "::1::", "1::2::3", ":1:2:3:4:5:6:7", "1:2:3:4:5:6:7:", "::ffff:1.2.3.4", "1:2:3:4:5:6:7::", "::1:2:3:4:5:6:7", "1:2:3:4:5:6:7:8::"])
    return [S(s)]

@task("y04", [("s", "[int]")], "[int]", """
Parse an IPv6 address. `s` is ASCII codes. If valid, return its eight 16-bit
groups as an array of 8 numbers; otherwise return [-1].
Format: groups of 1 to 4 hexadecimal digits (0-9, a-f, A-F) separated by ':'.
Either there are exactly 8 groups, or the text contains exactly one "::",
which stands for one or more groups of zeros, filling the address up to 8
groups (so "::" is all zeros, "::1" ends in 1, "1::" starts with 1, and
"1:2:3:4:5:6:7::" is valid with a final zero group). At most one "::" may
appear. Nothing else is allowed: no spaces, no ":" at either end except as
part of "::", no ":::" , no embedded dotted IPv4 notation, no zone suffix,
and no group longer than 4 digits.
Values: length 0 to 60; codes 0..127.
""", _gen_v6, [[S("")], [S("::")], [S("::1")], [S("1::")], [S("1:2:3:4:5:6:7:8")], [S("1:2:3:4:5:6:7::")], [S("::2:3:4:5:6:7:8")], [S("1:2:3:4:5:6:7:8::")], [S(":::")], [S("1::2::3")], [S("::ffff:1.2.3.4")], [S("12345::")], [S("FfFf::")], [S(":1:2:3:4:5:6:7")], [S("1:2:3:4:5:6:7")]])
def ipv6(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return [-1]
    if not re.fullmatch(r"[0-9A-Fa-f:]*", t) or t.count("::") > 1 or ":::" in t:
        return [-1]
    if "::" in t:
        left, right = t.split("::")
        lg = left.split(":") if left else []
        rg = right.split(":") if right else []
        if len(lg) + len(rg) > 7:
            return [-1]
        groups = lg + ["0"] * (8 - len(lg) - len(rg)) + rg
    else:
        groups = t.split(":")
        if len(groups) != 8:
            return [-1]
    if any(not (1 <= len(g) <= 4) for g in groups):
        return [-1]
    return [int(g, 16) for g in groups]


# ---------------------------------------------------------------- 5 base32
_B32 = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"

def _gen_b32(r):
    data = bytes(r.randint(0, 255) for _ in range(r.randint(0, 9)))
    s = base64.b32encode(data).decode()
    c = r.random()
    if c < 0.5:
        return [S(s)]
    if c < 0.65 and s:
        i = r.randrange(len(s))
        s = s[:i] + r.choice("A=7a18 ") + s[i + 1:]
    elif c < 0.8 and s.endswith("="):
        k = s.rstrip("=")
        k = k[:-1] + _B32[(_B32.index(k[-1]) + r.randint(1, 3)) % 32]
        s = k + "=" * (len(s) - len(k))
    elif c < 0.9:
        s = s.rstrip("=") if r.random() < 0.5 else s + "========"
    else:
        s = r.choice(["========", "A=======", "AA======", "AB======", "AAA=====", "AAAA====", "AAAB====", "AAAAA===", "AAAAAA==", "AAAAAAA=", "AAAAAAB=", "MY======", "MZ======", "MZXQ====", "MZXW6==="])
    return [S(s)]

@task("y05", [("s", "[int]")], "[int]", """
Decode standard Base32 (RFC 4648 alphabet: A-Z are values 0-25, 2-7 are values
26-31; uppercase only). `s` is ASCII codes. Return the decoded bytes, or [-1]
if `s` is not valid.
Valid means: the length is a multiple of 8 (empty decodes to []); each group
of 8 characters encodes 5 bytes (40 bits, first character highest), except
that the last group may encode fewer bytes and then ends in padding '=': 1
byte uses 2 characters + "======", 2 bytes 4 characters + "====", 3 bytes 5
characters + "===", 4 bytes 7 characters + "=". No other amount of padding
is allowed, '=' appears nowhere else, and the unused low bits of the last
non-padding character must be 0 (so "MY======" is valid and "MZ======" is not).
No other characters are allowed.
Values: length 0 to 40; codes 0..127.
""", _gen_b32, [[S("")], [S("MY======")], [S("MZ======")], [S("MZXQ====")], [S("MZXW6===")], [S("MZXW6YQ=")], [S("MZXW6YTB")], [S("A=======")], [S("AAA=====")], [S("AAAAAA==")], [S("mzxw6ytb")]])
def b32(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return [-1]
    if len(t) % 8 or not re.fullmatch(r"[A-Z2-7]*=*", t):
        return [-1]
    try:
        d = base64.b32decode(t)
    except Exception:
        return [-1]
    if base64.b32encode(d).decode() != t:
        return [-1]
    return list(d)


# ---------------------------------------------------------------- 6 icbrt
def _icbrt(n):
    if n < 0:
        # floor of cube root of negative number
        r = -_icbrt_pos(-n)
        if r ** 3 > n:
            r -= 1
        return r
    return _icbrt_pos(n)

def _icbrt_pos(n):
    lo, hi = 0, 2097152 + 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if mid ** 3 <= n:
            lo = mid
        else:
            hi = mid - 1
    return lo

@task("y06", [("n", "int")], "int", """
Return the floor of the cube root of n: the largest integer r with r*r*r <= n.
n may be negative (the floor cube root of -9 is -3, since (-3)^3 = -27 <= -9
< -8 = (-2)^3; of -8 it is -2).
Values: n is any signed 64-bit integer.
""", lambda r: [r.choice([ival(r, I64_MIN, I64_MAX), (lambda k: max(I64_MIN, min(I64_MAX, k ** 3 + r.choice([-1, 0, 1]))))(r.randint(-2097152, 2097151))])],
    [[0], [1], [-1], [7], [8], [-8], [-9], [I64_MAX], [I64_MIN], [2097151 ** 3], [2097151 ** 3 - 1], [-(2097152 ** 3)], [-(2097152 ** 3) + 1], [-(2097151 ** 3) - 1]])
def icbrt(n):
    return _icbrt(n)


# ---------------------------------------------------------------- 7 permutation rank
def _gen_prank(r):
    n = r.choice([0, 1, 2, 3, 5, 20, r.randint(0, 20)])
    p = list(range(1, n + 1)); r.shuffle(p)
    c = r.random()
    if c < 0.7 or n == 0:
        return [p]
    p = list(p)
    op = r.random()
    if op < 0.3:
        p[r.randrange(n)] = r.choice([0, n + 1, -1, p[0]])
    elif op < 0.6 and n < 20:
        p.append(n + 1 if r.random() < 0.5 else 1)
    else:
        p.pop()
    return [p]

@task("y07", [("p", "[int]")], "int", """
If `p` is a permutation of 1..n where n = len(p) (each number 1..n appears
exactly once), return its rank in lexicographic order counting from 0: for
n = 3 the order is [1,2,3], [1,3,2], [2,1,3], [2,3,1], [3,1,2], [3,2,1], so
[2,3,1] has rank 3. The empty array is the only permutation of 0 numbers and
has rank 0. If `p` is not such a permutation, return -1.
Values: length 0 to 20; elements between -1 and 21.
""", _gen_prank, [[[]], [[1]], [[2]], [[2, 3, 1]], [[3, 2, 1]], [list(range(20, 0, -1))], [[1, 1]], [[0, 1]], [[1, 2, 4]]])
def perm_rank(p):
    n = len(p)
    if sorted(p) != list(range(1, n + 1)):
        return -1
    rank = 0
    for i in range(n):
        smaller = sum(1 for j in range(i + 1, n) if p[j] < p[i])
        rank += smaller * math.factorial(n - 1 - i)
    return rank


# ---------------------------------------------------------------- 8 palindromes in range
def _pal_upto(N):
    """count palindromes in [0, N]"""
    if N < 0:
        return 0
    s = str(N)
    L = len(s)
    total = 1  # 0
    for l in range(1, L):  # all palindromes with fewer digits (positive)
        total += 9 * 10 ** ((l - 1) // 2)
    if L == 1:
        return N + 1
    h = (L + 1) // 2
    first = int(s[:h])
    total += first - 10 ** (h - 1)  # halves below
    cand = s[:h] + (s[:h][::-1] if L % 2 == 0 else s[:h - 1][::-1])
    if int(cand) <= N:
        total += 1
    return total

@task("y08", [("lo", "int"), ("hi", "int")], "int", """
Return how many integers x with lo <= x <= hi are decimal palindromes: their
decimal digits (with no leading zeros; 0 is written "0") read the same
forwards and backwards. Examples: 0, 7, 11, 121, 1001 are palindromes; 10 and
120 are not.
Values: 0 <= lo <= hi <= 10^18. Ranges can be huge, so checking every x one
by one is far too slow.
""", lambda r: (lambda a, b: [min(a, b), max(a, b)])(*(r.choice([(r.randint(0, 2000), r.randint(0, 2000)), (ival(r, 0, 10**18), ival(r, 0, 10**18)), (10 ** r.randint(0, 18) + r.randint(-3, 3), 10 ** r.randint(0, 18) + r.randint(-3, 3))]))),
    [[0, 0], [0, 9], [10, 10], [11, 11], [0, 10**18], [10**18, 10**18], [999999999999999999, 10**18], [100, 200], [1, 1]],
    brute=lambda lo, hi: sum(1 for x in range(max(0, lo), hi + 1) if str(x) == str(x)[::-1]) if hi - lo <= 5000 and lo >= 0 else palindrome_count(lo, hi))
def palindrome_count(lo, hi):
    lo2, hi2 = max(lo, 0), hi
    return _pal_upto(hi2) - _pal_upto(lo2 - 1)


# ---------------------------------------------------------------- 9 days between
def _gen_db(r):
    if r.random() < 0.7:
        def vd():
            y = r.choice([1, 4, 100, 400, 1900, 2000, 2023, 2024, 9999, r.randint(1, 9999)])
            m = r.randint(1, 12)
            return [y, m, r.choice([1, _dim(y, m), r.randint(1, _dim(y, m))])]
        return vd() + vd()
    def date():
        y = r.choice([1, 4, 100, 400, 1900, 2000, 2023, 2024, 9999, r.randint(1, 9999)])
        m = r.choice([r.randint(1, 12)] * 4 + [0, 13, -1])
        d = r.choice([1, 28, 29, 30, 31, r.randint(1, 31), 0, 32])
        if r.random() < 0.8 and 1 <= m <= 12:
            d = max(1, min(d, _dim(y, m)))
        return [y, m, d]
    return date() + date()

@task("y09", [("y1", "int"), ("m1", "int"), ("d1", "int"), ("y2", "int"), ("m2", "int"), ("d2", "int")], "[int]", """
Return [0, n] where n is the number of days from date 1 (y1, m1, d1) to date 2
(y2, m2, d2): positive if date 2 is later, negative if earlier, 0 if the same
day. If either date does not exist, return [1, 0].
A date exists if 1 <= y <= 9999, 1 <= m <= 12 and 1 <= d <= the number of
days in that month, using the Gregorian leap-year rule (divisible by 4, except
years divisible by 100 unless also divisible by 400) for all years.
Values: years between 1 and 9999; months between -1 and 13; days between 0 and 32.
""", _gen_db, [[1, 1, 1, 9999, 12, 31], [9999, 12, 31, 1, 1, 1], [2024, 2, 29, 2024, 3, 1], [2023, 2, 29, 2023, 3, 1], [1900, 2, 29, 1900, 3, 1], [2000, 2, 29, 2000, 3, 1], [2023, 1, 1, 2023, 1, 1], [2023, 0, 1, 2023, 1, 1], [2023, 4, 31, 2023, 5, 1]])
def days_between(y1, m1, d1, y2, m2, d2):
    try:
        a = datetime.date(y1, m1, d1); b = datetime.date(y2, m2, d2)
    except Exception:
        return [1, 0]
    return [0, b.toordinal() - a.toordinal()]


# ---------------------------------------------------------------- 10 semver
_SV = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
                 r"(?:-((?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*)(?:\.(?:0|[1-9][0-9]*|[0-9]*[A-Za-z-][0-9A-Za-z-]*))*))?"
                 r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?$")

def _svkey(t):
    m = _SV.match(t)
    if not m:
        return None
    core = tuple(int(m.group(i)) for i in (1, 2, 3))
    pre = m.group(4)
    return core, (pre.split(".") if pre is not None else None)

def _svcmp(x, y):
    if x[0] != y[0]:
        return -1 if x[0] < y[0] else 1
    a, b = x[1], y[1]
    if a is None and b is None:
        return 0
    if a is None:
        return 1
    if b is None:
        return -1
    for p, q in zip(a, b):
        pn, qn = p.isdigit(), q.isdigit()
        if pn and qn:
            if int(p) != int(q):
                return -1 if int(p) < int(q) else 1
        elif pn != qn:
            return -1 if pn else 1
        elif p != q:
            return -1 if p < q else 1
    return (len(a) > len(b)) - (len(a) < len(b))

def _gen_sv(r):
    def num():
        return r.choice(["0", "1", "2", "10", "18446744073709551616", "9" * 25, str(r.randint(0, 20)), str(r.randint(0, 3)), "1", "01" if r.random() < 0.2 else "1"])
    def ident():
        return r.choice(["alpha", "beta", "rc", "1", "2", "11", "0", "x-y", "-", "a1", "1a", "A", "Z", "alpha1", str(r.randint(0, 30)), "beta", "rc", "1", "2"] + (["", "01"] if r.random() < 0.2 else []))
    def ver():
        s = f"{num()}.{num()}.{num()}"
        if r.random() < 0.5:
            s += "-" + ".".join(ident() for _ in range(r.randint(1, 3)))
        if r.random() < 0.3:
            s += "+" + ".".join(r.choice(["build", "001", "x", "", "sha.5114f85"]) for _ in range(r.randint(1, 2)))
        if r.random() < 0.05:
            s = r.choice(["1.0", "1.0.0.0", "v1.0.0", "1.0.0-", "1.0.0+", " 1.0.0", "1..0", ""])
        return s
    a = ver()
    c = r.random()
    if c < 0.1:
        b = a
    elif c < 0.5:
        # share the core, differ in pre-release / build
        core = a.split("-")[0].split("+")[0]
        b = core + r.choice(["", "-alpha", "-alpha.1", "-alpha.beta", "-beta.2", "-beta.11", "-rc.1", "-1", "-1.a", "-a.1", "+b", "-alpha+b", "-alpha.1.1", "-0", "-A", "-a"])
    else:
        b = ver()
    return [S(a), S(b)]

@task("y10", [("a", "[int]"), ("b", "[int]")], "int", """
Compare two Semantic Versioning 2.0.0 strings (ASCII codes) by precedence.
Return -1 if a has lower precedence, 0 if equal precedence, 1 if higher, or 2
if either string is not a valid version.
Format: MAJOR.MINOR.PATCH, then optionally '-' and a pre-release, then
optionally '+' and build metadata.
- MAJOR, MINOR, PATCH: digits, no leading zeros unless exactly "0"; any length.
- Pre-release: one or more identifiers separated by '.'; each identifier is
  non-empty and uses only 0-9, A-Z, a-z and '-'; an identifier made only of
  digits is numeric and must not have leading zeros (unless exactly "0").
- Build metadata: one or more non-empty identifiers of 0-9, A-Z, a-z, '-'
  separated by '.' (leading zeros allowed). It is ignored for precedence.
Precedence: compare MAJOR, MINOR, PATCH numerically in that order. If equal,
a version with a pre-release is lower than one without. Two pre-releases are
compared identifier by identifier from the left: numeric identifiers compare
numerically, others compare by ASCII code order, a numeric identifier is lower
than a non-numeric one, and if all compared identifiers are equal the one with
fewer identifiers is lower.
Example order: 1.0.0-alpha < 1.0.0-alpha.1 < 1.0.0-alpha.beta < 1.0.0-beta
< 1.0.0-beta.2 < 1.0.0-beta.11 < 1.0.0-rc.1 < 1.0.0.
Values: each length 0 to 80; codes 0..127.
""", _gen_sv, [[S("1.0.0-alpha"), S("1.0.0-alpha.1")], [S("1.0.0-alpha.1"), S("1.0.0-alpha.beta")], [S("1.0.0-beta.2"), S("1.0.0-beta.11")], [S("1.0.0-rc.1"), S("1.0.0")],
               [S("1.0.0+build"), S("1.0.0")], [S("01.0.0"), S("1.0.0")], [S("1.0.0-01"), S("1.0.0")], [S("1.0.0-"), S("1.0.0")], [S("18446744073709551616.0.0"), S("18446744073709551615.0.0")], [S("1.0.0-A"), S("1.0.0-a")], [S("1.0.0-1a"), S("1.0.0-1")], [S("1.0.0+001"), S("1.0.0+002")]])
def semver_compare(a, b):
    try:
        x = _svkey(bytes(a).decode("ascii")); y = _svkey(bytes(b).decode("ascii"))
    except Exception:
        return 2
    if x is None or y is None:
        return 2
    return _svcmp(x, y)


# ---------------------------------------------------------------- 11 tennis set
def _gen_tennis(r):
    bias = r.choice([0.5, 0.5, 0.3, 0.7, 0.55])
    n = r.choice([r.randint(0, 30), r.randint(20, 200), 200])
    return [[1 if r.random() < bias else 2 for _ in range(n)]]

@task("y11", [("points", "[int]")], "[int]", """
Score one set of tennis. `points` lists who won each point in order (1 =
player A, 2 = player B). Return [games_A, games_B, winner] where winner is
1 or 2 once the set is over, or 0 if it is not over yet (then the games are
those completed so far; a game in progress is not counted). Points after the
set is over are ignored.
- A normal game is won by the first player to have at least 4 points and at
  least 2 more points than the opponent (this covers deuce and advantage).
- The set is won by the first player to reach 6 games with at least a
  2-game lead, or to win 7 games when the score was 6-5 or 5-6 before (so 7-5).
- At 6-6 a tie-break game is played: it is won by the first player to have at
  least 7 points and at least 2 more than the opponent; that player wins the
  set 7-6.
Values: length 0 to 200; every element is 1 or 2.
""", _gen_tennis, [[[]], [[1] * 4], [[1] * 24], [[1] * 23], [[1] * 30], [[1, 2] * 4 + [1, 1]], [[1] * 20 + [2] * 24 + [1] * 4 + [2] * 4], [([1] * 4 + [2] * 4) * 6 + [1] * 7], [([1] * 4 + [2] * 4) * 6 + [1, 2] * 6 + [1, 1]]])
def tennis_set(points):
    ga = gb = 0
    pa = pb = 0
    for p in points:
        tb = ga == 6 and gb == 6
        if p == 1:
            pa += 1
        else:
            pb += 1
        need = 7 if tb else 4
        won = 0
        if pa >= need and pa - pb >= 2:
            won = 1
        elif pb >= need and pb - pa >= 2:
            won = 2
        if won:
            pa = pb = 0
            if won == 1:
                ga += 1
            else:
                gb += 1
            if tb:
                return [ga, gb, won]
            if (ga >= 6 and ga - gb >= 2) or ga == 7:
                return [ga, gb, 1]
            if (gb >= 6 and gb - ga >= 2) or gb == 7:
                return [ga, gb, 2]
    return [ga, gb, 0]


# ---------------------------------------------------------------- 12 min max partition
def _part_brute(a, k):
    import itertools
    n = len(a)
    best = None
    for cuts in itertools.combinations(range(1, n), k - 1):
        b = [0] + list(cuts) + [n]
        m = max(sum(a[b[i]:b[i + 1]]) for i in range(k))
        best = m if best is None else min(best, m)
    return best

@task("y12", [("a", "[int]"), ("k", "int")], "int", """
Split `a` into exactly k contiguous, non-empty parts (every element in exactly
one part, order kept). Return the smallest possible value of the largest part
sum.
Values: 1 <= k <= len(a) <= 60; elements between 0 and 10^12.
""", lambda r: (lambda a: [a, r.choice([1, len(a), r.randint(1, len(a))])])(arr(r, r.choice([5, 12, 60]), 0, r.choice([5, 10**12]), nmin=1)),
    [[[5], 1], [[1, 2, 3], 3], [[1, 2, 3], 1], [[0, 0, 0], 2], [[7, 2, 5, 10, 8], 2], [[10**12] * 60, 7], [[1, 4, 4], 3]],
    brute=lambda a, k: _part_brute(a, k) if len(a) <= 12 else min_max_partition(a, k))
def min_max_partition(a, k):
    n = len(a)
    pre = [0]
    for x in a:
        pre.append(pre[-1] + x)
    INF = float("inf")
    dp = [[INF] * (n + 1) for _ in range(k + 1)]
    dp[0][0] = 0
    for j in range(1, k + 1):
        for i in range(1, n + 1):
            for t in range(j - 1, i):
                v = max(dp[j - 1][t], pre[i] - pre[t])
                if v < dp[j][i]:
                    dp[j][i] = v
    return int(dp[k][n])


# ---------------------------------------------------------------- 13 rle encode
def _gen_rlee(r):
    c = r.random()
    if c < 0.8:
        s = []
        for _ in range(r.randint(0, 6)):
            ch = r.choice([r.randint(33, 47), r.randint(58, 126), 65, 66])
            s += [ch] * r.choice([1, 1, 2, 3, 9, 10, 11, 100, r.randint(1, 30)])
        return [s]
    s = [r.choice([65, 66, 48, 57, 32, 127, 0, 49]) for _ in range(r.randint(1, 8))]
    return [s]

@task("y13", [("s", "[int]")], "[int]", """
Run-length encode a string. `s` is ASCII codes; every code must be a printable
non-digit (33..126, excluding '0'..'9' = 48..57), otherwise return [-1].
Split `s` into maximal runs of equal characters. A run of length 1 is written
as just the character; a longer run as its length in decimal (no leading
zeros) followed by the character. Return the encoded string as ASCII codes.
The empty string encodes to [].
Example: "aaabccdddd" becomes "3ab2c4d".
Values: length 0 to 400; codes 0..127.
""", _gen_rlee, [[[]], [S("a")], [S("aaabccdddd")], [S("a" * 10)], [S("ab")], [S("a1")], [S(" ")], [[127]], [S("a" * 100 + "b")]])
def rle_encode(s):
    if any(not (33 <= c <= 126) or 48 <= c <= 57 for c in s):
        return [-1]
    out, i, n = [], 0, len(s)
    while i < n:
        j = i
        while j < n and s[j] == s[i]:
            j += 1
        if j - i > 1:
            out += S(str(j - i))
        out.append(s[i])
        i = j
    return out


# ---------------------------------------------------------------- 14 LFU
def _gen_lfu(r):
    cap = r.choice([0, 1, 2, 3, r.randint(1, 5)])
    ops = []
    keys = [r.randint(0, 10**9) for _ in range(2)] + [0, 1, 2, 3]
    for _ in range(r.randint(0, 30)):
        o = r.choice([1, 1, 2, 2, 3])
        ops += [o, r.choice(keys), r.randint(-5, 100)]
    return [cap, ops]

@task("y14", [("cap", "int"), ("ops", "[int]")], "[int]", """
Simulate a least-frequently-used (LFU) cache holding at most `cap` keys.
`ops` is a flat array of triples [op, key, value, ...]:
- op 1 = get(key): output the stored value, or -1 if absent. A successful get
  adds 1 to the key's use count and makes it the most recently used.
- op 2 = put(key, value): if key is present, replace its value, add 1 to its
  use count and make it the most recently used. If absent: when cap is 0 do
  nothing; otherwise, if the cache already holds cap keys, first remove the
  key with the smallest use count, breaking ties by removing the least
  recently used of those; then insert key with use count 1 as the most
  recently used.
- any other op: ignored.
Return the outputs of all gets, in order.
Values: 0 <= cap <= 10; ops length a multiple of 3, up to 90; keys 0..10^9;
values -5..100.
""", _gen_lfu, [[0, [2, 1, 1, 1, 1, 0]], [2, [2, 1, 1, 2, 2, 2, 1, 1, 0, 2, 3, 3, 1, 2, 0, 1, 3, 0, 2, 4, 4, 1, 1, 0, 1, 3, 0, 1, 4, 0]], [1, [2, 1, 1, 2, 1, 2, 1, 1, 0]], [2, [2, 1, 1, 2, 2, 2, 2, 1, 5, 2, 3, 3, 1, 1, 0, 1, 2, 0]]])
def lfu(cap, ops):
    store, cnt, last = {}, {}, {}
    clock = 0
    out = []
    for i in range(0, len(ops), 3):
        o, k, v = ops[i], ops[i + 1], ops[i + 2]
        if o == 1:
            if k in store:
                clock += 1; cnt[k] += 1; last[k] = clock
                out.append(store[k])
            else:
                out.append(-1)
        elif o == 2:
            if k in store:
                clock += 1; store[k] = v; cnt[k] += 1; last[k] = clock
            elif cap > 0:
                if len(store) >= cap:
                    victim = min(store, key=lambda x: (cnt[x], last[x]))
                    del store[victim], cnt[victim], last[victim]
                clock += 1
                store[k] = v; cnt[k] = 1; last[k] = clock
    return out


# ---------------------------------------------------------------- 15 booking
def _gen_book(r):
    cap = r.choice([0, 1, 1, 2, 3])
    req = []
    for _ in range(r.randint(0, 15)):
        if r.random() < 0.8:
            s = r.randint(0, 12); e = s + r.randint(-1, 6)
        else:
            s, e = ival(r, -10**18, 10**18), ival(r, -10**18, 10**18)
        req += [s, e]
    return [req, cap]

@task("y15", [("req", "[int]"), ("cap", "int")], "[int]", """
Process room booking requests in order. `req` is a flat array [s0, e0, s1,
e1, ...]; request i asks for the half-open time range [s_i, e_i). Accept
request i if, at every time point in [s_i, e_i), fewer than `cap` already
accepted bookings contain that point; otherwise reject it. A request with
s_i >= e_i is empty: it is always accepted (it uses no time). Return the
indices (0-based) of the accepted requests, in increasing order.
Values: req has even length 0 to 40; values between -10^18 and 10^18;
0 <= cap <= 5.
""", _gen_book, [[[], 1], [[0, 5], 0], [[0, 5, 5, 10], 1], [[0, 5, 4, 10], 1], [[0, 5, 4, 10, 1, 2], 2], [[3, 3], 0], [[0, 10, 0, 1, 1, 2, 9, 10], 2]])
def bookings(req, cap):
    acc, out = [], []
    for i in range(0, len(req), 2):
        s, e = req[i], req[i + 1]
        if s >= e:
            out.append(i // 2); continue
        # max overlap of accepted within [s, e): check at s and at every accepted start inside
        pts = [s] + [a for a, b in acc if s < a < e]
        ok = all(sum(1 for a, b in acc if a <= p < b) < cap for p in pts)
        if ok:
            acc.append((s, e)); out.append(i // 2)
    return out


# ---------------------------------------------------------------- 16 nth weekday
def _gen_nwd(r):
    if r.random() < 0.7:
        return [r.choice([1, 2000, 2023, 2024, 2100, 9999, r.randint(1, 9999)]), r.randint(1, 12), r.choice([1, 2, 3, 4, 5, -1, -2, -4, -5, r.randint(1, 4)]), r.randint(0, 6)]
    y = r.choice([1, 2000, 2023, 2024, 2100, 9999, r.randint(1, 9999)])
    return [y, r.choice([r.randint(1, 12)] * 5 + [0, 13]), r.choice([1, 2, 3, 4, 5, -1, -2, -5, 0, 6, -6, r.randint(-6, 6)]), r.choice([r.randint(0, 6)] * 6 + [7, -1])]

@task("y16", [("y", "int"), ("m", "int"), ("n", "int"), ("wd", "int")], "int", """
Return the day of the month of the n-th given weekday in month m of year y
(Gregorian calendar, leap rule: divisible by 4, except years divisible by 100
unless also divisible by 400; January 1 of year 1 was a Monday). `wd` is the
weekday, 0 = Monday ... 6 = Sunday. n = 1..5 counts from the start of the
month (n = 1 is the first such weekday); n = -1..-5 counts from the end (n =
-1 is the last such weekday). Return 0 if that day does not exist (for
example a fifth Monday in a month with four) or if m, n or wd is out of range
(m outside 1..12, n = 0 or |n| > 5, wd outside 0..6).
Values: 1 <= y <= 9999; m between 0 and 13; n between -6 and 6; wd between -1 and 7.
""", _gen_nwd, [[2024, 2, 5, 3], [2024, 2, -1, 3], [2023, 2, 5, 0], [2023, 1, 0, 0], [2023, 1, 1, 7], [2023, 13, 1, 1], [1, 1, 1, 0], [9999, 12, -1, 6], [2024, 12, 6, 0]])
def nth_weekday(y, m, n, wd):
    if not (1 <= m <= 12) or n == 0 or abs(n) > 5 or not (0 <= wd <= 6):
        return 0
    days = [d for d in range(1, _dim(y, m) + 1) if datetime.date(y, m, d).weekday() == wd]
    if n > 0:
        return days[n - 1] if n <= len(days) else 0
    return days[n] if -n <= len(days) else 0
