"""Hard dev set: medium tasks with many interacting rules."""
from common import *
import math, datetime, base64, re, itertools

TASKS = []


def task(id, params, ret, spec, gen, edges, brute=None):
    def deco(f):
        TASKS.append(dict(id=id, name=f.__name__, params=params, ret=ret, spec=spec.strip(),
                          ref=f, gen=gen, edges=edges, brute=brute))
        return f
    return deco


def S(s):
    return codes(s)


# ---------------------------------------------------------------- 1 utf8
def _enc(cp):
    return list(chr(cp).encode("utf-8", "surrogatepass"))

def _gen_utf8(r):
    if r.random() < 0.5:
        pool = [0, 0x7F, 0x80, 0x7FF, 0x800, 0xFFFF, 0x10000, 0x10FFFF, 0xD7FF, 0xE000]
        out = []
        for _ in range(r.randint(0, 8)):
            cp = r.choice(pool) if r.random() < 0.4 else r.choice([r.randint(0, 0x7F), r.randint(0x80, 0x7FF), r.randint(0x800, 0xD7FF), r.randint(0xE000, 0xFFFF), r.randint(0x10000, 0x10FFFF)])
            out += _enc(cp)
        return [out]
    cps = [0, 0x7F, 0x80, 0x7FF, 0x800, 0xFFFF, 0x10000, 0x10FFFF, 0xD7FF, 0xE000, 0x41, 0xE9, 0x20AC, 0x1F600]
    out = []
    for _ in range(r.randint(0, 6)):
        c = r.random()
        if c < 0.6:
            cp = r.choice(cps) if r.random() < 0.5 else r.choice([r.randint(0, 0x7F), r.randint(0x80, 0x7FF), r.randint(0x800, 0xFFFF), r.randint(0x10000, 0x10FFFF)])
            out += _enc(cp)
        elif c < 0.7:
            out += _enc(r.randint(0xD800, 0xDFFF))  # surrogate, invalid
        elif c < 0.8:  # overlong
            out += r.choice([[0xC0, 0x80], [0xC1, 0xBF], [0xE0, 0x80, 0x80], [0xE0, 0x9F, 0xBF], [0xF0, 0x80, 0x80, 0x80], [0xF0, 0x8F, 0xBF, 0xBF]])
        elif c < 0.9:
            out += [r.choice([0x80, 0xBF, 0xF5, 0xFF, 0xF8, 0xFE, 0xF4])] + [r.randint(0x80, 0xBF) for _ in range(r.randint(0, 3))]
        else:
            out += [0xF4, r.choice([0x8F, 0x90]), 0x80, 0x80]
    if out and r.random() < 0.15:
        out = out[:-1]
    return [out]

@task("x01", [("b", "[int]")], "int", """
`b` is a sequence of bytes (each 0..255). If it is valid UTF-8, return the
number of Unicode code points it encodes; otherwise return -1.
Valid UTF-8 means the bytes split exactly into encoded code points where:
- a code point U+0000..U+007F is one byte 0xxxxxxx;
- U+0080..U+07FF is two bytes 110xxxxx 10xxxxxx;
- U+0800..U+FFFF is three bytes 1110xxxx 10xxxxxx 10xxxxxx;
- U+10000..U+10FFFF is four bytes 11110xxx 10xxxxxx 10xxxxxx 10xxxxxx;
- each code point must use the shortest of these forms (so, for example,
  0xC0 0x80 is invalid), code points above U+10FFFF are invalid, and the
  surrogate code points U+D800..U+DFFF are invalid;
- a sequence cut off at the end of the input is invalid.
The empty input is valid and holds 0 code points.
Values: length 0 to 40.
""", _gen_utf8, [[[]], [[0]], [[0xC0, 0x80]], [[0xED, 0xA0, 0x80]], [[0xED, 0x9F, 0xBF]], [[0xF4, 0x90, 0x80, 0x80]], [[0xF4, 0x8F, 0xBF, 0xBF]],
                 [[0xE0, 0xA0, 0x80]], [[0xE0, 0x9F, 0xBF]], [[0xF0, 0x90, 0x80, 0x80]], [[0xC2]], [[0x80]], [[0xFF]], [[0xC2, 0x80, 0x41]], [[0xF0, 0x9F, 0x98]]])
def utf8_count(b):
    try:
        return len(bytes(b).decode("utf-8", "strict"))
    except UnicodeDecodeError:
        return -1


# ---------------------------------------------------------------- 2 roman
_TH = ["", "M", "MM", "MMM"]
_HU = ["", "C", "CC", "CCC", "CD", "D", "DC", "DCC", "DCCC", "CM"]
_TE = ["", "X", "XX", "XXX", "XL", "L", "LX", "LXX", "LXXX", "XC"]
_ON = ["", "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]

def roman(v):
    return _TH[v // 1000] + _HU[v // 100 % 10] + _TE[v // 10 % 10] + _ON[v % 10]

def _gen_roman(r):
    c = r.random()
    if c < 0.4:
        return [S(roman(r.randint(1, 3999)))]
    if c < 0.7:
        s = roman(r.randint(1, 3999))
        i = r.randrange(len(s) + 1)
        op = r.random()
        if op < 0.33:
            s = s[:i] + r.choice("IVXLCDM") + s[i:]
        elif op < 0.66 and s:
            s = s[:i] + s[i + 1:]
        else:
            s = s[::-1] if r.random() < 0.5 else s.lower()
        return [S(s)]
    bad = ["IIII", "VV", "IL", "IC", "XM", "VX", "IIV", "MMMM", "CMM", "XCX", "IXI", "LL", "DD", "CDC", "IVI", "MCMXCIV", "MMMCMXCIX", "XLIX", "", "I I", "XIIII", "CCCC", "MDCCCC", "IXX", "XXL"]
    return [S(r.choice(bad))]

@task("x02", [("s", "[int]")], "int", """
`s` is a string of ASCII codes. Return the value of `s` if it is the standard
Roman numeral of some value 1..3999, otherwise return 0.
The standard numeral of a value is written, from left to right, as its
thousands, hundreds, tens and ones digit, each in exactly this form:
- thousands 0..3: "", M, MM, MMM
- hundreds 0..9: "", C, CC, CCC, CD, D, DC, DCC, DCCC, CM
- tens 0..9: "", X, XX, XXX, XL, L, LX, LXX, LXXX, XC
- ones 0..9: "", I, II, III, IV, V, VI, VII, VIII, IX
Only uppercase letters count; anything else (lowercase, spaces, other
characters, the empty string, or any other arrangement such as IIII, IC or
VX) is not standard.
Values: length 0 to 20; codes 0..127.
""", _gen_roman, [[S("")], [S("I")], [S("IV")], [S("IIII")], [S("MMMCMXCIX")], [S("MMMM")], [S("iv")], [S("IC")], [S("XCIX")], [S("CMXC")], [S("MCMXCIV")]])
def roman_value(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return 0
    for v in range(1, 4000):
        if roman(v) == t:
            return v
    return 0


# ---------------------------------------------------------------- 3 expression
class _Err(Exception):
    def __init__(self, code):
        self.code = code

def _tok(s):
    toks, i, n = [], 0, len(s)
    while i < n:
        c = s[i]
        if c == 32:
            i += 1
        elif 48 <= c <= 57:
            j = i
            while j < n and 48 <= s[j] <= 57:
                j += 1
            toks.append(("n", int(bytes(s[i:j]).decode())))
            i = j
        elif c in (40, 41, 42, 43, 45, 47, 37):
            toks.append(("o", chr(c)))
            i += 1
        else:
            raise _Err(1)
    return toks

def _parse(toks):
    pos = [0]
    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None
    def expr():
        node = term()
        while peek() in (("o", "+"), ("o", "-")):
            op = toks[pos[0]][1]; pos[0] += 1
            node = (op, node, term())
        return node
    def term():
        node = unary()
        while peek() in (("o", "*"), ("o", "/"), ("o", "%")):
            op = toks[pos[0]][1]; pos[0] += 1
            node = (op, node, unary())
        return node
    def unary():
        if peek() == ("o", "-"):
            pos[0] += 1
            return ("neg", unary())
        return primary()
    def primary():
        t = peek()
        if t is None:
            raise _Err(1)
        if t[0] == "n":
            pos[0] += 1
            return ("num", t[1])
        if t == ("o", "("):
            pos[0] += 1
            node = expr()
            if peek() != ("o", ")"):
                raise _Err(1)
            pos[0] += 1
            return node
        raise _Err(1)
    node = expr()
    if pos[0] != len(toks):
        raise _Err(1)
    return node

def _chk(v):
    if not (I64_MIN <= v <= I64_MAX):
        raise _Err(3)
    return v

def _ev(node):
    k = node[0]
    if k == "num":
        return _chk(node[1])
    if k == "neg":
        return _chk(-_ev(node[1]))
    a = _ev(node[1])
    b = _ev(node[2])
    if k == "+":
        return _chk(a + b)
    if k == "-":
        return _chk(a - b)
    if k == "*":
        return _chk(a * b)
    if b == 0:
        raise _Err(2)
    if k == "/":
        return _chk(a // b)
    return _chk(a % b)

def _gen_expr(r):
    def num():
        c = r.random()
        if c < 0.6:
            return str(r.randint(0, 9))
        if c < 0.8:
            return str(r.randint(0, 1000))
        return r.choice(["9223372036854775807", "9223372036854775808", "4611686018427387904", "3037000500", "2", "0", "00", "007"])
    def e(d):
        if d <= 0 or r.random() < 0.3:
            return num()
        c = r.random()
        if c < 0.15:
            return "-" + e(d - 1)
        if c < 0.3:
            return "(" + e(d - 1) + ")"
        return e(d - 1) + r.choice(["+", "-", "*", "/", "%", " * ", " / "]) + e(d - 1)
    s = e(r.randint(0, 5))
    if r.random() < 0.2 and s:
        i = r.randrange(len(s) + 1)
        s = s[:i] + r.choice(["(", ")", "+", "x", " ", "--", "**", ""]) + s[i:]
    if r.random() < 0.1:
        s = " " + s + " "
    return [S(s[:120])]

@task("x03", [("s", "[int]")], "[int]", """
Evaluate an integer arithmetic expression. `s` is the text as ASCII codes.
Return [0, value] on success, or [code, 0] on error.

Grammar (spaces, code 32, may appear between any two tokens and at either
end, but not inside a number):
  expr    := term ( ('+' | '-') term )*
  term    := unary ( ('*' | '/' | '%') unary )*
  unary   := '-' unary | primary
  primary := number | '(' expr ')'
  number  := one or more digits '0'..'9' (leading zeros allowed, any length)
Operators of the same level group to the left (8-3-2 is (8-3)-2). Unary minus
binds tighter than * / %, so -2*3 is (-2)*3. There is no unary plus.

Errors, by code:
- 1 (syntax): the text does not match the grammar (including the empty text
  or any character other than digits, spaces and + - * / % ( )). A syntax
  error is reported even if evaluation would also fail.
- 2 (division by zero): the right operand of / or % is 0.
- 3 (overflow): a number literal, or the result of any operation (including
  unary minus), is outside the signed 64-bit range -2^63..2^63-1. So
  "-9223372036854775808" is an overflow, because its literal is too large.
If the text is syntactically valid, evaluate the left operand of each binary
operator completely before its right operand; the first error met in that
order is the one reported.
Semantics: / rounds the quotient down (toward negative infinity) and a % b is
a - b * (a / b), so the remainder has the sign of b (7 / -2 = -4, 7 % -2 = -1).
Values: length 0 to 120; codes 0..127; nesting depth at most 30.
""", _gen_expr, [[S("")], [S(" ")], [S("1+2*3")], [S("-2*3")], [S("8-3-2")], [S("7/-2")], [S("7%-2")], [S("1/0")], [S("(1/0)+(")], [S("9223372036854775807+1")],
                 [S("-9223372036854775808")], [S("-9223372036854775807-1")], [S("(-9223372036854775807-1)/-1")], [S("--5")], [S("+5")], [S("2 3")], [S("1/0 + 99999999999999999999")], [S("99999999999999999999 + 1/0")], [S("007")], [S("((((1))))")], [S("()")], [S("5%0")], [S("0%5")], [S("-7/2")]])
def eval_expr(s):
    try:
        node = _parse(_tok(s))
    except _Err as e:
        return [1, 0]
    try:
        return [0, _ev(node)]
    except _Err as e:
        return [e.code, 0]


# ---------------------------------------------------------------- 4 ipv4
def _gen_ip(r):
    if r.random() < 0.4:
        return [S(".".join(str(r.choice([0, 255, 1, 10, 99, 100, r.randint(0, 255)])) for _ in range(4)))]
    def part():
        c = r.random()
        if c < 0.6:
            return str(r.randint(0, 255))
        return r.choice(["256", "00", "01", "000", "0", "255", "1000", "", "a", " 1", "-1", "+1", "1e1", "0x1", "300", "099"])
    n = r.choice([4, 4, 4, 4, 3, 5, 1])
    s = ".".join(part() for _ in range(n))
    if r.random() < 0.1:
        s = s + r.choice([".", " ", "\n"])
    return [S(s)]

@task("x04", [("s", "[int]")], "int", """
Parse an IPv4 address in dotted-decimal form. `s` is ASCII codes. If valid,
return its 32-bit value a*2^24 + b*2^16 + c*2^8 + d; otherwise return -1.
Valid means exactly four parts separated by single '.' characters, nothing
else (no spaces, signs or other characters anywhere); each part is 1 to 3
decimal digits with value 0..255, and has no leading zero unless the part is
exactly "0" (so "01" and "00" are invalid).
Values: length 0 to 40; codes 0..127.
""", _gen_ip, [[S("")], [S("0.0.0.0")], [S("255.255.255.255")], [S("256.1.1.1")], [S("1.2.3")], [S("1.2.3.4.")], [S("01.2.3.4")], [S("1..2.3")], [S("1.2.3.4 ")], [S("0.00.0.0")], [S("192.168.1.1")]])
def ipv4(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return -1
    parts = t.split(".")
    if len(parts) != 4:
        return -1
    v = 0
    for p in parts:
        if not (1 <= len(p) <= 3) or not all("0" <= ch <= "9" for ch in p):
            return -1
        if len(p) > 1 and p[0] == "0":
            return -1
        x = int(p)
        if x > 255:
            return -1
        v = v * 256 + x
    return v


# ---------------------------------------------------------------- 5 base64
_B64 = re.compile(rb"^[A-Za-z0-9+/]*={0,2}$")

def _gen_b64(r):
    data = bytes(r.randint(0, 255) for _ in range(r.randint(0, 12)))
    s = base64.b64encode(data).decode()
    c = r.random()
    if c < 0.5:
        return [S(s)]
    if c < 0.65 and s:  # flip a char
        i = r.randrange(len(s))
        s = s[:i] + r.choice("A/+=a9 -_") + s[i + 1:]
    elif c < 0.8 and s:  # pad bits
        k = s.rstrip("=")
        if len(k) and s.endswith("="):
            last = k[-1]
            alph = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
            k = k[:-1] + alph[(alph.index(last) + r.randint(1, 3)) % 64]
            s = k + "=" * (len(s) - len(s.rstrip("=")))
    elif c < 0.9:
        s = s.rstrip("=") if r.random() < 0.5 else s + "="
    else:
        s = r.choice(["====", "A===", "AA==", "AB==", "AAA=", "AAB=", "=AAA", "AA=A", "Zg==", "Zh==", "Zm8=", "Zm9=", "Zm9v"])
    return [S(s)]

@task("x05", [("s", "[int]")], "[int]", """
Decode standard Base64. `s` is ASCII codes. If `s` is valid, return the
decoded bytes (each 0..255); otherwise return [-1].
Valid means all of:
- the length is a multiple of 4 (the empty string is valid and decodes to []);
- every character is from the alphabet A-Z (values 0-25), a-z (26-51),
  0-9 (52-61), '+' (62), '/' (63), except that the last group of four may end
  in "=" or "==" padding; '=' appears nowhere else;
- each group of four characters encodes 3 bytes (24 bits, first character
  highest); a group ending in "==" encodes 1 byte and one ending in "="
  encodes 2 bytes, and the unused low bits of the last non-padding character
  must be 0 (so "Zg==" is valid but "Zh==" is not).
No whitespace or other characters are allowed.
Values: length 0 to 40; codes 0..127.
""", _gen_b64, [[S("")], [S("Zg==")], [S("Zh==")], [S("Zm8=")], [S("Zm9=")], [S("Zm9v")], [S("Zm9")], [S("====")], [S("A===")], [S("AA=A")], [S("////")], [S("Zm9v\n")]])
def b64(s):
    try:
        t = bytes(s)
    except Exception:
        return [-1]
    if len(t) % 4 or not _B64.match(t):
        return [-1]
    try:
        d = base64.b64decode(t, validate=True)
    except Exception:
        return [-1]
    if base64.b64encode(d) != t:
        return [-1]
    return list(d)


# ---------------------------------------------------------------- 6 isqrt
@task("x06", [("n", "int")], "int", """
Return the integer square root of n: the largest integer r >= 0 with r*r <= n.
Values: 0 <= n <= 2^63 - 1.
""", lambda r: [r.choice([ival(r, 0, I64_MAX), (lambda k: k * k + r.choice([-1, 0, 1]))(r.randint(1, 3037000499))])],
    [[0], [1], [2], [3], [4], [I64_MAX], [3037000499 ** 2], [3037000499 ** 2 - 1], [(1 << 62)], [(1 << 62) - 1], [999999999999999999], [10**18]])
def isqrt(n):
    return math.isqrt(n)


# ---------------------------------------------------------------- 7 kth permutation
@task("x07", [("n", "int"), ("k", "int")], "[int]", """
Return the k-th permutation (counting from k = 0) of the numbers 1..n in
lexicographic order. For n = 3 the order is [1,2,3], [1,3,2], [2,1,3], [2,3,1],
[3,1,2], [3,2,1], so k = 3 gives [2,3,1]. For n = 0 the only permutation is [].
Values: 0 <= n <= 20 and 0 <= k < n! (n! = 1 when n = 0).
""", lambda r: (lambda n: [n, r.choice([0, math.factorial(n) - 1, r.randrange(math.factorial(n))])])(r.choice([0, 1, 2, 3, 4, 5, 20, 19, r.randint(0, 20)])),
    [[0, 0], [1, 0], [3, 3], [3, 5], [20, 0], [20, math.factorial(20) - 1], [20, math.factorial(19)], [4, 23]],
    brute=None)
def kth_permutation(n, k):
    items = list(range(1, n + 1))
    out = []
    for i in range(n, 0, -1):
        f = math.factorial(i - 1)
        q, k = divmod(k, f)
        out.append(items.pop(q))
    return out


# ---------------------------------------------------------------- 8 digit-sum count
def _cnt_upto(N, s):
    """count x in [0, N] with digit sum s"""
    if N < 0:
        return 0
    ds = list(map(int, str(N)))
    from functools import lru_cache
    @lru_cache(None)
    def go(i, rem, tight):
        if rem < 0:
            return 0
        if i == len(ds):
            return 1 if rem == 0 else 0
        lim = ds[i] if tight else 9
        return sum(go(i + 1, rem - d, tight and d == lim) for d in range(lim + 1))
    return go(0, s, True)

def _gen_dsum(r):
    c = r.random()
    if c < 0.4:
        a, b = r.randint(-300, 300), r.randint(-300, 300)
    else:
        a, b = ival(r, -10**18, 10**18), ival(r, -10**18, 10**18)
    lo, hi = min(a, b), max(a, b)
    s = r.choice([0, 1, 2, 9, 10, 18, 81, 162, 163, 200, r.randint(0, 40), r.randint(0, 200)])
    return [lo, hi, s]

def _dsum_brute(lo, hi, s):
    if hi - lo > 5000:
        return digit_sum_count(lo, hi, s)
    return sum(1 for x in range(lo, hi + 1) if sum(map(int, str(abs(x)))) == s)

@task("x08", [("lo", "int"), ("hi", "int"), ("s", "int")], "int", """
Return how many integers x with lo <= x <= hi have decimal digit sum equal to
s, where the digit sum of x is the sum of the decimal digits of |x| (so the
digit sum of -45 is 9, and of 0 is 0).
Values: -10^18 <= lo <= hi <= 10^18 and 0 <= s <= 200. Inputs can span the
whole range, so checking every x one by one is far too slow.
""", _gen_dsum, [[0, 0, 0], [0, 0, 1], [-10**18, 10**18, 1], [-10**18, 10**18, 0], [-10**18, 10**18, 162], [-10**18, 10**18, 163], [10**18, 10**18, 1], [-9, 9, 9], [1, 1, 0], [-1, -1, 1], [-100, -1, 1]],
    brute=_dsum_brute)
def digit_sum_count(lo, hi, s):
    total = 0
    a, b = max(lo, 0), hi
    if a <= b:
        total += _cnt_upto(b, s) - _cnt_upto(a - 1, s)
    a, b = max(-hi, 1), -lo  # negatives, by absolute value
    if lo < 0 and a <= b:
        total += _cnt_upto(b, s) - _cnt_upto(a - 1, s)
    return total


# ---------------------------------------------------------------- 9 add months
def _dim(y, m):
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    return [31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]

def _gen_am(r):
    y = r.choice([1, 2, 4, 100, 400, 1900, 2000, 2023, 2024, 9999, r.randint(1, 9999)])
    m = r.randint(1, 12)
    d = r.choice([1, 28, 29, 30, 31, r.randint(1, 31)])
    d = min(d, _dim(y, m))
    k = r.choice([0, 1, -1, 12, -12, 13, -13, 11, -11, r.randint(-30, 30), r.randint(-120000, 120000), ival(r, -10**6, 10**6)])
    return [y, m, d, k]

@task("x09", [("y", "int"), ("m", "int"), ("d", "int"), ("k", "int")], "[int]", """
Add k months to the date (year y, month m, day d) and return [year, month, day].
Moving by k months changes the month (and the year as needed: one month after
December 2023 is January 2024; k may be negative). If the day does not exist
in the new month, use that month's last day (January 31 plus one month is
February 28, or February 29 in a leap year). Gregorian calendar: a leap year
is divisible by 4, except years divisible by 100 unless also divisible by 400.
If the resulting year is outside 1..9999, return [0, 0, 0].
Values: the input date is valid with 1 <= y <= 9999; -10^6 <= k <= 10^6.
""", _gen_am, [[2024, 1, 31, 1], [2023, 1, 31, 1], [2023, 12, 15, 1], [2024, 1, 15, -1], [1, 1, 1, -1], [9999, 12, 31, 1], [2000, 2, 29, 12], [2000, 2, 29, 48], [1, 1, 1, 9999 * 12 - 1], [1, 1, 1, 9999 * 12], [2023, 3, 31, -1], [100, 3, 31, -13]])
def add_months(y, m, d, k):
    idx = y * 12 + (m - 1) + k
    ny, nm = idx // 12, idx % 12 + 1
    if not (1 <= ny <= 9999):
        return [0, 0, 0]
    return [ny, nm, min(d, _dim(ny, nm))]


# ---------------------------------------------------------------- 10 version compare
def _gen_ver(r):
    bad = r.random() < 0.3
    def field():
        c = r.random()
        if not bad and c >= 0.8:
            c = 0.5
        if c < 0.6:
            return str(r.randint(0, 12))
        if c < 0.8:
            return r.choice(["0", "00", "01", "10", "010", "1" * 25, "18446744073709551616", "9223372036854775808", "9223372036854775807"])
        return r.choice(["", "a", "-1", " 1", "1 "])
    def ver():
        return ".".join(field() for _ in range(r.randint(1, 5)))
    a = ver()
    b = a if r.random() < 0.2 else ver()
    if r.random() < 0.2:
        b = a + r.choice([".0", ".00", ".0.0", ".1", "."])
    return [S(a), S(b)]

def _vparse(s):
    try:
        t = bytes(s).decode("ascii")
    except Exception:
        return None
    fs = t.split(".")
    if any(f == "" or not all("0" <= ch <= "9" for ch in f) for f in fs):
        return None
    return [int(f) for f in fs]

@task("x10", [("a", "[int]"), ("b", "[int]")], "int", """
Compare two version strings (ASCII codes). A version is one or more fields
separated by '.', each field one or more decimal digits (leading zeros allowed;
a field can be up to 40 digits long). Compare field by field from the left by
numeric value; a missing field counts as 0, so "1.2" equals "1.2.0.0" and
"1.01" equals "1.1". Return -1 if a < b, 0 if equal, 1 if a > b.
If either string is not a valid version (empty, an empty field such as "1..2"
or "1.", or any character other than digits and '.'), return 2.
Values: each length 0 to 80; codes 0..127.
""", _gen_ver, [[S(""), S("1")], [S("1"), S("1.0")], [S("1.01"), S("1.1")], [S("1."), S("1")], [S("1" * 40), S("1" * 39 + "2")], [S("18446744073709551616"), S("0")], [S("2"), S("10")], [S("1.0.1"), S("1")], [S("0"), S("0.0.0")]])
def version_compare(a, b):
    x, y = _vparse(a), _vparse(b)
    if x is None or y is None:
        return 2
    n = max(len(x), len(y))
    x += [0] * (n - len(x)); y += [0] * (n - len(y))
    return (x > y) - (x < y)


# ---------------------------------------------------------------- 11 bowling
def _gen_game(r):
    rolls = []
    for f in range(10):
        if f < 9:
            a = 10 if r.random() < 0.3 else r.randint(0, 10)
            rolls.append(a)
            if a < 10:
                rolls.append(r.randint(0, 10 - a))
        else:
            a = 10 if r.random() < 0.4 else r.randint(0, 10)
            rolls.append(a)
            if a == 10:
                b = 10 if r.random() < 0.4 else r.randint(0, 10)
                rolls.append(b)
                rolls.append(r.randint(0, 10) if b == 10 else r.randint(0, 10 - b))
            else:
                b = r.randint(0, 10 - a) if r.random() < 0.6 else 10 - a
                rolls.append(b)
                if a + b == 10:
                    rolls.append(10 if r.random() < 0.3 else r.randint(0, 10))
    return rolls

def _gen_bowl(r):
    g = _gen_game(r)
    c = r.random()
    if c < 0.5:
        return [g]
    if c < 0.65:
        return [g[:-1]] if g else [g]
    if c < 0.75:
        return [g + [r.randint(0, 10)]]
    if c < 0.9:
        i = r.randrange(len(g))
        g = list(g); g[i] = r.choice([g[i] + 1, g[i] - 1, 11, -1, 10, 0])
        return [g]
    return [r.choice([[], [10] * 12, [10] * 11, [10] * 13, [0] * 20, [0] * 21, [5] * 21, [5] * 20, [9, 1] * 10 + [10], [10] * 9 + [10, 5, 6], [10] * 9 + [10, 10, 11], [10] * 9 + [5, 5]])]

def _bowl_check(rolls):
    """return score or -1; independent formulation: walk frames"""
    i = 0
    score = 0
    n = len(rolls)
    if any(not (0 <= x <= 10) for x in rolls):
        return -1
    for f in range(10):
        if f < 9:
            if i >= n:
                return -1
            if rolls[i] == 10:
                if i + 2 >= n:
                    return -1
                score += 10 + rolls[i + 1] + rolls[i + 2]
                i += 1
            else:
                if i + 1 >= n or rolls[i] + rolls[i + 1] > 10:
                    return -1
                if rolls[i] + rolls[i + 1] == 10:
                    if i + 2 >= n:
                        return -1
                    score += 10 + rolls[i + 2]
                else:
                    score += rolls[i] + rolls[i + 1]
                i += 2
        else:
            rest = rolls[i:]
            if len(rest) < 2:
                return -1
            a, b = rest[0], rest[1]
            if a == 10:
                if len(rest) != 3:
                    return -1
                c = rest[2]
                if b < 10 and b + c > 10:
                    return -1
                score += 10 + b + c
            elif a + b > 10:
                return -1
            elif a + b == 10:
                if len(rest) != 3:
                    return -1
                score += 10 + rest[2]
            else:
                if len(rest) != 2:
                    return -1
                score += a + b
    return score

@task("x11", [("rolls", "[int]")], "int", """
Score a game of ten-pin bowling. `rolls` lists the pins knocked down by each
roll, in order. Return the total score if `rolls` is exactly one complete,
valid game, otherwise return -1.
Rules:
- A game has 10 frames. In frames 1-9: if the first roll is 10 (a strike) the
  frame has only that roll; otherwise the frame has two rolls whose sum is at
  most 10 (if the sum is 10 it is a spare).
- Frame 10: two rolls, plus a third roll only if the first roll is a strike
  or the first two rolls make a spare. After a strike in the first roll the
  second roll is from a fresh rack (0..10); if the second roll is not a strike,
  the second and third rolls together are at most 10; if it is a strike, the
  third roll is from a fresh rack. After a spare, the third roll is 0..10.
  Without a strike or spare, the two rolls sum to at most 10 and there is no
  third roll.
- Every roll is 0..10. There must be no rolls left over and none missing.
- Score: each frame scores its pins; a strike in frames 1-9 adds the next two
  rolls, a spare in frames 1-9 adds the next roll. Frame 10 scores just the
  pins of its two or three rolls.
A perfect game (twelve strikes) scores 300.
Values: length 0 to 25; each value between -1 and 11.
""", _gen_bowl, [[[]], [[10] * 12], [[10] * 11], [[10] * 13], [[0] * 20], [[0] * 21], [[5] * 21], [[5] * 20], [[9, 1] * 10 + [10]], [[10] * 9 + [10, 5, 6]], [[10] * 9 + [10, 5, 5]], [[10] * 9 + [10, 10, 11]], [[10] * 9 + [5, 5]], [[10] * 9 + [10, 10, 10]], [[1, 2] * 10]])
def bowling(rolls):
    return _bowl_check(rolls)


# ---------------------------------------------------------------- 12 min raggedness
def _rag_brute(lens, width):
    n = len(lens)
    if any(l > width for l in lens):
        return -1
    if n == 0:
        return 0
    best = None
    for mask in range(1 << (n - 1)):
        lines, cur = [], [lens[0]]
        for i in range(1, n):
            if mask >> (i - 1) & 1:
                lines.append(cur); cur = [lens[i]]
            else:
                cur.append(lens[i])
        lines.append(cur)
        cost, ok = 0, True
        for j, ln in enumerate(lines):
            w = sum(ln) + len(ln) - 1
            if w > width:
                ok = False; break
            if j < len(lines) - 1:
                cost += (width - w) ** 2
        if ok and (best is None or cost < best):
            best = cost
    return best

def _gen_rag(r):
    n = r.choice([0, 1, 2, 3, r.randint(1, 10), r.randint(1, 12), r.randint(20, 60)])
    width = r.choice([1, 5, 10, 20, r.randint(1, 30), r.randint(8, 60), r.randint(50, 200)])
    lens = [r.randint(1, max(1, min(100, width + (2 if r.random() < 0.05 else 0)))) for _ in range(n)]
    return [lens, width]

@task("x12", [("lens", "[int]"), ("width", "int")], "int", """
Break a paragraph into lines with the least raggedness. `lens` are the
lengths of the words in order; a line holds consecutive words separated by
single spaces, so its length is the sum of its word lengths plus (number of
words - 1), and must be at most `width`. Every line holds at least one word
and words stay in order. The cost of a line that is not the last line is
(width - line length)^2; the last line costs 0. Return the smallest total cost
over all ways to break the words into lines. Return -1 if some word is longer
than `width`, and 0 if there are no words.
Values: 0 to 60 words, each length 1 to 100; 1 <= width <= 200.
""", _gen_rag, [[[], 5], [[3], 3], [[4], 3], [[3, 2, 2, 5], 6], [[1, 1, 1], 1], [[1, 1, 1], 5], [[5, 5], 11], [[5, 5], 10], [[100] * 60, 200]],
    brute=lambda lens, width: _rag_brute(lens, width) if len(lens) <= 12 else min_raggedness(lens, width))
def min_raggedness(lens, width):
    n = len(lens)
    if any(l > width for l in lens):
        return -1
    INF = float("inf")
    best = [INF] * (n + 1)  # best[i]: min cost for words i.. given a line starts at i
    best[n] = 0
    for i in range(n - 1, -1, -1):
        w = -1
        for j in range(i, n):
            w += lens[j] + 1
            if w > width:
                break
            cost = 0 if j == n - 1 else (width - w) ** 2 + best[j + 1]
            if cost < best[i]:
                best[i] = cost
    return int(best[0])


# ---------------------------------------------------------------- 13 rle decode
def _gen_rle(r):
    c = r.random()
    if c < 0.5:
        s = ""
        for _ in range(r.randint(0, 5)):
            cnt = r.choice([1, 2, 9, 10, 99, r.randint(1, 30)])
            ch = chr(r.choice([r.randint(33, 47), r.randint(58, 126)]))
            s += str(cnt) + ch
        return [S(s)]
    pieces = ["3a", "0a", "03a", "a", "3", "12b", "1 ", "2\n", "1~", "1!", "1" + chr(127), "999z", "1000z", "20000y", "2" + "x", "34", "1a1b", "", "1\x00"]
    return [S("".join(r.choice(pieces) for _ in range(r.randint(0, 4))))]

@task("x13", [("s", "[int]")], "[int]", """
Decode a run-length encoded string. `s` (ASCII codes) is a sequence of zero
or more groups; each group is a count followed by exactly one character. The
count is written in decimal with no leading zeros and is between 1 and 999
inclusive; the character is any printable non-digit, codes 33..126 except
'0'..'9' (48..57). The group stands for the character repeated count times.
Return the decoded codes in order, or [-1] if `s` is not a valid encoding
(count missing, zero, too large or with a leading zero; a character missing
at the end; a character outside the allowed set). The empty string decodes to [].
Values: length 0 to 60; codes 0..127.
""", _gen_rle, [[S("")], [S("3a")], [S("0a")], [S("03a")], [S("a")], [S("3")], [S("999z")], [S("1000z")], [S("1 ")], [S("1~")], [S("2a3")], [S("12b1c")]])
def rle_decode(s):
    out, i, n = [], 0, len(s)
    while i < n:
        j = i
        while j < n and 48 <= s[j] <= 57:
            j += 1
        if j == i or s[i] == 48 or j - i > 3:
            return [-1]
        cnt = int(bytes(s[i:j]).decode())
        if j >= n:
            return [-1]
        ch = s[j]
        if not (33 <= ch <= 126) or 48 <= ch <= 57:
            return [-1]
        out += [ch] * cnt
        i = j + 1
    return out


# ---------------------------------------------------------------- 14 LRU
def _gen_lru(r):
    cap = r.choice([0, 1, 2, 3, r.randint(1, 6)])
    ops = []
    keys = [r.randint(0, 10**9) for _ in range(3)] + [0, 1, 2]
    for _ in range(r.randint(0, 25)):
        o = r.choice([1, 2, 2, 3])
        ops += [o, r.choice(keys), r.randint(-5, 10**9)]
    return [cap, ops]

@task("x14", [("cap", "int"), ("ops", "[int]")], "[int]", """
Simulate a least-recently-used (LRU) cache that holds at most `cap` keys.
`ops` is a flat array of triples [op, key, value, op, key, value, ...]:
- op 1 = get(key): output the value stored for key, or -1 if key is not in
  the cache. A successful get makes key the most recently used.
- op 2 = put(key, value): store value for key (replacing any old value) and
  make key the most recently used. If the cache now holds more than `cap`
  keys, remove the least recently used key. With cap = 0, nothing is ever stored.
- any other op: ignored (outputs nothing, changes nothing).
`value` is ignored for get. Return the outputs of all gets, in order.
Values: 0 <= cap <= 10; ops has length a multiple of 3, up to 90;
keys 0..10^9; values -5..10^9.
""", _gen_lru, [[0, [2, 1, 5, 1, 1, 0]], [1, [2, 1, 5, 2, 2, 6, 1, 1, 0, 1, 2, 0]], [2, [2, 1, 1, 2, 2, 2, 1, 1, 0, 2, 3, 3, 1, 2, 0, 1, 1, 0, 1, 3, 0]], [2, [2, 1, 1, 2, 1, 9, 1, 1, 0]], [1, []], [3, [3, 1, 1, 1, 1, 0]]])
def lru(cap, ops):
    from collections import OrderedDict
    c = OrderedDict()
    out = []
    for i in range(0, len(ops), 3):
        o, k, v = ops[i], ops[i + 1], ops[i + 2]
        if o == 1:
            if k in c:
                c.move_to_end(k)
                out.append(c[k])
            else:
                out.append(-1)
        elif o == 2:
            c[k] = v
            c.move_to_end(k)
            if len(c) > cap:
                c.popitem(last=False)
    return out


# ---------------------------------------------------------------- 15 free slots
def _gen_free(r):
    small = r.random() < 0.7
    lim = 20 if small else 10**18
    a, b = ival(r, -lim, lim), ival(r, -lim, lim)
    lo, hi = min(a, b), max(a, b)
    busy = []
    for _ in range(r.randint(0, 8)):
        if small:
            s = r.randint(-25, 25); e = s + r.randint(-3, 12)
        else:
            s, e = ival(r, -10**18, 10**18), ival(r, -10**18, 10**18)
        busy += [s, e]
    return [busy, lo, hi, r.choice([1, 1, 2, 3, r.randint(1, 10), 10**18])]

def _free_brute(busy, lo, hi, minlen):
    if hi - lo > 200 or any(abs(x) > 1000 for x in busy):
        return free_slots(busy, lo, hi, minlen)
    covered = set()
    for k in range(0, len(busy), 2):
        covered.update(range(busy[k], busy[k + 1]))
    out, x = [], lo
    while x < hi:
        if x in covered:
            x += 1; continue
        y = x
        while y < hi and y not in covered:
            y += 1
        if y - x >= minlen:
            out += [x, y]
        x = y
    return out

@task("x15", [("busy", "[int]"), ("lo", "int"), ("hi", "int"), ("minlen", "int")], "[int]", """
Find free time slots. `busy` is a flat array [s0, e0, s1, e1, ...] of busy
half-open intervals [s, e) (an interval with s >= e is empty and ignored;
intervals may overlap each other and may extend outside [lo, hi)). Return the
maximal free intervals inside [lo, hi), meaning maximal half-open ranges
[x, y) with lo <= x < y <= hi containing no point of any busy interval, that
have length y - x >= minlen. Return them as a flat array [x0, y0, x1, y1, ...]
sorted by start.
Values: busy has even length 0 to 20; all values between -10^18 and 10^18;
lo <= hi; 1 <= minlen <= 10^18.
""", _gen_free, [[[], 0, 10, 1], [[], 0, 0, 1], [[0, 10], 0, 10, 1], [[2, 4, 4, 6], 0, 10, 1], [[2, 4, 5, 6], 0, 10, 2], [[6, 2], 0, 10, 10], [[-10**18, 10**18], -10**18, 10**18, 1], [[], -10**18, 10**18, 10**18], [[3, 5, 1, 4], 0, 10, 1]],
    brute=_free_brute)
def free_slots(busy, lo, hi, minlen):
    ivs = sorted((busy[k], busy[k + 1]) for k in range(0, len(busy), 2) if busy[k] < busy[k + 1])
    out, cur = [], lo
    for s, e in ivs:
        if e <= cur:
            continue
        if s >= hi:
            break
        if s > cur:
            y = min(s, hi)
            if y - cur >= minlen:
                out += [cur, y]
        cur = max(cur, e)
        if cur >= hi:
            break
    if cur < hi and hi - cur >= minlen:
        out += [cur, hi]
    return out


# ---------------------------------------------------------------- 16 iso week
def _gen_iso(r):
    y = r.choice([1, 2, 4, 5, 2000, 2004, 2008, 2009, 2010, 2015, 2020, 2021, 2026, 9999, r.randint(1, 9999)])
    m = r.choice([1, 1, 12, 12, r.randint(1, 12)])
    d = r.choice([1, 2, 3, 4, 28, 29, 30, 31, r.randint(1, 31)])
    return [y, m, min(d, _dim(y, m))]

@task("x16", [("y", "int"), ("m", "int"), ("d", "int")], "[int]", """
Return the ISO 8601 week date of a calendar date as [iso_year, week].
ISO weeks start on Monday. Week 1 of an ISO year is the week that contains
that year's first Thursday (equivalently, the week containing January 4). The
ISO year of a date is the year whose week 1 to last week contain it, so dates
near January 1 can belong to the previous or next ISO year; an ISO year has 52
or 53 weeks. Use the proleptic Gregorian calendar (its leap-year rule extended
to all years; January 1 of year 1 was a Monday).
Values: the date is valid, with 1 <= y <= 9999.
""", _gen_iso, [[2021, 1, 1], [2020, 12, 31], [2015, 12, 31], [2008, 12, 29], [2010, 1, 3], [2026, 1, 1], [1, 1, 1], [9999, 12, 31], [2004, 12, 31], [2009, 12, 31], [2005, 1, 2]])
def iso_week(y, m, d):
    iy, w, _ = datetime.date(y, m, d).isocalendar()
    return [iy, w]
