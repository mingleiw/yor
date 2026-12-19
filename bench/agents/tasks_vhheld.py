"""Very-hard held-out set: long, rule-heavy function-level tasks (w01-w08)."""
from common import *
import datetime, itertools, re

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


# ================================================================ w01 business days
def _leap(y):
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _dim(y, m):
    return [31, 29 if _leap(y) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]


def _dfc(y, m, d):
    y -= m <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    return era * 146097 + yoe * 365 + yoe // 4 - yoe // 100 + doy - 719468


def _cfd(z):
    z += 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + (3 if mp < 10 else -9)
    return yoe + era * 400 + (m <= 2), m, d


_DLO, _DHI = _dfc(1, 1, 1), _dfc(9999, 12, 31)


def _bd_brute(y, m, d, n, hol):
    """independent: datetime, and a per-day predicate for observed days"""
    fixed, rec = set(), set()
    for h in hol:
        if not 0 <= h <= 99999999:
            return [-1, -1, -1]
        Y, M, D = h // 10000, h // 100 % 100, h % 100
        if Y == 0:
            try:
                datetime.date(2000, M, D)
            except ValueError:
                return [-1, -1, -1]
            rec.add((M, D))
        else:
            try:
                fixed.add(datetime.date(Y, M, D))
            except ValueError:
                return [-1, -1, -1]

    def is_hol(dt):
        return dt in fixed or (dt.month, dt.day) in rec

    def shift(dt, k):
        try:
            return dt + datetime.timedelta(days=k)
        except OverflowError:
            return None

    def business(dt):
        wd = dt.weekday()
        if wd >= 5 or is_hol(dt):
            return False
        if wd == 4:
            nx = shift(dt, 1)
            if nx is not None and is_hol(nx):
                return False
        if wd == 0:
            pv = shift(dt, -1)
            if pv is not None and is_hol(pv):
                return False
        return True
    cur = datetime.date(y, m, d)
    if n == 0:
        while not business(cur):
            cur = shift(cur, 1)
            if cur is None:
                return [0, 0, 0]
        return [cur.year, cur.month, cur.day]
    step = 1 if n > 0 else -1
    left = abs(n)
    while left:
        cur = shift(cur, step)
        if cur is None:
            return [0, 0, 0]
        if business(cur):
            left -= 1
    return [cur.year, cur.month, cur.day]


def _gen_bd(r):
    c = r.random()
    if c < 0.75:
        y = r.randint(1995, 2035)
    elif c < 0.85:
        y = r.randint(1, 3)
    elif c < 0.95:
        y = r.randint(9996, 9999)
    else:
        y = r.randint(1, 9999)
    m = r.randint(1, 12)
    d = r.choice([1, 2, 28, 29, 30, 31, r.randint(1, 31)])
    d = min(d, _dim(y, m))
    k = r.random()
    if k < 0.15:
        n = 0
    elif k < 0.65:
        n = r.randint(-25, 25)
    elif k < 0.85:
        n = r.randint(-400, 400)
    else:
        n = r.choice([-1, 1]) * r.randint(1000, 3000)
    hol = []
    for _ in range(r.choice([0, 1, 2, 3, r.randint(0, 12)])):
        t = r.random()
        if t < 0.35:
            hy = min(9999, max(1, y + r.randint(-1, 1)))
            hm = r.choice([m, m, r.randint(1, 12)])
            hd = r.randint(1, _dim(hy, hm))
            hol.append(hy * 10000 + hm * 100 + hd)
        elif t < 0.8:
            hol.append(r.choice([101, 1225, 1224, 1231, 704, 229, 102, 1111, 1226, 515, 301, m * 100 + d, m * 100 + min(28, d + 1)]))
        elif t < 0.9:
            hol.append((y * 10000 + m * 100 + d) + r.choice([0, 1, -1, 2]))
        else:
            hol.append(r.choice([1301, 230, 20230229, 19000229, 0, 100, 1232, 99999999, 20240000, 431, 20240431]))
    if hol and r.random() < 0.2:
        hol.append(hol[0])
    return [y, m, d, n, hol]


@task("w01", [("y", "int"), ("m", "int"), ("d", "int"), ("n", "int"), ("hol", "[int]")], "[int]", """
Count business days. From the start date (year y, month m, day d), find:
- if n > 0: the n-th business day after the start date (the start date
  itself is not counted);
- if n < 0: the |n|-th business day before the start date;
- if n = 0: the start date if it is a business day, otherwise the first
  business day after it.
Return that date as [year, month, day]. Return [0, 0, 0] if the counting
would have to go before 0001-01-01 or after 9999-12-31. Return [-1, -1, -1]
if the holiday list is invalid (this is checked first).
Calendar: the Gregorian calendar extended to all years 1..9999 (a leap year
is divisible by 4, except years divisible by 100 that are not divisible by
400). 2000-01-01 was a Saturday.
Holidays: each entry h of `hol` must satisfy 0 <= h <= 99999999 and is read
as YYYYMMDD: Y = h / 10000, M = (h / 100) % 100, D = h % 100 (integer
division).
- If Y >= 1, the entry is the single date Y-M-D, which must be a valid date.
- If Y = 0, the entry is a yearly holiday: month M, day D of every year from
  1 to 9999 in which that date exists. M must be 1..12 and D must be at
  least 1 and at most the length of month M in a leap year (so 0229 is
  allowed and happens only in leap years, while 0230 is invalid).
- An entry that breaks these rules makes the whole list invalid. Repeated
  entries are allowed.
Observed days: a holiday on a Monday..Friday is observed on that day; a
holiday on a Saturday is observed on the Friday just before it; a holiday
on a Sunday is observed on the Monday just after it. This holds across
month and year boundaries and even if the day it moves to is itself a
holiday (holidays never move a second time). A holiday whose observed day
would fall outside 0001-01-01..9999-12-31 is not observed.
Business days are the days Monday through Friday that are not observed
days of any holiday.
Values: the start date is valid with 1 <= y <= 9999; -3000 <= n <= 3000;
hol has 0 to 13 entries, each between 0 and 99999999.
""", _gen_bd, [
    [2021, 12, 30, 1, [20220101]], [2021, 12, 31, 0, [20220101]], [2022, 12, 23, 1, [1225, 1226]], [2022, 12, 23, 1, [1224, 1225]],
    [2023, 12, 29, 1, [101]], [2016, 12, 30, 0, [101]], [2010, 12, 31, 0, [101]], [2024, 2, 28, 1, [229]], [2023, 2, 28, 1, [229]],
    [2020, 2, 28, 1, [229]], [2026, 2, 27, 1, [229]], [2000, 1, 1, 0, []], [2000, 1, 1, -1, []], [1, 1, 1, -1, []], [1, 1, 1, 0, []],
    [1, 1, 3, -2, []], [9999, 12, 31, 1, []], [9999, 12, 31, 0, []], [9999, 12, 30, 1, [99991231]], [9999, 12, 29, 1, [1231]],
    [2023, 1, 1, 5, [230]], [2023, 1, 1, 5, [1301]], [2023, 1, 1, 5, [20230229]], [2023, 1, 1, 5, [0]], [2023, 1, 1, 5, [100000000 - 1]],
    [2024, 7, 3, 1, [704]], [2026, 7, 2, 1, [704]], [2027, 7, 2, 1, [704]], [2023, 6, 1, 3000, [101, 1225]], [2023, 6, 1, -3000, [704, 1111]],
    [2, 1, 1, -300, []], [9998, 6, 1, 600, [1225]],
], brute=_bd_brute)
def business_day(y, m, d, n, hol):
    fixed_by_year, rec = {}, set()
    for h in hol:
        if h < 0 or h > 99999999:
            return [-1, -1, -1]
        Y, M, D = h // 10000, h // 100 % 100, h % 100
        if not 1 <= M <= 12 or D < 1:
            return [-1, -1, -1]
        if Y == 0:
            if D > (29 if M == 2 else _dim(2001, M)):
                return [-1, -1, -1]
            rec.add((M, D))
        else:
            if D > _dim(Y, M):
                return [-1, -1, -1]
            fixed_by_year.setdefault(Y, set()).add(_dfc(Y, M, D))
    cache = {}

    def observed_in(yr):
        if yr not in cache:
            s = set()
            for yy in (yr - 1, yr, yr + 1):
                if not 1 <= yy <= 9999:
                    continue
                hs = set(fixed_by_year.get(yy, ()))
                hs |= {_dfc(yy, M, D) for M, D in rec if D <= _dim(yy, M)}
                for z in hs:
                    wd = (z + 4) % 7  # 0 = Sunday
                    z2 = z - 1 if wd == 6 else z + 1 if wd == 0 else z
                    if _DLO <= z2 <= _DHI and _cfd(z2)[0] == yr:
                        s.add(z2)
            cache[yr] = s
        return cache[yr]

    def business(z):
        return (z + 4) % 7 not in (0, 6) and z not in observed_in(_cfd(z)[0])
    z = _dfc(y, m, d)
    if n == 0:
        while not business(z):
            z += 1
            if z > _DHI:
                return [0, 0, 0]
        return list(_cfd(z))
    step, left = (1 if n > 0 else -1), abs(n)
    while left:
        z += step
        if z < _DLO or z > _DHI:
            return [0, 0, 0]
        if business(z):
            left -= 1
    return list(_cfd(z))


# ================================================================ w02 mini regex
class _Bad(Exception):
    pass


def _rx_class(p, i):
    """p[i] is just after '[' (and after '^' if negated). returns (members, next index)"""
    n, mem, first = len(p), set(), True
    while True:
        if i >= n:
            raise _Bad
        c = p[i]
        if c == 93 and not first:
            return mem, i + 1
        if c == 92:
            if i + 1 >= n:
                raise _Bad
            x, i = p[i + 1], i + 2
        else:
            x, i = c, i + 1
        first = False
        if i + 1 < n and p[i] == 45 and p[i + 1] != 93:
            i += 1
            if p[i] == 92:
                if i + 1 >= n:
                    raise _Bad
                y, i = p[i + 1], i + 2
            else:
                y, i = p[i], i + 1
            if x > y:
                raise _Bad
            mem.update(range(x, y + 1))
        else:
            mem.add(x)


_QSTART = (42, 43, 63, 123)


def _rx_parse(p):
    n, i = len(p), [0]

    def num():
        j = i[0]
        while i[0] < n and 48 <= p[i[0]] <= 57:
            i[0] += 1
        if not 1 <= i[0] - j <= 2:
            raise _Bad
        v = int(bytes(p[j:i[0]]).decode())
        if v > 20:
            raise _Bad
        return v

    def quant():
        c = p[i[0]]
        i[0] += 1
        if c == 42:
            return 0, None
        if c == 43:
            return 1, None
        if c == 63:
            return 0, 1
        lo = num()
        if i[0] < n and p[i[0]] == 125:
            i[0] += 1
            return lo, lo
        if i[0] >= n or p[i[0]] != 44:
            raise _Bad
        i[0] += 1
        if i[0] < n and p[i[0]] == 125:
            i[0] += 1
            return lo, None
        hi = num()
        if i[0] >= n or p[i[0]] != 125 or lo > hi:
            raise _Bad
        i[0] += 1
        return lo, hi

    def alt():
        br = [seq()]
        while i[0] < n and p[i[0]] == 124:
            i[0] += 1
            br.append(seq())
        return ("alt", br)

    def seq():
        items = []
        while i[0] < n and p[i[0]] not in (124, 41):
            if p[i[0]] in _QSTART:
                raise _Bad
            a = atom()
            if i[0] < n and p[i[0]] in _QSTART:
                lo, hi = quant()
                a = ("rep", a, lo, hi)
                if i[0] < n and p[i[0]] in _QSTART:
                    raise _Bad
            items.append(a)
        return ("cat", items)

    def atom():
        c = p[i[0]]
        if c == 40:
            i[0] += 1
            x = alt()
            if i[0] >= n or p[i[0]] != 41:
                raise _Bad
            i[0] += 1
            return x
        if c == 46:
            i[0] += 1
            return ("any",)
        if c == 92:
            if i[0] + 1 >= n:
                raise _Bad
            i[0] += 2
            return ("lit", p[i[0] - 1])
        if c == 91:
            i[0] += 1
            neg = i[0] < n and p[i[0]] == 94
            if neg:
                i[0] += 1
            mem, i[0] = _rx_class(p, i[0])
            return ("cls", frozenset(mem), neg)
        i[0] += 1
        return ("lit", c)
    try:
        x = alt()
        if i[0] != n:
            raise _Bad
        return x
    except _Bad:
        return None


def _rx_brute(pat, text):
    """independent: own tokenizer translating to a Python regex, then re.fullmatch"""
    p = _txt(pat)
    out, depth, j = [], 0, 0
    can_quant = False
    while j < len(p):
        ch = p[j]
        if ch in "*+?{":
            if not can_quant:
                return -1
            if ch == "{":
                m = re.match(r"\{(\d{1,2})(?:(,)(\d{1,2})?)?\}", p[j:])
                if not m:
                    return -1
                a = int(m.group(1))
                b = None if m.group(2) and m.group(3) is None else int(m.group(3)) if m.group(3) else a
                if a > 20 or (b is not None and (b > 20 or a > b)):
                    return -1
                out.append("{%d,%s}" % (a, "" if b is None else b))
                j += m.end()
            else:
                out.append(ch)
                j += 1
            can_quant = False
            continue
        if ch == "(":
            depth += 1
            out.append("(?:")
            can_quant = False
            j += 1
            continue
        if ch == ")":
            depth -= 1
            if depth < 0:
                return -1
            out.append(")")
            can_quant = True
            j += 1
            continue
        if ch == "|":
            out.append("|")
            can_quant = False
            j += 1
            continue
        if ch == "\\":
            if j + 1 >= len(p):
                return -1
            out.append(re.escape(p[j + 1]))
            j += 2
        elif ch == ".":
            out.append(".")
            j += 1
        elif ch == "[":
            k = j + 1
            neg = p[k:k + 1] == "^"
            k += neg
            elems, first, closed = [], k, False
            while k < len(p):
                if p[k] == "]" and k > first:
                    closed = True
                    k += 1
                    break
                if p[k] == "\\":
                    if k + 1 >= len(p):
                        return -1
                    elems.append(("c", p[k + 1]))
                    k += 2
                else:
                    elems.append(("d" if p[k] == "-" else "c", p[k]))
                    k += 1
            if not closed:
                return -1
            chars, q = set(), 0
            while q < len(elems):
                if q + 2 < len(elems) and elems[q + 1][0] == "d":
                    lo, hi = ord(elems[q][1]), ord(elems[q + 2][1])
                    if lo > hi:
                        return -1
                    chars |= set(map(chr, range(lo, hi + 1)))
                    q += 3
                else:
                    chars.add(elems[q][1])
                    q += 1
            body = "".join("\\x%02x" % ord(c) for c in sorted(chars) if ord(c) < 256)
            out.append(("[^" if neg else "[") + body + "]")
            j = k
        else:
            out.append(re.escape(ch))
            j += 1
        can_quant = True
    if depth != 0:
        return -1
    return 1 if re.fullmatch("".join(out), _txt(text), re.DOTALL) else 0


def _rx_gen_node(r, d):
    c = r.random()
    if d <= 0 or c < 0.4:
        k = r.random()
        if k < 0.6:
            return ("lit", r.choice("aabbc"))
        if k < 0.7:
            return ("any",)
        if k < 0.85:
            return ("cls", r.choice(["[ab]", "[^a]", "[a-c]", "[]a]", "[^]]", "[-a]", "[a-]", "[b-c-]", "[\\]]", "[^a-b]", "[.]", "[*+]"]))
        return ("raw", r.choice(["\\*", "\\.", "\\(", "\\{", "\\\\", "\\a", "]", "}", "^", "$", "-", "!"]))
    if c < 0.62:
        return ("cat", [_rx_gen_node(r, d - 1) for _ in range(r.randint(2, 3))])
    if c < 0.78:
        return ("grp", [_rx_gen_node(r, d - 1) if r.random() < 0.85 else ("cat", []) for _ in range(r.randint(1, 3))])
    q = r.choice(["*", "+", "?", "{2}", "{0}", "{1,}", "{0,2}", "{1,3}", "{2,2}", "{02}", "{0,1}"])
    return ("rep", _rx_gen_node(r, d - 1), q)


def _rx_str(x):
    k = x[0]
    if k == "lit":
        return x[1]
    if k == "any":
        return "."
    if k in ("cls", "raw"):
        return x[1]
    if k == "cat":
        return "".join(_rx_str(y) for y in x[1])
    if k == "grp":
        return "(" + "|".join(_rx_str(y) for y in x[1]) + ")"
    inner = x[1]
    s = _rx_str(inner)
    if inner[0] in ("cat", "rep"):
        s = "(" + s + ")"
    return s + x[2]


def _rx_sample(r, x, budget=[0]):
    k = x[0]
    if k == "lit":
        return x[1]
    if k == "any":
        return r.choice("abc.")
    if k == "cls":
        tk = _rx_parse(codes(x[1]))[1][0][1][0]
        good = [chr(v) for v in range(32, 127) if (v in tk[1]) != tk[2]]
        return r.choice(good) if r.random() < 0.85 else r.choice("abc-]")
    if k == "raw":
        return x[1][-1]
    if k == "cat":
        return "".join(_rx_sample(r, y) for y in x[1])
    if k == "grp":
        return _rx_sample(r, r.choice(x[1]))
    q = x[2]
    m = re.fullmatch(r"\{(\d+)(,(\d*))?\}", q)
    if q == "*":
        lo, hi = 0, 3
    elif q == "+":
        lo, hi = 1, 3
    elif q == "?":
        lo, hi = 0, 1
    else:
        lo = int(m.group(1))
        hi = lo if not m.group(2) else (int(m.group(3)) if m.group(3) else lo + 2)
    return "".join(_rx_sample(r, x[1]) for _ in range(r.randint(lo, hi)))


def _gen_rx(r):
    node = _rx_gen_node(r, r.randint(1, 4))
    pat = _rx_str(node)
    text = _rx_sample(r, node)
    if r.random() < 0.7:
        i = r.randrange(len(text) + 1)
        op = r.random()
        if op < 0.4:
            text = text[:i] + r.choice("abc.") + text[i:]
        elif op < 0.7:
            text = text[:i] + text[i + 1:]
        else:
            text = text[:i] + r.choice("abc") + text[i + 1:]
    if r.random() < 0.16:
        i = r.randrange(len(pat) + 1)
        pat = pat[:i] + r.choice(["*", "+", "?", "{", "{2", "{3,1}", "{21}", "(", ")", "[", "\\", "|*", "{,2}", "{1,2,3}", "**", "{x}", "{123}"]) + pat[i:]
    return [S(pat[:40]), S(text[:24])]


@task("w02", [("pat", "[int]"), ("text", "[int]")], "int", """
Match a text against a pattern in a small regular-expression language.
`pat` and `text` are ASCII codes. Return 1 if the pattern matches the whole
text, 0 if it does not, and -1 if the pattern is invalid (whatever the
text is).
Syntax: the whole pattern must be an `alt`:
  alt   := seq ( '|' seq )*
  seq   := piece*                  (a seq may be empty)
  piece := atom quant?
  atom  := '(' alt ')'  |  '.'  |  class  |  '\\' c  |  c
  quant := '*' | '+' | '?' | '{' m '}' | '{' m ',}' | '{' m ',' n '}'
- In an atom, '\\' c is a backslash followed by any character c, standing
  for c itself; a plain c is any character other than ( ) | [ . \\ * + ? {
  (so ']', '}', '^', '$', '-' and '!' are ordinary characters outside a
  class).
- m and n are each one or two decimal digits ("{05}" is fine, "{123}" is
  not), with m <= 20, n <= 20 and m <= n.
- A quantifier needs an atom right before it: a quantifier at the start of
  the pattern, right after '(' or '|', or right after another quantifier
  (as in "a**", "a+?" or "a{2}*") is invalid. A '{' always starts a
  quantifier, so one that is not well formed, such as "a{", "a{,3}",
  "a{2,1}", "a{x}" or "a{1,2,3}", makes the pattern invalid (write "\\{" for a
  literal brace).
- Parentheses must balance; "()" is a valid empty group.
- A backslash that is the last character of the pattern is invalid.
- class: '[', then an optional '^' that makes the class negated, then one
  or more elements up to the closing ']', read like this:
  * An element is a single character, or a backslash followed by any
    character, which stands for that character. A ']' closes the class,
    except where the first element would start (right after '[' or "[^"),
    where it stands for itself.
  * If an element x is followed by '-' and then by a character that is not
    ']', the '-' and the element y that follows it form a range: every
    character whose code is from code(x) to code(y); code(x) > code(y)
    makes the pattern invalid. Otherwise x stands for itself (so a '-' right
    after "[" or "[^", or right before the closing ']', is an ordinary
    member). After a range, reading continues with the next element (so
    "[a-c-e]" holds a, b, c, '-' and e).
  * If the pattern ends before the closing ']', the pattern is invalid.
Meaning: a pattern stands for a set of strings, and it matches the text if
the whole text is in that set.
- c and '\\' c match exactly that one character; '.' matches any one
  character; a class matches any one character in its set of members (a
  negated class: any one character not in it).
- A seq matches the concatenation of strings matched by its pieces in order
  (an empty seq matches only the empty string); an alt matches any string
  matched by one of its seqs; '(' alt ')' matches what the alt matches.
- '*' matches 0 or more repetitions of its atom, '+' 1 or more, '?' 0 or 1,
  {m} exactly m, {m,} m or more, {m,n} from m through n repetitions; each
  repetition may match a different string.
Values: pat length 0 to 40 and text length 0 to 24; codes 32..126.
""", _gen_rx, [
    [S(""), S("")], [S(""), S("a")], [S("|"), S("")], [S("a|"), S("")], [S("()"), S("")], [S("()*"), S("")], [S("(a|)+"), S("aa")],
    [S("*a"), S("a")], [S("(*a)"), S("a")], [S("a|*"), S("a")], [S("a**"), S("aa")], [S("a+?"), S("a")], [S("a{2}*"), S("aa")],
    [S("a{"), S("a")], [S("a{,3}"), S("a")], [S("a{2,1}"), S("a")], [S("a{x}"), S("a")], [S("a{1,2,3}"), S("a")], [S("a{05}"), S("aaaaa")],
    [S("a{123}"), S("a")], [S("a{21}"), S("a")], [S("a{20}"), S("a" * 20)], [S("a{0}"), S("")], [S("a{2,}"), S("aaaa")], [S("a{1,2}"), S("aaa")],
    [S("a}"), S("a}")], [S("^a$"), S("^a$")], [S("^a$"), S("a")], [S("\\"), S("")], [S("a\\{"), S("a{")], [S("(a"), S("a")], [S("a)"), S("a")],
    [S("[]a]+"), S("]a]")], [S("[^]]"), S("]")], [S("[a-]"), S("-")], [S("[a-c-e]"), S("d")], [S("[z-a]"), S("a")], [S("[]"), S("]")],
    [S("."), S(" ")], [S("(ab|a)(bc|c)"), S("abc")], [S("((a|b)*c){2}"), S("abcbbc")], [S("(a*)*b"), S("a" * 23)],
], brute=_rx_brute)
def regex_match(pat, text):
    tree = _rx_parse(pat)
    if tree is None:
        return -1
    t, n = text, len(text)

    def ends(x, st):
        k = x[0]
        if k == "lit":
            return {j + 1 for j in st if j < n and t[j] == x[1]}
        if k == "any":
            return {j + 1 for j in st if j < n}
        if k == "cls":
            return {j + 1 for j in st if j < n and ((t[j] in x[1]) != x[2])}
        if k == "cat":
            for y in x[1]:
                st = ends(y, st)
            return st
        if k == "alt":
            out = set()
            for y in x[1]:
                out |= ends(y, st)
            return out
        _, y, lo, hi = x
        cur = set(st)
        for _ in range(lo):
            cur = ends(y, cur)
        res = set(cur)
        if hi is None:
            front = set(cur)
            while front:
                front = ends(y, front) - res
                res |= front
        else:
            for _ in range(hi - lo):
                cur = ends(y, cur)
                res |= cur
        return res
    return 1 if n in ends(tree, {0}) else 0


# ================================================================ w03 Omaha high-low
def _om_key(cards):
    ranks = sorted((c[0] for c in cards), reverse=True)
    cnt = {}
    for x in ranks:
        cnt[x] = cnt.get(x, 0) + 1
    groups = sorted(cnt.items(), key=lambda kv: (-kv[1], -kv[0]))
    shape = [g[1] for g in groups]
    order = tuple(g[0] for g in groups)
    flush = len(set(c[1] for c in cards)) == 1
    straight = None
    if len(cnt) == 5:
        if ranks[0] - ranks[4] == 4:
            straight = ranks[0]
        elif ranks == [12, 3, 2, 1, 0]:
            straight = 3
    if straight is not None and flush:
        return (8, straight)
    if shape == [4, 1]:
        return (7,) + order
    if shape == [3, 2]:
        return (6,) + order
    if flush:
        return (5,) + tuple(ranks)
    if straight is not None:
        return (4, straight)
    if shape == [3, 1, 1]:
        return (3,) + order
    if shape == [2, 2, 1]:
        return (2,) + order
    if shape == [2, 1, 1, 1]:
        return (1,) + order
    return (0,) + tuple(ranks)


def _omaha_brute(hole, board):
    """independent: numeric scores, index loops, low as a 5-digit number"""
    if len(board) != 5 or len(hole) not in (8, 12, 16, 20, 24):
        return [-2]
    every = hole + board
    if min(every) < 0 or max(every) > 51 or len(set(every)) < len(every):
        return [-2]

    def hiscore(cs):
        rk = sorted([c // 4 for c in cs], reverse=True)
        fl = len({c % 4 for c in cs}) == 1
        cnt = [rk.count(v) for v in range(13)]
        uniq = len(set(rk)) == 5
        st = -1
        if uniq and rk[0] - rk[4] == 4:
            st = rk[0]
        if uniq and rk == [12, 3, 2, 1, 0]:
            st = 3
        bycount = sorted(set(rk), key=lambda v: (cnt[v], v), reverse=True)
        top = max(cnt)
        pairs = sum(1 for v in cnt if v == 2)
        if st >= 0 and fl:
            tb, cat = [st], 8
        elif top == 4:
            tb, cat = bycount, 7
        elif top == 3 and pairs == 1:
            tb, cat = bycount, 6
        elif fl:
            tb, cat = rk, 5
        elif st >= 0:
            tb, cat = [st], 4
        elif top == 3:
            tb, cat = bycount, 3
        elif pairs == 2:
            tb, cat = bycount, 2
        elif pairs == 1:
            tb, cat = bycount, 1
        else:
            tb, cat = rk, 0
        v = cat
        for k in range(5):
            v = v * 16 + (tb[k] + 1 if k < len(tb) else 0)
        return v
    np_ = len(hole) // 4
    his, los = [], []
    for pl in range(np_):
        h = hole[4 * pl:4 * pl + 4]
        bh, bl = -1, None
        for a in range(4):
            for b in range(a + 1, 4):
                for x in range(5):
                    for y in range(x + 1, 5):
                        for z in range(y + 1, 5):
                            cs = [h[a], h[b], board[x], board[y], board[z]]
                            bh = max(bh, hiscore(cs))
                            lv = sorted({1 if c // 4 == 12 else c // 4 + 2 for c in cs}, reverse=True)
                            if len(lv) == 5 and lv[0] <= 8:
                                num = int("".join(map(str, lv)))
                                bl = num if bl is None else min(bl, num)
        his.append(bh)
        los.append(bl)
    out = [i for i in range(np_) if his[i] == max(his)] + [-1]
    q = [v for v in los if v is not None]
    if q:
        out += [i for i in range(np_) if los[i] == min(q)]
    return out


def _gen_omaha(r):
    npl = r.randint(2, 6)
    deck = list(range(52))
    r.shuffle(deck)
    if r.random() < 0.45:  # low-heavy board
        lows = [c for c in deck if c // 4 in (12, 0, 1, 2, 3, 4, 5, 6)]
        board = lows[:r.choice([3, 4, 5])]
        rest = [c for c in deck if c not in board]
        board += rest[:5 - len(board)]
        r.shuffle(board)
        deck = [c for c in deck if c not in board]
    else:
        board, deck = deck[:5], deck[5:]
    hole = deck[:4 * npl]
    if r.random() < 0.3 and npl >= 2:  # mirror player 0's ranks onto player 1 for ties
        used = set(board + hole[:4] + hole[8:])
        mir = []
        for c in hole[:4]:
            opts = [c // 4 * 4 + s for s in range(4) if c // 4 * 4 + s not in used]
            if not opts:
                mir = None
                break
            pick = r.choice(opts)
            used.add(pick)
            mir.append(pick)
        if mir:
            hole[4:8] = mir
    if r.random() < 0.12:
        k = r.random()
        if k < 0.3:
            hole = hole[:-r.randint(1, 3)]
        elif k < 0.5:
            board = board[:4] if r.random() < 0.5 else board + [deck[-1]]
        elif k < 0.75:
            hole[r.randrange(len(hole))] = board[r.randrange(5)]
        elif k < 0.9:
            hole[0] = r.choice([-1, 52])
        else:
            hole = hole[:4]
    return [hole, board]


@task("w03", [("hole", "[int]"), ("board", "[int]")], "[int]", """
Settle a deal of Omaha high-low poker. `hole` holds the players' private
cards, four per player in order (player 0 has hole[0..3], player 1 has
hole[4..7], and so on); `board` holds the five shared cards. A card is an
integer c in 0..51 with rank c / 4 (integer division; 0 = two, 1 = three,
..., 8 = ten, 9 = jack, 10 = queen, 11 = king, 12 = ace) and suit c % 4.
Return [-2] if the input is invalid: the length of hole is not 8, 12, 16, 20
or 24 (2 to 6 players), board does not have exactly 5 cards, some card is
outside 0..51, or some card appears more than once among all the cards.
Otherwise return the high winners, then the value -1, then the low winners,
each list being player numbers in increasing order.
A usable hand of a player consists of EXACTLY two of that player's four hole
cards and EXACTLY three of the five board cards (so 6 * 10 = 60 usable
hands).
High: each player's high hand is their best usable hand by these
categories, where a hand belongs to the first that applies, from highest
to lowest:
  8 straight flush: a straight whose five suits are all equal.
  7 four of a kind: four ranks equal.
  6 full house: three ranks equal and the other two equal.
  5 flush: all five suits equal.
  4 straight: five different consecutive ranks (such as 5-6-7-8-9), or
    exactly ace, two, three, four, five (the ace is low only here; no
    wrap-around such as king-ace-two-three-four).
  3 three of a kind.   2 two pair.   1 one pair.   0 high card.
A higher category is better. Within a category compare, using the order
two < three < ... < king < ace (suits never break ties): straight flush and
straight by the highest card (ace-two-three-four-five is five-high, the
lowest); four of a kind by the four's rank, then the fifth card; full house
by the three's rank, then the pair's; flush and high card by all five ranks
in descending order, one by one; three of a kind by its rank, then the
other two ranks in descending order; two pair by the higher pair, the lower
pair, then the fifth card; one pair by the pair, then the other three ranks
in descending order. The high winners are all players whose high hand is
the best (equal best hands share).
Low: a usable hand qualifies for low if its five cards have five different
ranks, all among ace, two, three, ..., eight, where the ace counts as 1.
Straights and flushes do not matter for low. To compare two qualifying low
hands, sort each one's five values (ace = 1) in descending order and compare
them one by one; the first smaller value is better (8-5-4-3-2 beats
8-6-3-2-1, and 7-6-5-4-3 beats 8-4-3-2-1). A player's low hand is their best
qualifying usable hand, if they have any. The low winners are all players
whose low hand is the best among the players that have one; if no player has
a qualifying low hand, the low list is empty.
Values: hole length 0 to 26 and board length 0 to 7; each card between -1
and 52.
""", _gen_omaha, [
    [[48, 49, 0, 4, 50, 51, 1, 5], [8, 12, 16, 44, 40]], [[0, 1, 2, 3, 4, 5, 6, 7], [48, 49, 50, 8, 9]],
    [[51, 47, 2, 3, 50, 46, 6, 7], [43, 39, 35, 13, 14]], [[51, 50, 0, 4, 49, 48, 1, 5], [8, 12, 13, 41, 42]],
    [[0, 1, 2, 3], [4, 5, 6, 7, 8]], [[0, 1, 2, 3, 4, 5, 6], [8, 9, 10, 11, 12]], [[0, 1, 2, 3, 4, 5, 6, 7], [8, 9, 10, 11]],
    [[0, 1, 2, 3, 4, 5, 6, 7], [0, 9, 10, 11, 12]], [[0, 1, 2, 3, 4, 5, 6, 52], [8, 9, 10, 11, 12]],
    [[36, 37, 32, 33, 38, 39, 34, 35], [40, 44, 48, 16, 20]], [[40, 41, 20, 24, 42, 43, 21, 25], [44, 45, 46, 0, 4]],
    [[48, 4, 8, 12, 49, 5, 9, 13, 50, 6, 10, 14], [0, 1, 2, 16, 20]],
], brute=_omaha_brute)
def omaha_hilo(hole, board):
    if len(hole) % 4 or not 8 <= len(hole) <= 24 or len(board) != 5:
        return [-2]
    allc = hole + board
    if any(not 0 <= c <= 51 for c in allc) or len(set(allc)) != len(allc):
        return [-2]
    hi, lo = [], []
    for p in range(len(hole) // 4):
        mine = hole[4 * p:4 * p + 4]
        bh, bl = None, None
        for h2 in itertools.combinations(mine, 2):
            for b3 in itertools.combinations(board, 3):
                cs = [(c // 4, c % 4) for c in h2 + b3]
                k = _om_key(cs)
                if bh is None or k > bh:
                    bh = k
                lv = [1 if rk == 12 else rk + 2 for rk, _ in cs]
                if len(set(lv)) == 5 and max(lv) <= 8:
                    key = sorted(lv, reverse=True)
                    if bl is None or key < bl:
                        bl = key
        hi.append(bh)
        lo.append(bl)
    best = max(hi)
    out = [i for i, k in enumerate(hi) if k == best] + [-1]
    q = [k for k in lo if k is not None]
    if q:
        out += [i for i, k in enumerate(lo) if k == min(q)]
    return out


# ================================================================ w04 tokenizer
_KW = {"if", "else", "while", "for", "return", "fn", "let"}
_OPS = ["<<=", ">>=", "...", "==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "+=", "-=", "*=", "/=", "++", "--", "->", "::"] + list("+-*/%=<>!&|^~(){}[];,.:")


def _isd(c):
    return 48 <= c <= 57


def _ishex(c):
    return 48 <= c <= 57 or 65 <= c <= 70 or 97 <= c <= 102


def _isw(c):
    return 48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122 or c == 95


def tok_scan_dec(s, i):
    """s[i] is a digit; return end of the longest D starting at i"""
    n, j = len(s), i + 1
    while j < n:
        if _isd(s[j]):
            j += 1
        elif s[j] == 95 and j + 1 < n and _isd(s[j + 1]):
            j += 2
        else:
            break
    return j


def _tok_brute(s):
    """independent: regular expressions for each token class"""
    t = _txt(s)
    n, i, out = len(t), 0, []
    D = r"[0-9](?:_?[0-9])*"
    HEX = re.compile(r"0[xX][0-9a-fA-F](?:_?[0-9a-fA-F])*")
    FL = re.compile(D + r"(?:\." + D + r"(?:[eE][+-]?" + D + r")?|[eE][+-]?" + D + r")")
    DEC = re.compile(D)
    ID = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
    OPR = re.compile("|".join(re.escape(o) for o in sorted(_OPS, key=len, reverse=True)))
    STR = re.compile(r'"(?:[^"\\\n\r]|\\[ntr0\\"]|\\x[0-9a-fA-F]{2})*')
    while i < n:
        c = t[i]
        if c in " \t\n\r":
            i += 1
        elif t.startswith("//", i):
            j = t.find("\n", i)
            i = n if j < 0 else j
        elif t.startswith("/*", i):
            depth = 1
            for m in re.finditer(r"/\*|\*/", t[i + 2:]):
                depth += 1 if m.group() == "/*" else -1
                if depth == 0:
                    end = i + 2 + m.end()
                    break
            if depth:
                return [-1, i]
            i = end
        elif c == '"':
            j = STR.match(t, i).end()
            if j < n and t[j] == '"':
                out.append(5000 + j + 1 - i)
                i = j + 1
            elif j >= n or (t[j] == "\\" and j == n - 1):
                return [-1, i]
            else:
                return [-1, j]
        elif "0" <= c <= "9":
            cands = [(m.end(), kd) for rx, kd in ((HEX, 3), (FL, 4), (DEC, 3)) for m in [rx.match(t, i)] if m]
            e, kd = max(cands, key=lambda z: z[0])
            if e < n and re.match(r"\w", t[e]) and t[e].isascii():
                return [-1, i]
            if not HEX.match(t, i) or HEX.match(t, i).end() != e:
                ip = DEC.match(t, i).group().replace("_", "")
                if len(ip) > 1 and ip[0] == "0":
                    return [-1, i]
            out.append(kd * 1000 + e - i)
            i = e
        elif ID.match(t, i):
            w = ID.match(t, i).group()
            out.append((2 if w in _KW else 1) * 1000 + len(w))
            i += len(w)
        elif OPR.match(t, i):
            out.append(6000 + len(OPR.match(t, i).group()))
            i += len(OPR.match(t, i).group())
        else:
            return [-1, i]
    return out


_TOK_PIECES = {
    "id": ["x", "foo", "_a1", "iff", "If", "letx", "fn_", "A_b_C", "z9"],
    "kw": ["if", "else", "while", "for", "return", "fn", "let"],
    "num": ["0", "7", "42", "1_000", "0x1F", "0X_1", "0xff_ff", "0x", "0xg", "3.14", "1e5", "1E+5", "2.5e-3", "1_0.0_1", "0.5", "00",
            "007", "0_1", "1__0", "1_", "1.", "1.e5", "1e", "1e+", "12abc", "0e5", "00.5", "1..2", "1...2", "9_9.9_9e9_9", "1.2.3", "0x1.5",
            "08", "0.0", "5_5e0_5"],
    "str": ['""', '"ab"', '"a\\nb"', '"\\t\\r\\0\\\\\\""', '"\\x41"', '"\\x4"', '"\\xZZ"', '"\\q"', '"abc', '"a\nb"', '"\\', '"\\x4g"', '"a\\"'],
    "cm": ["// hi\n", "//x", "/* c */", "/* /* n */ */", "/* /* */", "/*/", "/**/", "/* // */", "/* \"x */"],
    "op": ["<<=", ">>=", "...", "==", "!=", "->", "::", "+", "-", "/", "/=", "*", "(", ")", "{", "}", ";", ",", ".", ":", "&", "&&", "|", "^", "~",
           "!", "<", ">", "=", "++", "--", "..", "+=", "<<", "->>"],
    "bad": ["@", "#", "$", "`", "'", "?", "\\", "\x01", "\x7f"],
}


_TOK_OK = {
    "num": ["0", "7", "42", "1_000", "0x1F", "0xff_ff", "3.14", "1e5", "1E+5", "2.5e-3", "1_0.0_1", "0.5", "0e5", "1.2.3", "0x1.5", "0.0",
            "5_5e0_5", "9_9.9_9e9_9", "1..2", "1...2", "1.", "1.e5"],
    "str": ['""', '"ab"', '"a\\nb"', '"\\t\\r\\0\\\\\\""', '"\\x41"', '"x\\x7e y"'],
    "cm": ["// hi\n", "/* c */", "/* /* n */ */", "/**/", "/* // */", "/* \"x */", "/*/ */"],
}


def _gen_tok(r):
    clean = r.random() < 0.5
    parts = []
    for _ in range(r.randint(0, 10)):
        k = r.choices(["id", "kw", "num", "str", "cm", "op", "bad"], [4, 2, 5, 3, 2, 5, 0 if clean else 0.4])[0]
        pool = _TOK_OK.get(k, _TOK_PIECES[k]) if clean else _TOK_PIECES[k]
        parts.append(r.choice(pool))
        if r.random() < (0.9 if clean else 0.6):
            parts.append(r.choice([" ", " ", "\t", "\n", "\r\n", "  "]))
    return [S("".join(parts)[:120])]


@task("w04", [("s", "[int]")], "[int]", """
Tokenize source code of a small language. `s` is the text as ASCII codes.
On success return one value per token, in order: 1000 * kind + length,
where length is the number of characters of the token's text and kind is
1 identifier, 2 keyword, 3 integer, 4 float, 5 string, 6 operator. With no
tokens return []. On error return [-1, p], where p is the index in s (given
below) of the first error met while scanning from left to right.
Scanning starts at index 0 and repeats until the end of the text, each time
looking at the text at the current position:
- Space, tab (9), LF (10) or CR (13): skipped.
- "//": a line comment; skip up to, but not including, the next LF (or to
  the end of the text).
- "/*": a block comment, which may nest. Skip forward from just after the
  "/*" with a depth that starts at 1: at each position, "/*" adds 1 and
  both characters are skipped, "*/" subtracts 1 and both are skipped, and
  any other character is skipped alone. The comment ends when the depth
  reaches 0. If the text ends first, it is an error at the index of the
  comment's opening '/'. (So "/*/" does not close itself.) Comments and
  whitespace produce no tokens.
- A letter (A-Z, a-z) or '_': an identifier, the longest run of letters,
  digits and '_' starting there. If it is exactly one of the words
  if else while for return fn let, it is a keyword instead.
- A digit: a number (rules below).
- '"': a string (rules below).
- Otherwise: the longest operator from this list that starts there:
    <<=  >>=  ...
    ==  !=  <=  >=  &&  ||  <<  >>  +=  -=  *=  /=  ++  --  ->  ::
    +  -  *  /  %  =  <  >  !  &  |  ^  ~  (  )  {  }  [  ]  ;  ,  .  :
  Comments are recognized before operators, so "//" and "/*" always start
  comments. If no operator starts there, it is an error at that index.
Numbers. Write D for: a digit, followed by any number of further digits,
each of which may be preceded by a single '_' (so 12 and 1_000 are D; D never
ends with '_' and never has two '_' in a row). The number forms are:
  hexadecimal integer: '0', then 'x' or 'X', then a hex digit (0-9, a-f,
    A-F), then any number of further hex digits, each of which may be
    preceded by a single '_';
  float: D '.' D, optionally followed by an exponent; or D followed by an
    exponent. An exponent is 'e' or 'E', then an optional '+' or '-', then D;
  decimal integer: D.
At a digit, take the longest text, starting there, that has one of these
forms (D alone always fits at least the one digit). The number is then an
error, at the index of its first character, if (a) the character right
after it is a letter, a digit or '_'; or (b) it is not a hexadecimal
integer, and its first D (the whole number for a decimal integer, the part
before the '.' or the exponent for a float) has two or more digits and
starts with '0' (underscores are not digits: "0_1" and "00.5" are errors,
"0", "0.5" and "0e5" are fine). Hexadecimal digits, fractions and exponents
may have leading zeros. Hexadecimal and decimal integers have kind 3,
floats kind 4. For example "1." is the integer 1 then the operator ".",
"1.e5" is 1, "." and the identifier e5, and ".5" is "." then 5.
Strings. A string starts at '"' and ends at the next '"' that is not part of
an escape. Inside it a backslash must begin one of the escapes \\n \\t \\r
\\0 \\\\ \\" or \\x followed by exactly two hex digits, and LF and CR may not
appear. Reading the string from left to right, the first problem met is the
error: a LF or CR inside the string is an error at its index; a backslash
that does not begin a valid escape is an error at the backslash's index,
except that a backslash that is the last character of the text, or the text
ending before the closing '"', is an unterminated string: an error at the
index of the opening '"'. A string's length counts both quotes and its
escapes as written.
Values: length 0 to 120; codes 0..127.
""", _gen_tok, [
    [S("")], [S("   \n")], [S("if x")], [S("iff")], [S("1_000")], [S("1__0")], [S("1_")], [S("0x")], [S("0x1F")], [S("0x1g")], [S("0X_1")],
    [S("007")], [S("0")], [S("0_1")], [S("00.5")], [S("0.5")], [S("0e5")], [S("1.")], [S("1.e5")], [S(".5")], [S("1..2")], [S("1...2")],
    [S("1e")], [S("1e+5")], [S("12abc")], [S("a<<=b>>=c")], [S("/*/")], [S("/* /* */")], [S("/* /* */ */x")], [S("//c\nx")],
    [S('"\\x41"')], [S('"\\x4"')], [S('"\\q"')], [S('"abc')], [S('"a\nb"')], [S('"\\')], [S('"a\\"')], [S("@")], [S("a @")],
    [S("x/=y//z")], [S("a->b::c")], [S("1.2.3")], [S("0x1.5")], [S("let fn = 0;")], [S("'a'")], [S("/**/")],
], brute=_tok_brute)
def tokenize(s):
    n, i, out = len(s), 0, []
    while i < n:
        c = s[i]
        if c in (32, 9, 10, 13):
            i += 1
            continue
        if c == 47 and i + 1 < n and s[i + 1] == 47:
            while i < n and s[i] != 10:
                i += 1
            continue
        if c == 47 and i + 1 < n and s[i + 1] == 42:
            depth, j = 1, i + 2
            while depth:
                if j >= n:
                    return [-1, i]
                if j + 1 < n and s[j] == 47 and s[j + 1] == 42:
                    depth, j = depth + 1, j + 2
                elif j + 1 < n and s[j] == 42 and s[j + 1] == 47:
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            i = j
            continue
        if c == 95 or 65 <= c <= 90 or 97 <= c <= 122:
            j = i
            while j < n and _isw(s[j]):
                j += 1
            out.append((2 if _txt(s[i:j]) in _KW else 1) * 1000 + j - i)
            i = j
            continue
        if _isd(c):
            kind, e = 3, tok_scan_dec(s, i)
            ishex = False
            if c == 48 and i + 2 < n and s[i + 1] in (120, 88) and _ishex(s[i + 2]):
                j = i + 3
                while j < n:
                    if _ishex(s[j]):
                        j += 1
                    elif s[j] == 95 and j + 1 < n and _ishex(s[j + 1]):
                        j += 2
                    else:
                        break
                e, ishex = j, True
            else:
                ip = e
                f = e
                if f + 1 < n and s[f] == 46 and _isd(s[f + 1]):
                    f = tok_scan_dec(s, f + 1)
                if f < n and s[f] in (101, 69):
                    k = f + 1
                    if k < n and s[k] in (43, 45):
                        k += 1
                    if k < n and _isd(s[k]):
                        f = tok_scan_dec(s, k)
                if f > e:
                    kind, e = 4, f
                digits = [x for x in s[i:ip] if x != 95]
                if len(digits) > 1 and digits[0] == 48:
                    return [-1, i]
            if e < n and _isw(s[e]):
                return [-1, i]
            out.append(kind * 1000 + e - i)
            i = e
            continue
        if c == 34:
            j = i + 1
            while True:
                if j >= n:
                    return [-1, i]
                d = s[j]
                if d == 34:
                    break
                if d in (10, 13):
                    return [-1, j]
                if d == 92:
                    if j + 1 >= n:
                        return [-1, i]
                    e2 = s[j + 1]
                    if e2 in (110, 116, 114, 48, 92, 34):
                        j += 2
                    elif e2 == 120 and j + 3 < n and _ishex(s[j + 2]) and _ishex(s[j + 3]):
                        j += 4
                    else:
                        return [-1, j]
                else:
                    j += 1
            out.append(5000 + j + 1 - i)
            i = j + 1
            continue
        for op in _OPS:
            if _txt(s[i:i + len(op)]) == op:
                out.append(6000 + len(op))
                i += len(op)
                break
        else:
            return [-1, i]
    return out


# ================================================================ w05 hyphenation wrap
def _wrap_brute(s, width):
    """independent: build the real lines as strings"""
    t = _txt(s)
    lines = []
    for para in t.split("\n"):
        out = []
        line = ""
        for raw in para.split(" "):
            word = raw.replace("~", "")
            if not word:
                continue
            # break points as printed offsets
            bps = sorted({len(raw[:m.start()].replace("~", "")) for m in re.finditer("~", raw)} - {0, len(word)})
            rest, base = word, 0
            while True:
                if line and len(line) + 1 + len(rest) <= width:
                    line += " " + rest
                    break
                if not line and len(rest) <= width:
                    line = rest
                    break
                prefix = (line + " ") if line else ""
                cands = [b for b in bps if base < b < base + len(rest) and len(prefix) + (b - base) + 1 <= width]
                if cands:
                    b = cands[-1]
                    out.append((prefix + rest[:b - base] + "-", 1))
                    rest, base, line = rest[b - base:], b, ""
                    continue
                if line:
                    out.append((line, 0))
                    line = ""
                    continue
                out.append((rest[:width], 2))
                rest, base = rest[width:], base + width
        if line:
            out.append((line, 0))
        if not out:
            out.append(("", 0))
        lines += out
    for ln, k in lines:
        assert len(ln) <= width
    return [10 * len(ln) + k for ln, k in lines]


def _gen_wrap(r):
    width = r.choice([1, 2, 3, 5, 6, 8, 10, 12, 15, r.randint(1, 20), r.randint(5, 40)])
    words = []
    for _ in range(r.randint(0, 14)):
        L = r.choice([1, 2, 3, 4, 6, 8, r.randint(1, 15)])
        w = ""
        for _ in range(L):
            if r.random() < 0.25:
                w += "~" * r.choice([1, 1, 1, 2])
            w += r.choice("abcdefgh-")
        if r.random() < 0.15:
            w += "~"
        if r.random() < 0.05:
            w = "~" * r.randint(1, 3)
        words.append(w)
    t = ""
    for w in words:
        t += w + r.choice([" ", " ", " ", "  ", "\n", " \n "]) if r.random() < 0.95 else w + "\n\n"
    if r.random() < 0.5:
        t = t.rstrip(" \n") if r.random() < 0.8 else t
    if r.random() < 0.08:
        t = " " + t
    return [S(t[:120]), width]


@task("w05", [("s", "[int]"), ("width", "int")], "[int]", """
Wrap text into lines of at most `width` characters, using soft hyphens.
`s` is the text as ASCII codes (only LF, code 10, and codes 32..126 occur).
Return one value per output line, in order: 10 * (length of the line) +
kind, where kind is 1 if the line ends with an inserted hyphen, 2 if the
line is a forced split (step 5 below), and 0 otherwise.
Paragraphs and words:
- s is split at every LF into paragraphs (so k LFs give k + 1 paragraphs,
  some of which may be empty). Each paragraph is wrapped separately and its
  lines are output in order; a paragraph that has no words, or whose words
  are all ignored (see below), gives exactly one line of length 0 (value 0).
- Within a paragraph, a word is a maximal run of characters other than
  space. The character '~' is a soft-hyphen mark: it is never printed, and
  the printed word is the word with every '~' removed. A word whose printed
  word is empty is ignored. A break point of a word is a position between
  two consecutive printed characters where at least one '~' stood in the
  word (so a '~' at the start or end of a word gives no break point). Only
  these positions are break points; '-' is an ordinary printed character.
Wrapping a paragraph: keep a current line, initially empty. For each word in
order, let r be the part of its printed word still to be placed (initially
all of it), and repeat:
  1. If the current line is not empty and its length + 1 + len(r) <= width,
     append a space and r to it; the word is done.
  2. If the current line is empty and len(r) <= width, the line becomes r;
     the word is done.
  3. Otherwise try a hyphen break (before considering a new line): among the
     word's break points strictly inside r, choose the one giving the
     longest first part p of r such that p and a hyphen still fit, that is
     length + 1 + len(p) + 1 <= width on a non-empty line, or
     len(p) + 1 <= width on an empty line. If there is one, append to the
     line a space (only if the line is not empty), then p, then '-'; output
     the line with kind 1; start a new empty line; let r be the rest of r
     after p; go back to step 1.
  4. Otherwise, if the current line is not empty, output it with kind 0,
     start a new empty line, and go back to step 1 (same r).
  5. Otherwise (the line is empty and r is longer than width), output the
     first width characters of r as a line with kind 2, let r be the rest,
     and go back to step 1.
At the end of the paragraph, output the current line with kind 0 if it is
not empty.
Values: s length 0 to 120; 1 <= width <= 40.
""", _gen_wrap, [
    [S(""), 5], [S("\n"), 5], [S("ab"), 1], [S("abc"), 2], [S("a~b"), 2], [S("a~b"), 1], [S("~ab~"), 2], [S("~~~"), 3], [S("ab~cd"), 3],
    [S("xx ab~cd"), 6], [S("xx ab~cd"), 5], [S("xx ab~~cd"), 4], [S("x abcd~efgh"), 8], [S("a-b-c-d"), 3], [S("abc~de~fgh~ij"), 6],
    [S("ab cd\n\nef"), 5], [S("  ab   cd  "), 5], [S("abcdefghij"), 3], [S("abcde~fghij"), 4], [S("a b c d e f"), 3], [S("hello wor~ld"), 9],
    [S("hello wor~ld"), 10], [S("hello wor~ld"), 11], [S("ab~c~d~e"), 3],
], brute=_wrap_brute)
def hyphen_wrap(s, width):
    out = []
    paras, cur = [], []
    for c in s:
        if c == 10:
            paras.append(cur)
            cur = []
        else:
            cur.append(c)
    paras.append(cur)
    for p in paras:
        words, w = [], []
        for c in p + [32]:
            if c == 32:
                if w:
                    words.append(w)
                w = []
            else:
                w.append(c)
        lines, L = [], 0  # L: current line length, 0 = empty
        for w in words:
            printed, bps, pending = [], set(), False
            for c in w:
                if c == 126:
                    pending = pending or bool(printed)
                else:
                    if pending:
                        bps.add(len(printed))
                        pending = False
                    printed.append(c)
            n = len(printed)
            if not n:
                continue
            off = 0
            while True:
                rem = n - off
                if L and L + 1 + rem <= width:
                    L += 1 + rem
                    break
                if not L and rem <= width:
                    L = rem
                    break
                pre = L + 1 if L else 0
                ok = [k for k in bps if off < k < n and pre + (k - off) + 1 <= width]
                if ok:
                    k = max(ok)
                    lines.append(10 * (pre + (k - off) + 1) + 1)
                    L, off = 0, k
                elif L:
                    lines.append(10 * L)
                    L = 0
                else:
                    lines.append(10 * width + 2)
                    off += width
        if L:
            lines.append(10 * L)
        out += lines or [0]
    return out


# ================================================================ w06 calculator program
class _CErr(Exception):
    def __init__(self, code):
        self.code = code


def _ctok(s):
    t, i, out = _txt(s), 0, []
    while i < len(t):
        c = t[i]
        if c == " ":
            i += 1
        elif "0" <= c <= "9":
            j = i
            while j < len(t) and "0" <= t[j] <= "9":
                j += 1
            out.append(("n", int(t[i:j])))
            i = j
        elif "a" <= c <= "z":
            out.append(("v", c))
            i += 1
        elif t[i:i + 2] in ("**", "<<", ">>"):
            out.append(("o", t[i:i + 2]))
            i += 2
        elif c in "+-*/%&|^~=;()":
            out.append(("o", c))
            i += 1
        else:
            raise _CErr(1)
    return out


def _cparse(toks):
    pos = [0]

    def pk(k=0):
        q = pos[0] + k
        return toks[q] if q < len(toks) else ("e", None)

    def isop(o):
        return pk() == ("o", o)

    def left(sub, ops):
        def f():
            x = sub()
            while pk()[0] == "o" and pk()[1] in ops:
                op = pk()[1]
                pos[0] += 1
                x = (op, x, sub())
            return x
        return f

    def unary():
        if pk()[0] == "o" and pk()[1] in ("-", "~"):
            op = pk()[1]
            pos[0] += 1
            return ("u" + op, unary())
        return power()

    def power():
        x = primary()
        if isop("**"):
            pos[0] += 1
            return ("**", x, unary())
        return x

    def primary():
        t = pk()
        if t[0] == "n":
            pos[0] += 1
            return ("num", t[1])
        if t[0] == "v":
            pos[0] += 1
            return ("var", t[1])
        if t == ("o", "("):
            pos[0] += 1
            x = expr()
            if not isop(")"):
                raise _CErr(1)
            pos[0] += 1
            return x
        raise _CErr(1)
    product = left(unary, ("*", "/", "%"))
    sm = left(product, ("+", "-"))
    shift = left(sm, ("<<", ">>"))
    band = left(shift, ("&",))
    bxor = left(band, ("^",))
    expr = left(bxor, ("|",))
    stmts = []
    while True:
        if pk()[0] == "v" and pk(1) == ("o", "="):
            name = pk()[1]
            pos[0] += 2
            stmts.append(("set", name, expr()))
        else:
            stmts.append(("expr", expr()))
        if isop(";"):
            pos[0] += 1
            continue
        break
    if pos[0] != len(toks):
        raise _CErr(1)
    return stmts


def _cc(v):
    if not I64_MIN <= v <= I64_MAX:
        raise _CErr(3)
    return v


def _cev(x, env):
    k = x[0]
    if k == "num":
        return _cc(x[1])
    if k == "var":
        if x[1] not in env:
            raise _CErr(6)
        return env[x[1]]
    if k == "u-":
        return _cc(-_cev(x[1], env))
    if k == "u~":
        return ~_cev(x[1], env)
    a = _cev(x[1], env)
    b = _cev(x[2], env)
    if k == "+":
        return _cc(a + b)
    if k == "-":
        return _cc(a - b)
    if k == "*":
        return _cc(a * b)
    if k in ("/", "%"):
        if b == 0:
            raise _CErr(2)
        r = a % abs(b)
        return r if k == "%" else _cc((a - r) // b)
    if k == "&":
        return a & b
    if k == "|":
        return a | b
    if k == "^":
        return a ^ b
    if k in ("<<", ">>"):
        if not 0 <= b <= 63:
            raise _CErr(5)
        return _cc(a << b) if k == "<<" else a >> b
    if b < 0:
        raise _CErr(4)
    if a in (0, 1, -1):
        return 1 if b == 0 else a if a != -1 else (1 if b % 2 == 0 else -1)
    if b > 64:
        raise _CErr(3)
    return _cc(a ** b)


def _calc_brute(s):
    """independent: Pratt parser with binding powers; 64-bit arithmetic done by hand"""
    t = _txt(s)
    toks, pos = [], 0
    rx = re.compile(r" *(?:([0-9]+)|([a-z])|(\*\*|<<|>>|[-+*/%&|^~=;()]))")
    while pos < len(t):
        m = rx.match(t, pos)
        if not m or m.end() == pos:
            if t[pos:].strip(" ") == "":
                break
            return [1, 0]
        toks.append(("N", int(m.group(1))) if m.group(1) else ("V", m.group(2)) if m.group(2) else ("O", m.group(3)))
        pos = m.end()
    if t[pos:].strip(" ") != "":
        return [1, 0]
    BP = {"|": 1, "^": 2, "&": 3, "<<": 4, ">>": 4, "+": 5, "-": 5, "*": 6, "/": 6, "%": 6}
    p = [0]

    class Bad(Exception):
        pass

    def peek(k=0):
        return toks[p[0] + k] if p[0] + k < len(toks) else ("E", None)

    def E(c):
        raise _CErr(c)

    def fit(v):
        return v if -(1 << 63) <= v <= (1 << 63) - 1 else E(3)

    def operand():  # primary with optional ** (right side at unary level)
        t0 = peek()
        p[0] += 1
        if t0[0] == "N":
            v = t0[1]
            node = lambda env: fit(v)
        elif t0[0] == "V":
            nm = t0[1]
            node = lambda env: env[nm] if nm in env else E(6)
        elif t0 == ("O", "("):
            node = parse(0)
            if peek() != ("O", ")"):
                raise Bad
            p[0] += 1
        else:
            raise Bad
        if peek() == ("O", "**"):
            p[0] += 1
            rhs = prefix()
            return lambda env, a=node, b=rhs: power(a(env), b(env))
        return node

    def power(a, b):
        if b < 0:
            E(4)
        res = 1
        for _ in range(b):
            res *= a
            if abs(res) > (1 << 63):
                E(3)
            if res in (0, 1) and a in (0, 1):
                break
            if a == -1:
                res = 1 if b % 2 == 0 else -1
                break
        return fit(res)

    def prefix():
        t0 = peek()
        if t0 in (("O", "-"), ("O", "~")):
            p[0] += 1
            inner = prefix()
            if t0[1] == "-":
                return lambda env: fit(-inner(env))
            return lambda env: -inner(env) - 1
        return operand()

    def binop(o, a, b):
        if o == "+":
            return fit(a + b)
        if o == "-":
            return fit(a - b)
        if o == "*":
            return fit(a * b)
        if o in "/%":
            if b == 0:
                E(2)
            q = (a - (a % abs(b))) // b
            return a % abs(b) if o == "%" else fit(q)
        if o in ("<<", ">>"):
            if b < 0 or b > 63:
                E(5)
            return fit(a * 2 ** b) if o == "<<" else a // 2 ** b
        U = 1 << 64
        ua, ub = a % U, b % U
        r = {"&": ua & ub, "|": ua | ub, "^": ua ^ ub}[o]
        return r - U if r >= 1 << 63 else r

    def parse(minbp):
        left = prefix()
        while peek()[0] == "O" and peek()[1] in BP and BP[peek()[1]] >= minbp:
            o = peek()[1]
            p[0] += 1
            right = parse(BP[o] + 1)
            left = (lambda o, x, y: lambda env: binop(o, x(env), y(env)))(o, left, right)
        return left
    prog = []
    try:
        while True:
            if peek()[0] == "V" and peek(1) == ("O", "="):
                nm = peek()[1]
                p[0] += 2
                prog.append((nm, parse(0)))
            else:
                prog.append((None, parse(0)))
            if peek() == ("O", ";"):
                p[0] += 1
                continue
            break
        if p[0] != len(toks):
            raise Bad
    except Bad:
        return [1, 0]
    env, val = {}, 0
    try:
        for nm, f in prog:
            val = f(env)
            if nm:
                env[nm] = val
    except _CErr as e:
        return [e.code, 0]
    return [0, val]


def _gen_calc(r):
    def num():
        c = r.random()
        if c < 0.5:
            return str(r.randint(0, 9))
        if c < 0.7:
            return str(r.randint(0, 100))
        return r.choice(["9223372036854775807", "9223372036854775808", "4611686018427387904", "3037000500", "63", "64", "62", "65", "0", "007",
                         "4294967296", "2", "1"])

    def e(d, vs):
        if d <= 0 or r.random() < 0.25:
            return r.choice(vs) if vs and r.random() < 0.35 else (r.choice("xyz") if r.random() < 0.04 else num())
        c = r.random()
        if c < 0.12:
            return r.choice(["-", "~", "- ", "--", "-~"]) + e(d - 1, vs)
        if c < 0.22:
            return "(" + e(d - 1, vs) + ")"
        if c < 0.35:
            return r.choice(["2", "-2", "3", "(-2)", "1", "-1", "(-1)", "0", "10", "(-3)"]) + "**" + r.choice(
                ["0", "1", "2", "62", "63", "64", "65", "-1", "40", "3**2", "100000000000", "-2"])
        op = r.choice(["+", "-", "*", "/", "%", "&", "|", "^", "<<", ">>", " / ", " % ", "<<", ">>"])
        rhs = e(d - 1, vs) if op.strip() not in ("<<", ">>") or r.random() < 0.3 else r.choice(["0", "1", "62", "63", "64", "-1", "3"])
        return e(d - 1, vs) + op + rhs
    stmts, vs = [], []
    for _ in range(r.randint(1, 4)):
        if r.random() < 0.55:
            v = r.choice("abc")
            stmts.append(v + " = " + e(r.randint(0, 3), vs))
            vs.append(v)
        else:
            stmts.append(e(r.randint(0, 4), vs))
    s = "; ".join(stmts)
    if r.random() < 0.12 and s:
        i = r.randrange(len(s) + 1)
        s = s[:i] + r.choice(["(", ")", ";", "=", "ab", "*", "**", "<", "!", "1 2", "a=b="]) + s[i:]
    if r.random() < 0.04:
        s = r.choice(["", ";", "a=1;", "a = 1; b = a + 1; b * 2", "a = a", "-2**2", "2**-1", "2**3**2", "(-2)**63", "-2**63", "(-2)**64",
                      "7/-2", "7%-2", "-7/2", "-7%-2", "(-9223372036854775807-1)/-1", "(-9223372036854775807-1)%-1", "1<<63", "-1<<63",
                      "1<<64", "-8>>1", "-1>>63", "~0", "5&-2", "a", "x=1;x"])
    return [S(s[:120])]


@task("w06", [("s", "[int]")], "[int]", """
Run a tiny calculator program over signed 64-bit integers. `s` is the
program as ASCII codes. Return [0, value], where value is the value of the
last statement, or [code, 0] on error.
Tokens: numbers (one or more digits 0-9, leading zeros allowed, any
length), variable names (one lowercase letter a-z; two letters in a row are
two separate names), the operators ** << >> + - * / % & | ^ ~ = ; and the
parentheses ( ). A two-character operator is taken whenever possible, so
"**" is one token. Spaces (code 32) may appear between tokens and at either
end; any other character is a syntax error.
Grammar:
  program := stmt ( ';' stmt )*
  stmt    := name '=' expr  |  expr
  expr    := xor ( '|' xor )*
  xor     := and ( '^' and )*
  and     := shift ( '&' shift )*
  shift   := sum ( ('<<' | '>>') sum )*
  sum     := product ( ('+' | '-') product )*
  product := unary ( ('*' | '/' | '%') unary )*
  unary   := ('-' | '~') unary  |  power
  power   := primary ( '**' unary )?
  primary := number | name | '(' expr ')'
So binary operators group to the left, except **, which groups to the right
(2 ** 3 ** 2 is 2 ** 9), binds tighter than a unary operator written before
it (-2 ** 2 is -(2 ** 2) = -4), and may have a unary operator on its right
(2 ** -1 is 2 ** (-1)). A statement is an assignment exactly when it starts
with a name followed by '='. Empty statements are not allowed (so a ';' at
the end is a syntax error), and "a = b = 1" is a syntax error.
Semantics: the statements run in order. An assignment evaluates its
expression and then stores the result in the variable; its value is that
result. Reading a variable that has not been assigned by an earlier
statement is an error. In every binary operation the left operand is
evaluated completely, then the right one, then the operation's own checks
are made (in the order listed for that operator below).
- + - * and unary -: an error if the result is outside -2^63 .. 2^63 - 1.
- / and %: error if the right operand b is 0. Otherwise they use Euclidean
  division: a % b is the r with 0 <= r < |b| such that a = b * q + r for a
  whole number q, and a / b is that q. So 7 / -2 = -3 and 7 % -2 = 1,
  -7 / 2 = -4 and -7 % 2 = 1, -7 / -2 = 4 and -7 % -2 = 1. a / b is an error
  if q is outside the range (only -2^63 / -1); a % b never overflows (so
  -2^63 % -1 = 0).
- & | ^ ~ act on the 64-bit two's-complement bit patterns (~x = -x - 1) and
  never fail.
- a << b and a >> b: an error if b is not in 0..63; then a << b is
  a * 2^b, an error if outside the range; a >> b is floor(a / 2^b).
- a ** b: an error if b < 0; otherwise a multiplied by itself b times
  (a ** 0 = 1, including 0 ** 0), an error if the final result is outside
  the range (only the final result matters: (-2) ** 63 is fine).
- A number literal greater than 2^63 - 1 is an error when evaluated.
Error codes: 1 syntax (reported whenever the program does not follow the
grammar, even if evaluating would also fail); 2 division by zero; 3 overflow
(result or literal out of range); 4 negative exponent; 5 shift amount
outside 0..63; 6 reading an unassigned variable. Report the first error met
in evaluation order.
Values: length 0 to 120; codes 0..127.
""", _gen_calc, [
    [S("")], [S(";")], [S("a=1;")], [S("a = 1; b = a + 1; b * 2")], [S("a = a")], [S("a")], [S("x=1;x")], [S("-2**2")], [S("2**-1")],
    [S("2**3**2")], [S("(-2)**63")], [S("-2**63")], [S("(-2)**64")], [S("2**63")], [S("0**0")], [S("(-1)**9223372036854775807")],
    [S("7/-2")], [S("7%-2")], [S("-7/2")], [S("-7%2")], [S("-7/-2")], [S("-7%-2")], [S("(-9223372036854775807-1)/-1")],
    [S("(-9223372036854775807-1)%-1")], [S("1<<63")], [S("-1<<63")], [S("1<<64")], [S("1<<-1")], [S("-8>>1")], [S("-1>>63")], [S("~0")],
    [S("5&-2")], [S("5^3|8")], [S("1+2&3")], [S("a = b = 1")], [S("ab")], [S("a=1;b=2;ab")], [S("1/0+x")], [S("x+1/0")],
    [S("9223372036854775808*0")], [S("-~-~3")], [S("~-2**2")], [S("2 ** 2 ** -1")], [S("3 * * 2")], [S("1;;2")],
], brute=_calc_brute)
def calc_program(s):
    try:
        prog = _cparse(_ctok(s))
    except _CErr:
        return [1, 0]
    env, val = {}, 0
    try:
        for st in prog:
            if st[0] == "set":
                val = _cev(st[2], env)
                env[st[1]] = val
            else:
                val = _cev(st[1], env)
    except _CErr as e:
        return [e.code, 0]
    return [0, val]


# ================================================================ w07 order book
_OB_ARGS = {1: 3, 2: 2, 3: 1, 4: 2, 5: 3}


def _ob_split(ops):
    cmds, i = [], 0
    while i < len(ops):
        o = ops[i]
        if o not in _OB_ARGS or i + _OB_ARGS[o] >= len(ops):
            return None
        cmds.append(ops[i:i + _OB_ARGS[o] + 1])
        i += _OB_ARGS[o] + 1
    return cmds


def _ob_brute(ops):
    """independent: one flat list of resting orders, best chosen with min() every time"""
    cmds = _ob_split(ops)
    if cmds is None:
        return [-1]
    book = []  # dicts: id, side, price, qty, prio
    clock = [0]
    nid = 0
    T = Q = V = 0
    st = []

    def tick():
        clock[0] += 1
        return clock[0]
    for c in cmds:
        o = c[0]
        if o in (1, 2, 5):
            side = c[1]
            price = c[2] if o != 2 else None
            qty = c[3] if o != 2 else c[2]
            okp = o == 2 or 1 <= price <= 10 ** 6
            if side not in (0, 1) or not 1 <= qty <= 10 ** 9 or not okp:
                st.append(0)
                continue
            if o == 2 and not any(b["side"] != side for b in book):
                st.append(0)
                continue
            nid += 1
            st.append(1)
            while qty > 0:
                opp = [b for b in book if b["side"] != side]
                if side == 0:
                    opp = [b for b in opp if price is None or b["price"] <= price]
                    best = min(opp, key=lambda b: (b["price"], b["prio"]), default=None)
                else:
                    opp = [b for b in opp if price is None or b["price"] >= price]
                    best = min(opp, key=lambda b: (-b["price"], b["prio"]), default=None)
                if best is None:
                    break
                q = min(qty, best["qty"])
                T, Q, V = T + 1, Q + q, V + q * best["price"]
                qty -= q
                best["qty"] -= q
                if best["qty"] == 0:
                    book.remove(best)
            if o == 1 and qty > 0:
                book.append({"id": nid, "side": side, "price": price, "qty": qty, "prio": tick()})
        elif o == 3:
            hit = [b for b in book if b["id"] == c[1]]
            if hit:
                book.remove(hit[0])
            st.append(1 if hit else 0)
        else:
            hit = [b for b in book if b["id"] == c[1]]
            if not hit or not 1 <= c[2] <= 10 ** 9:
                st.append(0)
                continue
            b = hit[0]
            if c[2] > b["qty"]:
                b["prio"] = tick()
            b["qty"] = c[2]
            st.append(1)
    bids = [b["price"] for b in book if b["side"] == 0]
    asks = [b["price"] for b in book if b["side"] == 1]
    return [T, Q, V, max(bids, default=0), min(asks, default=0), sum(b["qty"] for b in book if b["side"] == 0),
            sum(b["qty"] for b in book if b["side"] == 1)] + st


def _gen_ob(r):
    ops, nacc = [], 0
    for _ in range(r.randint(0, 28)):
        c = r.random()
        side = r.choice([0, 1]) if r.random() < 0.95 else r.choice([2, -1])
        price = r.choice([98, 99, 100, 100, 101, 102]) if r.random() < 0.93 else r.choice([0, 10 ** 6, 10 ** 6 + 1, -5])
        qty = r.randint(1, 20) if r.random() < 0.92 else r.choice([0, -3, 10 ** 9, 10 ** 9 + 1])
        if c < 0.45:
            ops += [1, side, price, qty]
            nacc += 1
        elif c < 0.55:
            ops += [2, side, qty]
            nacc += 1
        elif c < 0.65:
            ops += [5, side, price, qty]
            nacc += 1
        elif c < 0.8:
            ops += [3, r.randint(0, nacc + 1)]
        else:
            ops += [4, r.randint(0, nacc + 1), r.choice([r.randint(1, 25), 0, 1, 10 ** 9 + 1])]
        if len(ops) > 116:
            break
    if r.random() < 0.07:
        if ops and r.random() < 0.5:
            ops = ops[:-1]
        else:
            ops.insert(r.randrange(len(ops) + 1), r.choice([0, 6, 9, -1]))
    return [ops[:120]]


@task("w07", [("ops", "[int]")], "[int]", """
Run a limit order book. `ops` is a flat list of commands; each is an
opcode followed by its arguments:
  1 side price qty    LIMIT order
  2 side qty          MARKET order
  3 id                CANCEL
  4 id qty            MODIFY
  5 side price qty    IOC (immediate-or-cancel) order
side is 0 for buy and 1 for sell. If ops cannot be split from the start into
such commands (an unknown opcode where an opcode is expected, or a command
cut off by the end of the list), return [-1]. Otherwise process the commands
in order and return
  [T, Q, V, B, A, BQ, AQ] followed by one status per command,
where T is the number of trades, Q the total quantity traded, V the total
value traded (the sum of price * quantity over all trades), B the highest
price among resting buy orders at the end (0 if none), A the lowest price
among resting sell orders at the end (0 if none), BQ and AQ the total
remaining quantity of resting buy and resting sell orders at the end, and a
status is 1 if the command was accepted, 0 if it was rejected (a rejected
command changes nothing).
Rules:
- LIMIT, MARKET and IOC orders are rejected if side is not 0 or 1, if qty
  is not in 1..10^9, or (LIMIT and IOC only) if price is not in 1..10^6. A
  MARKET order is also rejected if no resting orders are on the opposite
  side. Every accepted order gets the next id: 1 for the first accepted
  order, 2 for the second, and so on (CANCEL and MODIFY never get ids, and
  rejected orders do not use one).
- Matching: an accepted buy order trades with resting sell orders as long as
  it has quantity left and the best resting sell order can trade with it.
  The best resting sell order is the one with the lowest price, and among
  equal prices the one with the earliest priority. A LIMIT or IOC buy can
  trade with it only if its price is at most the buy's price; a MARKET buy
  always can. Each trade is for the smaller of the two remaining quantities,
  at the resting order's price, and reduces both; a resting order whose
  remaining quantity reaches 0 leaves the book. Accepted sell orders work
  the same way against resting buy orders, where the best resting buy order
  has the highest price (then earliest priority) and a LIMIT or IOC sell
  can trade only at a price at least its own price.
- After matching, any rest of a LIMIT order stays in the book as a resting
  order with its price and the newest priority; any rest of a MARKET or IOC
  order is dropped.
- CANCEL id removes the resting order with that id; it is rejected if no
  resting order has that id (for example the id was never given, the order
  was filled or cancelled, or it was a MARKET or IOC order).
- MODIFY id qty is rejected if no resting order has that id or if qty is
  not in 1..10^9. Otherwise the order's remaining quantity becomes qty: if
  qty is less than the remaining quantity before, the order keeps its
  priority; if more, it gets the newest priority; if equal, nothing changes
  (still accepted). A MODIFY never causes trades.
Priority is the order in which orders entered the book; "the newest
priority" means later than every other order in the book.
Values: length 0 to 120; every value between -10^10 and 10^10.
""", _gen_ob, [
    [[]], [[3, 1]], [[2, 0, 5]], [[1, 0, 100, 5, 2, 1, 3]], [[1, 0, 100, 5, 1, 1, 99, 3]], [[1, 0, 100, 5, 1, 1, 101, 3]],
    [[1, 1, 100, 5, 1, 1, 100, 5, 1, 0, 100, 7]], [[1, 1, 100, 5, 1, 1, 100, 5, 4, 1, 6, 1, 0, 100, 7]],
    [[1, 1, 100, 5, 1, 1, 100, 5, 4, 1, 4, 1, 0, 100, 7]], [[1, 1, 100, 5, 4, 1, 5, 4, 1, 0, 3, 1, 3, 2]], [[1, 1, 101, 5, 1, 1, 100, 5, 2, 0, 7]],
    [[5, 0, 100, 5, 3, 1]], [[1, 1, 100, 5, 5, 0, 101, 9, 3, 2]], [[1, 0, 0, 5, 1, 0, 1000001, 5, 1, 2, 100, 5, 1, 0, 100, 0, 1, 0, 100, 1]],
    [[1, 0, 100, 1000000000, 1, 1, 1000000, 1000000000]], [[1, 0, 1000000, 1000000000, 1, 1, 1, 1000000000]], [[6]], [[1, 0, 100]],
    [[1, 0, 100, 5, 4, 1, 0]], [[1, 0, 100, 5, 1, 0, 101, 5, 1, 0, 99, 5, 2, 1, 12]],
], brute=_ob_brute)
def order_book(ops):
    cmds = _ob_split(ops)
    if cmds is None:
        return [-1]
    levels = [{}, {}]  # side -> price -> list of [prio, id, qty]
    where = {}  # id -> (side, price)
    seq = [0]
    T = Q = V = 0
    nid = 0
    st = []

    def best(side):
        ps = levels[side]
        if not ps:
            return None
        return max(ps) if side == 0 else min(ps)

    def add(side, price, oid, qty):
        seq[0] += 1
        levels[side].setdefault(price, []).append([seq[0], oid, qty])
        where[oid] = (side, price)

    def find(oid):
        if oid not in where:
            return None
        side, price = where[oid]
        lst = levels[side][price]
        for k, e in enumerate(lst):
            if e[1] == oid:
                return side, price, lst, k
        return None

    for c in cmds:
        o = c[0]
        if o in (1, 2, 5):
            if o == 2:
                side, price, qty = c[1], None, c[2]
            else:
                side, price, qty = c[1], c[2], c[3]
            if side not in (0, 1) or not 1 <= qty <= 10 ** 9 or (price is not None and not 1 <= price <= 10 ** 6):
                st.append(0)
                continue
            opp = 1 - side
            if o == 2 and not levels[opp]:
                st.append(0)
                continue
            nid += 1
            st.append(1)
            while qty > 0:
                bp = best(opp)
                if bp is None or (price is not None and (bp > price if side == 0 else bp < price)):
                    break
                lst = levels[opp][bp]
                e = lst[0]
                q = min(qty, e[2])
                T, Q, V = T + 1, Q + q, V + q * bp
                qty -= q
                e[2] -= q
                if e[2] == 0:
                    lst.pop(0)
                    del where[e[1]]
                    if not lst:
                        del levels[opp][bp]
            if o == 1 and qty > 0:
                add(side, price, nid, qty)
        elif o == 3:
            f = find(c[1])
            if f is None:
                st.append(0)
                continue
            side, price, lst, k = f
            lst.pop(k)
            del where[c[1]]
            if not lst:
                del levels[side][price]
            st.append(1)
        else:
            f = find(c[1])
            if f is None or not 1 <= c[2] <= 10 ** 9:
                st.append(0)
                continue
            side, price, lst, k = f
            if c[2] > lst[k][2]:
                lst.pop(k)
                add(side, price, c[1], c[2])
            else:
                lst[k][2] = c[2]
            st.append(1)
    tot = [sum(e[2] for lst in levels[s].values() for e in lst) for s in (0, 1)]
    return [T, Q, V, best(0) or 0, best(1) or 0, tot[0], tot[1]] + st


# ================================================================ w08 ISBN
def _isbn_brute(s):
    """independent: regular expressions and weighted sums written differently"""
    x = _txt(s)
    m = re.match(r"(ISBN-10 |ISBN-13 |ISBN )?", x)
    label, body = m.group(1), x[m.end():]
    if not re.fullmatch(r"[0-9X]+(?:([- ])[0-9X]+(?:\1[0-9X]+)*)?", body):
        return -1
    groups = re.split(r"[- ]", body)
    t = "".join(groups)
    if not (re.fullmatch(r"[0-9]{9}[0-9X]", t) or re.fullmatch(r"[0-9]{13}", t)):
        return -1
    if len(groups) > 1:
        if len(t) == 10 and (len(groups) != 4 or len(groups[-1]) != 1):
            return -1
        if len(t) == 13 and (len(groups) != 5 or len(groups[0]) != 3 or len(groups[-1]) != 1):
            return -1
    if (label == "ISBN-10 " and len(t) != 10) or (label == "ISBN-13 " and len(t) != 13):
        return -4
    if len(t) == 13:
        if t[:3] not in ("978", "979"):
            return -3
        if sum(int(c) * w for c, w in zip(t, [1, 3] * 7)) % 10:
            return -2
        return int(t)
    vals = [10 if c == "X" else int(c) for c in t]
    if sum(v * (10 - k) for k, v in enumerate(vals)) % 11:
        return -2
    core = "978" + t[:9]
    chk = (-sum(int(c) * w for c, w in zip(core, [1, 3] * 6))) % 10
    return int(core + str(chk))


def _gen_isbn(r):
    k = r.random()
    if k < 0.5:  # ISBN-10
        d = [r.randint(0, 9) for _ in range(9)]
        c = (-sum(v * (10 - i) for i, v in enumerate(d))) % 11
        t = "".join(map(str, d)) + ("X" if c == 10 else str(c))
        if r.random() < 0.3:
            t = t[:9] + "X"
        sizes = None
        if r.random() < 0.6:
            a = r.randint(1, 5)
            b = r.randint(1, 8 - a)
            sizes = [a, b, 9 - a - b, 1]
            if r.random() < 0.1:
                sizes = r.choice([[3, 6, 1], [1, 2, 3, 3, 1], [1, 2, 5, 2], [4, 5, 1]])
    else:
        pre = r.choice(["978", "979", "978", "979", "977", "123"])
        d = [int(x) for x in pre] + [r.randint(0, 9) for _ in range(9)]
        c = (-sum(v * (1 if i % 2 == 0 else 3) for i, v in enumerate(d))) % 10
        t = "".join(map(str, d)) + str(c)
        sizes = None
        if r.random() < 0.6:
            a = r.randint(1, 5)
            b = r.randint(1, 8 - a)
            sizes = [3, a, b, 9 - a - b, 1]
            if r.random() < 0.1:
                sizes = r.choice([[4, 2, 3, 3, 1], [3, 9, 1], [3, 1, 2, 4, 2, 1], [3, 2, 3, 3, 2]])
    if r.random() < 0.25:  # corrupt a digit or transpose
        i = r.randrange(len(t) - 1)
        if r.random() < 0.5:
            t = t[:i] + str((int(t[i]) + r.randint(1, 9)) % 10 if t[i].isdigit() else 3) + t[i + 1:]
        else:
            t = t[:i] + t[i + 1] + t[i] + t[i + 2:]
    if sizes and sum(sizes) == len(t):
        parts, q = [], 0
        for sz in sizes:
            parts.append(t[q:q + sz])
            q += sz
        sep = r.choice(["-", "-", " "])
        body = sep.join(parts)
        if r.random() < 0.08:
            body = body.replace(sep, r.choice(["--", "- ", " -"]), 1) if r.random() < 0.6 else sep + body
    else:
        body = t
    if r.random() < 0.3:
        body = r.choice(["ISBN ", "ISBN-10 ", "ISBN-13 ", "ISBN", "ISBN: ", "isbn "]) + body
    if r.random() < 0.06:
        body = r.choice(["", "ISBN ", "123456789", "12345678901234", "x", "0-306-40615-2 ", "0306406152x"])
    return [S(body[:30])]


@task("w08", [("s", "[int]")], "int", """
Convert an ISBN to its 13-digit form. `s` is ASCII codes. Return the
ISBN-13 as a number, or a negative error code. The checks are made in this
order and the first one that fails gives the result: -1 bad format, -4 label
mismatch, -3 bad prefix, -2 bad check digit.
Format (-1):
- s may start with one of the labels "ISBN ", "ISBN-10 " or "ISBN-13 "
  (exactly these characters, each ending with one space). If it does, the
  label is removed; what remains (or all of s, if there is no label) is the
  body.
- The body contains only digits, the letter 'X' (uppercase only), hyphens
  '-' and spaces. Hyphens and spaces are separators; a body may use one
  kind of separator but not both, a separator may not be the first or last
  character of the body, and two separators may not be next to each other.
- Removing the separators leaves a string t that must have 10 characters
  (an ISBN-10) or 13 characters (an ISBN-13). 'X' may appear only as the
  last character of a 10-character t.
- If the body has any separators, it must have exactly 4 groups (3
  separators) for an ISBN-10, the last group being a single character; or
  exactly 5 groups for an ISBN-13, the first group being 3 characters and the
  last group a single character.
Label (-4): the label "ISBN-10 " requires an ISBN-10 and "ISBN-13 " an
ISBN-13; "ISBN " (or no label) allows either.
Prefix (-3): an ISBN-13 must start with 978 or 979.
Check digit (-2):
- ISBN-10 with characters d1..d10 ('X' counts as 10): 10*d1 + 9*d2 + 8*d3
  + ... + 2*d9 + 1*d10 must be divisible by 11.
- ISBN-13 with digits d1..d13: d1 + 3*d2 + d3 + 3*d4 + ... + 3*d12 + d13
  (weights alternate 1 and 3, starting with 1) must be divisible by 10.
Result: an ISBN-13 is returned as the number its 13 digits spell. An ISBN-10 is
converted: take "978" followed by its first nine characters, append the one
digit (0..9) that makes the ISBN-13 check above hold, and return the number
these 13 digits spell.
Values: length 0 to 30; codes 0..127.
""", _gen_isbn, [
    [S("")], [S("ISBN ")], [S("0306406152")], [S("0-306-40615-2")], [S("0 306 40615 2")], [S("0-306 40615-2")], [S("-0306406152")],
    [S("0-306-40615-2-")], [S("0--306-40615-2")], [S("0-30640615-2")], [S("0-306-4061-52")], [S("080442957X")], [S("080442957x")],
    [S("X804429570")], [S("9780306406157")], [S("978-0-306-40615-7")], [S("97-80-306-40615-7")], [S("978-0-306-406157")],
    [S("9780306406158")], [S("9770306406157")], [S("ISBN-10 9780306406157")], [S("ISBN-13 0306406152")], [S("ISBN-13 0306406153")],
    [S("ISBN-10 0306406152")], [S("ISBN 0306406152")], [S("ISBN0306406152")], [S("ISBN:0306406152")], [S("0306406153")],
    [S("979-10-90636-07-1")], [S("ISBN-13 9770306406157")], [S("ISBN-10 977030640615")],
], brute=_isbn_brute)
def isbn13(s):
    x = _txt(s)
    for lab in ("ISBN-10 ", "ISBN-13 ", "ISBN "):
        if x.startswith(lab):
            label, body = lab, x[len(lab):]
            break
    else:
        label, body = None, x
    if not body or any(ch not in "0123456789X- " for ch in body):
        return -1
    seps = {ch for ch in body if ch in "- "}
    if len(seps) > 1 or body[0] in "- " or body[-1] in "- ":
        return -1
    if any(body[k] in "- " and body[k + 1] in "- " for k in range(len(body) - 1)):
        return -1
    groups = body.split(seps.pop()) if seps else [body]
    t = "".join(groups)
    if len(t) not in (10, 13) or "X" in t[:-1] or (len(t) == 13 and "X" in t):
        return -1
    if len(groups) > 1:
        if len(t) == 10 and not (len(groups) == 4 and len(groups[3]) == 1):
            return -1
        if len(t) == 13 and not (len(groups) == 5 and len(groups[0]) == 3 and len(groups[4]) == 1):
            return -1
    if (label == "ISBN-10 " and len(t) != 10) or (label == "ISBN-13 " and len(t) != 13):
        return -4
    if len(t) == 13:
        if t[:3] not in ("978", "979"):
            return -3
        if sum(int(t[k]) * (3 if k % 2 else 1) for k in range(13)) % 10:
            return -2
        return int(t)
    if sum((10 - k) * (10 if t[k] == "X" else int(t[k])) for k in range(10)) % 11:
        return -2
    u = "978" + t[:9]
    c = (10 - sum(int(u[k]) * (3 if k % 2 else 1) for k in range(12)) % 10) % 10
    return int(u + str(c))
