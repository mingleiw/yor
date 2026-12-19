"""Very-hard dev set: long, rule-heavy function-level tasks (v01-v08)."""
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


# ================================================================ v01 cron
_CR_LIMIT = 36525 * 1440 - 1
_MONN = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
_DOWN = ["SUN", "MON", "TUE", "WED", "THU", "FRI", "SAT"]
# (lowest value, highest value accepted for V/W, maximum used by * and V/N, names, value of first name)
_CRF = [(0, 59, 59, None, 0), (0, 23, 23, None, 0), (1, 31, 31, None, 0), (1, 12, 12, _MONN, 1), (0, 7, 6, _DOWN, 0)]


def _days_from_civil(y, m, d):
    y -= m <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (m + (-3 if m > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    return era * 146097 + doe - 719468


def _civil_from_days(z):
    z += 719468
    era = z // 146097
    doe = z - era * 146097
    yoe = (doe - doe // 1460 + doe // 36524 - doe // 146096) // 365
    y = yoe + era * 400
    doy = doe - (365 * yoe + yoe // 4 - yoe // 100)
    mp = (5 * doy + 2) // 153
    d = doy - (153 * mp + 2) // 5 + 1
    m = mp + (3 if mp < 10 else -9)
    return y + (m <= 2), m, d


_E2000 = _days_from_civil(2000, 1, 1)


def _cron_val(tok, f):
    lo, hi, mx, names, off = _CRF[f]
    if tok and all("0" <= c <= "9" for c in tok):
        v = int(tok)
        return v if lo <= v <= hi else None
    if names and tok in names:
        return names.index(tok) + off
    return None


def _cron_parse(s):
    for c in s:
        if not (c == 32 or 48 <= c <= 57 or 65 <= c <= 90 or c in (42, 44, 45, 47)):
            return None
    parts = [p for p in _txt(s).split(" ") if p]
    if len(parts) != 5:
        return None
    sets, star = [], []
    for f, p in enumerate(parts):
        lo, hi, mx, names, off = _CRF[f]
        vals = set()
        for item in p.split(","):
            if item.count("/") > 1:
                return None
            step, base = 1, item
            if "/" in item:
                base, st = item.split("/")
                if not st or not all("0" <= c <= "9" for c in st):
                    return None
                step = int(st)
                if step < 1:
                    return None
            if base == "*":
                a, b = lo, mx
            elif "-" in base:
                x, y = base.split("-", 1)
                a, b = _cron_val(x, f), _cron_val(y, f)
            else:
                a = _cron_val(base, f)
                b = mx if "/" in item else a
            if a is None or b is None or a > b:
                return None
            for v in range(a, b + 1, step):
                vals.add(0 if (f == 4 and v == 7) else v)
        sets.append(vals)
        star.append(p[0] == "*")
    return sets, star


def _cron_parse2(s):
    """independent parser: regex based"""
    t = _txt(s)
    if not re.fullmatch(r"[0-9A-Z*,/ \-]*", t):
        return None
    fields = re.split(r" +", t.strip(" "))
    if len(fields) != 5 or fields == [""] * 5:
        return None
    rng = [(0, 59, 59), (0, 23, 23), (1, 31, 31), (1, 12, 12), (0, 7, 6)]
    nm = [{}, {}, {}, {n: i + 1 for i, n in enumerate(_MONN)}, {n: i for i, n in enumerate(_DOWN)}]
    out = []
    for k, fld in enumerate(fields):
        lo, hi, top = rng[k]

        def value(tok):
            if re.fullmatch(r"[0-9]+", tok):
                v = int(tok)
                if v < lo or v > hi:
                    raise ValueError
                return v
            if tok in nm[k]:
                return nm[k][tok]
            raise ValueError
        acc = set()
        for it in fld.split(","):
            m = re.fullmatch(r"(?:(\*)|([0-9A-Z]+)(?:-([0-9A-Z]+))?)(?:/([0-9]+))?", it)
            if not m:
                return None
            try:
                if m.group(1):
                    first, last = lo, top
                else:
                    first = value(m.group(2))
                    if m.group(3) is not None:
                        last = value(m.group(3))
                    elif m.group(4) is not None:
                        last = top
                    else:
                        last = first
            except ValueError:
                return None
            stp = int(m.group(4)) if m.group(4) is not None else 1
            if stp == 0 or first > last:
                return None
            v = first
            while v <= last:
                acc.add(v % 7 if k == 4 else v)
                v += stp
        out.append(acc)
    return out, fields[2].startswith("*"), fields[4].startswith("*")


def _cron_brute(expr, start):
    P = _cron_parse2(expr)
    if P is None:
        return -2
    (mins, hrs, doms, mons, dows), sd, sw = P
    base = datetime.datetime(2000, 1, 1)
    st = base + datetime.timedelta(minutes=start)
    for y in range(st.year, 2100):
        for m in sorted(mons):
            if datetime.date(y, m, 1) < datetime.date(st.year, st.month, 1):
                continue
            for d in range(1, 32):
                try:
                    dt = datetime.date(y, m, d)
                except ValueError:
                    break
                if dt < st.date():
                    continue
                a, b = d in doms, (dt.weekday() + 1) % 7 in dows
                ok = (a and b) if (sd or sw) else (a or b)
                if not ok:
                    continue
                for h in sorted(hrs):
                    for mi in sorted(mins):
                        t = int((datetime.datetime(y, m, d, h, mi) - base).total_seconds()) // 60
                        if t > start:
                            return t
    return -1


def _cr_field(r, f):
    lo, hi, mx, names, off = _CRF[f]
    top = hi if f == 4 else mx

    def val(x):
        if names and r.random() < 0.3 and not (f == 4 and x == 7):
            return names[x - off]
        if r.random() < 0.06:
            return "0" * r.randint(1, 22) + str(x)
        return str(x)

    def step():
        return str(r.choice([1, 2, 3, 4, 5, 7, 10, 15, 30, r.randint(1, 70)]))

    def item():
        c = r.random()
        if c < 0.18:
            return "*"
        if c < 0.32:
            return "*/" + step()
        if c < 0.55:
            return val(r.randint(lo, top))
        a = r.randint(lo, top)
        b = r.randint(a, top)
        if c < 0.75:
            return val(a) + "-" + val(b)
        if c < 0.9:
            return val(a) + "-" + val(b) + "/" + step()
        a = r.randint(lo, mx)
        return val(a) + "/" + step()
    k = 1 if r.random() < 0.65 else r.randint(2, 3)
    return ",".join(item() for _ in range(k))


_CR_BAD = ["60", "24", "32", "0", "13", "8", "5-3", "*/0", "7/2", "*-5", "5-*", "1-2-3", "/5", "5/", "*/MON", "mon",
           "MON", "JAN", "1,,2", ",1", "1,", "1//2", "SUN-SAT/0", "FOO", "#", "*/ 2", "1-"]


def _gen_cron(r):
    fields = [_cr_field(r, f) for f in range(5)]
    c = r.random()
    if c < 0.25:  # day-of-month and day-of-week both restricted
        fields[2] = _cr_field(r, 2).lstrip("*") or "13"
        fields[4] = _cr_field(r, 4).lstrip("*") or "5"
        if fields[2].startswith("/"):
            fields[2] = "1" + fields[2]
        if fields[4].startswith("/"):
            fields[4] = "1" + fields[4]
    elif c < 0.4:
        fields[0] = r.choice(["0", "30", "*/15", "59"])
        fields[1] = r.choice(["0", "12", "23", "*/6", "9-17"])
    if r.random() < 0.3:
        fields[3] = r.choice(["2", "FEB", "2,4", "4,6,9,11", "*", "12", "1", "JAN-MAR", "*/5"])
        fields[2] = r.choice(["29", "30", "31", "28-31", "*", "1", "15", "31", "30,31"])
    seps = [" "] * 4
    for i in range(4):
        if r.random() < 0.1:
            seps[i] = " " * r.randint(2, 3)
    s = fields[0] + "".join(seps[i] + fields[i + 1] for i in range(4))
    if r.random() < 0.08:
        s = " " * r.randint(1, 2) + s + " " * r.randint(0, 2)
    if r.random() < 0.3:  # make it invalid (usually)
        k = r.random()
        if k < 0.55:
            i = r.randrange(5)
            fields[i] = r.choice(_CR_BAD) if r.random() < 0.7 else fields[i] + "," + r.choice(_CR_BAD)
            s = " ".join(fields)
        elif k < 0.7:
            s = " ".join(fields[:4]) if r.random() < 0.5 else " ".join(fields + ["*"])
        elif k < 0.85:
            i = r.randrange(len(s) + 1)
            s = s[:i] + r.choice(["\t", "x", ",", "-", "/", "?", "a"]) + s[i:]
        else:
            s = s.lower()
    st = r.random()
    if st < 0.45:
        start = r.randint(0, _CR_LIMIT)
    elif st < 0.65:
        start = _CR_LIMIT - r.randint(0, 2000000)
    elif st < 0.85:
        start = r.randint(0, 36524) * 1440 - r.choice([1, 0, 1, 60])
        start = max(0, start)
    else:
        start = r.choice([0, _CR_LIMIT, _CR_LIMIT - 1, r.randint(0, 3000000)])
    return [S(s[:80]), start]


@task("v01", [("expr", "[int]"), ("start", "int")], "int", """
Find the next time matched by a cron expression. `expr` is the expression as
ASCII codes; `start` is a time given as the number of minutes since
2000-01-01 00:00. Return the smallest time t > start (again in minutes since
2000-01-01 00:00) that the expression matches, provided t <= 52595999
(which is 2099-12-31 23:59). Return -1 if there is no such t, and -2 if the
expression is invalid (an invalid expression returns -2 whatever start is).

Calendar: Gregorian, no time zones or daylight saving, every day has 1440
minutes. A year is a leap year if it is divisible by 4, except years
divisible by 100 that are not divisible by 400. 2000-01-01 was a Saturday.

Syntax:
- No character other than spaces (code 32), digits 0-9, uppercase letters
  A-Z and the four symbols * , - / may appear anywhere.
- The expression is exactly five fields separated by one or more spaces;
  spaces may also appear before the first field and after the last.
- The fields are, in order: minute (0-59), hour (0-23), day of month
  (1-31), month (1-12), day of week (0-7, where 0 and 7 both mean Sunday,
  1 Monday, ..., 6 Saturday).
- A field is a list of one or more items separated by single commas (no
  empty items). An item is exactly one of these forms:
    *        every value from the field's minimum to its maximum
    V        the single value V
    V-W      the values V through W (V must not be greater than W)
    */N      the values min, min+N, min+2N, ... not above the maximum
    V-W/N    the values V, V+N, V+2N, ... not above W (V <= W required)
    V/N      the same as V-M/N where M is the field's maximum
  The field minimums and maximums used by * and V/N are 0..59, 0..23,
  1..31, 1..12, and 0..6 for day of week. So in the day-of-week field *
  and */N stop at 6, and 7/N is invalid (7 is greater than the maximum 6),
  but V and W may be 7 in the forms V, V-W and V-W/N, as in 5-7 meaning
  Friday, Saturday, Sunday (and 5-7/2 meaning Friday and Sunday).
- V and W are either one or more decimal digits (leading zeros allowed,
  any number of digits) whose value lies in the field's range (0-7 for day
  of week), or, in the month field only, one of the names JAN FEB MAR APR
  MAY JUN JUL AUG SEP OCT NOV DEC (meaning 1-12), or, in the day-of-week
  field only, one of SUN MON TUE WED THU FRI SAT (meaning 0-6). Names are
  uppercase only and may be used anywhere V or W may.
- N is one or more decimal digits (leading zeros allowed, any number of
  digits) with value at least 1; N may be larger than the field's range.
- Anything else is invalid, for example: a wrong number of fields, an
  empty item, a value out of range, V greater than W, N equal to 0, a name
  in the wrong field, two '/' in one item, or forms such as *-5, 5-*,
  1-2-3, /5, 5/ or */MON.
After expansion, the day-of-week value 7 counts as 0 (Sunday).

Matching: a time matches if its minute is among the minute field's values,
its hour among the hour field's, its month among the month field's, and its
day matches. Call the day-of-month field or the day-of-week field a star
field if its first character is '*' (so *, */2 and *,5 are star fields). If
neither of these two fields is a star field, the day matches when its day
of month is among the day-of-month values OR its day of week is among the
day-of-week values. Otherwise the day matches when both are (AND).
Values: expr length 0 to 80, codes 0..127; 0 <= start <= 52595999.
""", _gen_cron, [
    [S("* * * * *"), 0], [S("* * * * *"), _CR_LIMIT], [S("* * * * *"), _CR_LIMIT - 1], [S("0 0 1 1 *"), 0],
    [S("0 0 29 2 *"), 0], [S("0 0 29 2 *"), 50000000], [S("0 0 30 2 *"), 0], [S("0 0 31 4,6,9,11 *"), 0],
    [S("0 12 13 * 5"), 0], [S("0 12 13 * */7"), 0], [S("0 12 */1 * 5"), 0], [S("0 0 * * 7"), 0], [S("0 0 * * 5-7"), 1440],
    [S("0 0 * * 7/1"), 0], [S("0 0 * * SUN/2"), 0], [S("30 */5 * JAN-MAR MON-FRI"), 10000], [S("59/5 23 31 12 *"), 0],
    [S("1-59/58 0 1 1 *"), 0], [S("0 0 1 1 * *"), 0], [S("0 0 1 1"), 0], [S(""), 5], [S(" 0  0 1 1 * "), 0],
    [S("0 0 0 1 *"), 0], [S("0 0 1 0 *"), 0], [S("0 0 1 13 *"), 0], [S("0 0 * * 8"), 0], [S("0 0 1,,2 * *"), 0],
    [S("0 0 1 FEB MON"), 0], [S("0 0 1 MON *"), 0], [S("0 0 * * mon"), 0], [S("*/0 * * * *"), 0],
    [S("0000000000000000000000000005 * * * *"), 0], [S("0 0 1 1 */99999999999999999999999"), 0],
    [S("0 0 1-31/30 2 6"), 0], [S("0 0 *,5 * 1"), 0], [S("5-3 * * * *"), 0], [S("0 0 31 * 0"), 52000000],
], brute=_cron_brute)
def cron_next(expr, start):
    P = _cron_parse(expr)
    if P is None:
        return -2
    (mins, hrs, doms, mons, dows), star = P
    mins_s, hrs_s = sorted(mins), sorted(hrs)
    either = not star[2] and not star[4]
    day = start // 1440
    while day <= 36524:
        y, m, d = _civil_from_days(_E2000 + day)
        if m in mons:
            wd = (day + 6) % 7
            dm, wm = d in doms, wd in dows
            if (dm or wm) if either else (dm and wm):
                for h in hrs_s:
                    for mi in mins_s:
                        t = day * 1440 + h * 60 + mi
                        if t > start:
                            return t
        day += 1
    return -1


# ================================================================ v02 glob
def _gl_parse(p):
    toks, i, n = [], 0, len(p)
    while i < n:
        c = p[i]
        if c == 42:
            j = i
            while j < n and p[j] == 42:
                j += 1
            toks.append(("S",) if j - i == 1 else ("D",))
            i = j
        elif c == 63:
            toks.append(("Q",))
            i += 1
        elif c == 92:
            if i + 1 >= n:
                return None
            toks.append(("L", p[i + 1]))
            i += 2
        elif c == 91:
            i += 1
            neg = False
            if i < n and p[i] == 33:
                neg, i = True, i + 1
            mem, first = set(), True
            while True:
                if i >= n:
                    return None
                c = p[i]
                if c == 93 and not first:
                    i += 1
                    break
                if c == 92:
                    if i + 1 >= n:
                        return None
                    x, i = p[i + 1], i + 2
                else:
                    x, i = c, i + 1
                first = False
                if i + 1 < n and p[i] == 45 and p[i + 1] != 93:
                    i += 1
                    if p[i] == 92:
                        if i + 1 >= n:
                            return None
                        y, i = p[i + 1], i + 2
                    else:
                        y, i = p[i], i + 1
                    if x > y:
                        return None
                    mem.update(range(x, y + 1))
                else:
                    mem.add(x)
            toks.append(("C", frozenset(mem), neg))
        else:
            toks.append(("L", c))
            i += 1
    return toks


def _glob_brute(pat, text):
    """independent: translate to a Python regex (own parser) and use re.fullmatch"""
    p = _txt(pat)
    H = r"(?!(?:^|(?<=/))\.)"
    out, i = [], 0
    while i < len(p):
        ch = p[i]
        if ch == "*":
            k = len(p[i:]) - len(p[i:].lstrip("*"))
            out.append("(?:" + H + "[^/])*" if k == 1 else "(?:" + H + "[\\s\\S])*")
            i += k
        elif ch == "?":
            out.append(H + "[^/]")
            i += 1
        elif ch == "\\":
            if i == len(p) - 1:
                return -1
            out.append(re.escape(p[i + 1]))
            i += 2
        elif ch == "[":
            j = i + 1
            neg = p[j:j + 1] == "!"
            j += neg
            elems = []  # list of chars, with ("-",) marking a raw dash token
            start = j
            closed = False
            while j < len(p):
                if p[j] == "]" and j > start:
                    closed = True
                    j += 1
                    break
                if p[j] == "\\":
                    if j + 1 >= len(p):
                        return -1
                    elems.append(("c", p[j + 1]))
                    j += 2
                elif p[j] == "-":
                    elems.append(("d", "-"))
                    j += 1
                else:
                    elems.append(("c", p[j]))
                    j += 1
            if not closed:
                return -1
            # resolve ranges: element, raw dash, element (the dash not being last)
            chars, k = set(), 0
            while k < len(elems):
                if k + 2 < len(elems) and elems[k + 1][0] == "d":
                    a, b = ord(elems[k][1]), ord(elems[k + 2][1])
                    if a > b:
                        return -1
                    chars |= {chr(x) for x in range(a, b + 1)}
                    k += 3
                else:
                    chars.add(elems[k][1])
                    k += 1
            allowed = ({chr(x) for x in range(32, 127)} - chars) if neg else set(chars)
            allowed.discard("/")
            out.append(H + ("[" + "".join("\\x%02x" % ord(c) for c in sorted(allowed)) + "]" if allowed else "(?!)"))
            i = j
        else:
            out.append(re.escape(ch))
            i += 1
    return 1 if re.fullmatch("".join(out), _txt(text)) else 0


def _gen_glob(r):
    pieces = []
    for _ in range(r.randint(0, 8)):
        c = r.random()
        if c < 0.35:
            pieces.append(r.choice("aab../"))
        elif c < 0.45:
            pieces.append("?")
        elif c < 0.6:
            pieces.append(r.choice(["*", "*", "**", "***"]))
        elif c < 0.85:
            pieces.append(r.choice(["[ab]", "[!a]", "[a-c]", "[]a]", "[!]]", "[-a]", "[a-]", "[.]", "[/]", "[!/]",
                                    "[\\]]", "[!.]", "[!a-b]", "[]-a]", "[a-c-e]", "[\\-a]", "[!-]", "[ -/]", "[.-b]"]))
        else:
            pieces.append(r.choice(["\\*", "\\?", "\\.", "\\[", "\\\\", "\\a", "]", "!", "-"]))
    if sum(p.startswith("*") for p in pieces) > 4:
        pieces = [p for p in pieces if not p.startswith("*")] + ["*"]
    pat = "".join(pieces)
    # text from the pattern
    t = []
    for p in pieces:
        if p.startswith("*"):
            al = "ab./" if len(p) > 1 else "ab."
            t.append("".join(r.choice(al) for _ in range(r.randint(0, 3))))
        elif p == "?":
            t.append(r.choice("ab.-") if r.random() < 0.85 else "/")
        elif p.startswith("["):
            tk = _gl_parse(codes(p))[0]
            good = [chr(x) for x in range(32, 127) if ((x in tk[1]) != tk[2]) and x != 47]
            t.append(r.choice(good) if good and r.random() < 0.75 else r.choice("abc.-]/!d "))
        elif p.startswith("\\"):
            t.append(p[1])
        else:
            t.append(p)
    text = "".join(t)
    if r.random() < 0.42:
        i = r.randrange(len(text) + 1)
        op = r.random()
        if op < 0.4:
            text = text[:i] + r.choice("ab./") + text[i:]
        elif op < 0.7:
            text = text[:i] + text[i + 1:]
        else:
            text = r.choice([".", "/", "./", "a/."]) + text
    if r.random() < 0.12:
        pat = pat + r.choice(["\\", "[", "[a", "[z-a]", "[!", "[]", "[!]", "[a\\", "[b-a]"])
    return [S(pat[:40]), S(text[:40])]


@task("v02", [("pat", "[int]"), ("text", "[int]")], "int", """
Match a text against a glob pattern. `pat` and `text` are ASCII codes.
Return 1 if the pattern matches the whole text, 0 if it does not, and -1 if
the pattern is invalid (an invalid pattern returns -1 whatever the text is).
The pattern is read from left to right as a sequence of elements:
- A run of consecutive '*' characters is one element. A single '*' matches
  any sequence of characters (possibly empty) that contains no '/'; a run
  of two or more '*' matches any sequence of characters (possibly empty),
  '/' included.
- '?' matches any one character except '/'.
- A backslash followed by any character matches exactly that character (so
  "\\*" matches '*' and is not part of a run of stars). A backslash that is
  the last character of the pattern makes the pattern invalid.
- '[' starts a character class, read like this. After the '[', an optional
  '!' makes the class negated. Then come one or more elements, up to the
  closing ']':
  * An element is a single character, or a backslash followed by any
    character, which stands for that character. A ']' closes the class,
    except when it comes where the first element would start (right after
    '[' or "[!"), where it stands for itself.
  * If an element x is followed by '-' and then by a character that is not
    ']', the '-' and the element y that follows it form a range: every
    character whose code is from code(x) to code(y). If code(x) > code(y)
    the pattern is invalid. Otherwise (no range), x stands for itself; so a
    '-' right after "[" or "[!", or right before the closing ']', is an
    ordinary member. After a range, reading continues with the next element
    (so "[a-c-e]" holds a, b, c, '-' and e).
  * If the pattern ends before the closing ']', the pattern is invalid. A
    backslash inside a class with nothing after it also makes it invalid.
  A class matches one character that is in its set of members (a negated
  class: one character that is not in its set), but a class never matches
  '/', even if '/' is a member.
- Any other character (including a ']', '!' or '-' outside a class) matches
  exactly itself.
Hidden dots: a '.' in the text that is the first character of the text or
comes right after a '/' is hidden. A hidden '.' can only be matched by a '.'
written in the pattern (as '.' or as "\\."); '?', '*', runs of stars and
classes never match it, and no run of stars can match a sequence that
contains it.
Values: each length 0 to 40; codes 32..126.
""", _gen_glob, [
    [S(""), S("")], [S(""), S("a")], [S("*"), S("")], [S("*"), S(".a")], [S(".*"), S(".a")], [S("*"), S("a/b")], [S("**"), S("a/b")],
    [S("**"), S("a/.b")], [S("a/*"), S("a/.b")], [S("a/.*"), S("a/.b")], [S("a**b"), S("a/x/b")], [S("?"), S("/")], [S("?"), S(".")],
    [S("a?"), S("a.")], [S("[.]a"), S(".a")], [S("\\.a"), S(".a")], [S("[/]"), S("/")], [S("[!a]"), S("/")], [S("[]]"), S("]")],
    [S("[]"), S("]")], [S("[!]]"), S("a")], [S("[!]"), S("a")], [S("[a-]"), S("-")], [S("[-a]"), S("-")], [S("[z-a]"), S("z")],
    [S("[a-c-e]"), S("d")], [S("[a-c-e]"), S("-")], [S("\\"), S("")], [S("a\\"), S("a")], [S("\\*"), S("*")], [S("\\**"), S("*ab")],
    [S("[\\]]"), S("]")], [S("[\\"), S("")], [S("[]-a]"), S("^")], [S("***"), S("x/y/z")], [S("*/*"), S("a/b")], [S("x/**/y"), S("x/y")],
    [S("x/**/y"), S("x//y")], [S("*a*a*b"), S("aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa")], [S("[!-]"), S("-")],
], brute=_glob_brute)
def glob_match(pat, text):
    toks = _gl_parse(pat)
    if toks is None:
        return -1
    n, m = len(text), len(toks)
    hid = [text[j] == 46 and (j == 0 or text[j - 1] == 47) for j in range(n)]
    M = [[False] * (n + 1) for _ in range(m + 1)]
    M[m][n] = True
    for i in range(m - 1, -1, -1):
        tk = toks[i]
        for j in range(n, -1, -1):
            k = tk[0]
            if k == "S":
                v = M[i + 1][j] or (j < n and text[j] != 47 and not hid[j] and M[i][j + 1])
            elif k == "D":
                v = M[i + 1][j] or (j < n and not hid[j] and M[i][j + 1])
            elif j == n:
                v = False
            elif k == "L":
                v = text[j] == tk[1] and M[i + 1][j + 1]
            elif k == "Q":
                v = text[j] != 47 and not hid[j] and M[i + 1][j + 1]
            else:
                v = text[j] != 47 and not hid[j] and ((text[j] in tk[1]) != tk[2]) and M[i + 1][j + 1]
            M[i][j] = v
    return 1 if M[0][0] else 0


# ================================================================ v03 poker with jokers
def _pk_key(cards):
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
    if shape == [5]:
        return (9, order[0])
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


def _pk_best(hand):
    real = [(c % 13, c // 13) for c in hand if c < 52]
    j = 5 - len(real)
    suits = set(s for _, s in real)
    js = next(iter(suits)) if len(suits) == 1 else 0
    best = None
    for rs in itertools.product(range(13), repeat=j):
        k = _pk_key(real + [(x, js) for x in rs])
        if best is None or k > best:
            best = k
    return best


def _pk_score2(cards):
    rk = [c % 13 for c in cards]
    su = [c // 13 for c in cards]
    hist = [rk.count(x) for x in range(13)]
    isfl = su.count(su[0]) == 5
    sh = -1
    for top in range(12, 3, -1):
        if all(hist[top - k] == 1 for k in range(5)):
            sh = top
            break
    if sh < 0 and all(hist[x] == 1 for x in (12, 0, 1, 2, 3)):
        sh = 3
    cs = sorted(hist, reverse=True)
    dedup = []
    for x in sorted(rk, key=lambda x: (hist[x], x), reverse=True):
        if x not in dedup:
            dedup.append(x)
    if cs[0] == 5:
        cat = 9
    elif sh >= 0 and isfl:
        cat = 8
    elif cs[0] == 4:
        cat = 7
    elif cs[0] == 3 and cs[1] == 2:
        cat = 6
    elif isfl:
        cat = 5
    elif sh >= 0:
        cat = 4
    elif cs[0] == 3:
        cat = 3
    elif cs[0] == 2 and cs[1] == 2:
        cat = 2
    elif cs[0] == 2:
        cat = 1
    else:
        cat = 0
    if cat in (8, 4):
        return [cat, sh]
    if cat in (5, 0):
        return [cat] + sorted(rk, reverse=True)
    return [cat] + dedup


def _pk_brute(a, b):
    if len(a) != 5 or len(b) != 5:
        return 2
    seen = set()
    for c in a + b:
        if c < 0 or c > 53 or c in seen:
            return 2
        seen.add(c)

    def best(h):
        real = [c for c in h if c < 52]
        nj = 5 - len(real)
        return max(_pk_score2(real + list(js)) for js in itertools.product(range(52), repeat=nj))
    x, y = best(a), best(b)
    return 1 if x > y else -1 if x < y else 0


def _gen_poker(r):
    a, b = _gen_poker1(r)
    return [b, a] if r.random() < 0.5 else [a, b]


def _gen_poker1(r):
    c = r.random()
    deck = list(range(54))
    r.shuffle(deck)
    if c < 0.45:
        a, b = deck[:5], deck[5:10]
        if r.random() < 0.3:  # extra jokers
            spot = r.randrange(10)
            hand = (a + b)
            for jk in (52, 53):
                if jk not in hand and r.random() < 0.6:
                    hand[r.randrange(10)] = jk
            if len(set(hand)) == 10:
                a, b = hand[:5], hand[5:]
        return [a, b]
    if c < 0.68:  # same ranks, other suits -> ties and near ties
        a = r.sample(range(52), 5)
        used = set(a)
        b = []
        for x in a:
            opts = [s * 13 + x % 13 for s in range(4) if s * 13 + x % 13 not in used]
            y = r.choice(opts) if opts else r.choice([z for z in range(52) if z not in used])
            used.add(y)
            b.append(y)
        if r.random() < 0.3:
            i = r.randrange(5)
            rest = [z for z in range(52) if z not in used]
            used.discard(b[i])
            b[i] = r.choice(rest)
        if r.random() < 0.25:
            if r.random() < 0.5:
                a[r.randrange(5)] = 52
            else:
                b[r.randrange(5)] = 53
        r.shuffle(b)
        return [a, b]
    if c < 0.85:  # structured: straights, wheels, flushes
        def mk(ranks, suited):
            s0 = r.randrange(4)
            if suited and len(set(ranks)) == len(ranks):
                return [s0 * 13 + x for x in ranks]
            out, used = [], set()
            for x in ranks:
                c = r.choice([s * 13 + x for s in range(4) if s * 13 + x not in used])
                used.add(c)
                out.append(c)
            return out
        tmpl = [[12, 0, 1, 2, 3], [0, 1, 2, 3, 4], [8, 9, 10, 11, 12], [12, 0, 1, 2, 4], [11, 12, 0, 1, 2], [12, 0, 1, 2],
                [0, 1, 2, 3], [9, 10, 11, 12], [5, 5, 5, 5], [5, 5, 5, 7], [3, 3, 7, 7], [12, 12, 12], [12, 0, 2], [0, 1, 3]]
        hands, jokers = [], [52, 53]
        r.shuffle(jokers)
        for _ in range(2):
            h = mk(list(r.choice(tmpl)), r.random() < 0.5)
            while len(h) < 5:
                h.append(jokers.pop() if jokers else r.randrange(52))
            hands.append(h)
        a, b = hands
        if len(set(a + b)) != 10:
            pool = [z for z in range(54) if z not in a]
            b = r.sample(pool, 5)
        return [a, b]
    k = r.random()
    a, b = deck[:5], deck[5:10]
    if k < 0.35:
        b[r.randrange(5)] = a[r.randrange(5)]
    elif k < 0.55:
        a[r.randrange(5)] = a[(r.randrange(4) + 1 + 0) % 5] if r.random() < 0.5 else a[0]
        if len(set(a)) == 5:
            a[1] = a[0]
    elif k < 0.8:
        a = a[:r.choice([0, 3, 4, 6])] if r.random() < 0.7 else a + [deck[11], deck[12]][:r.randint(1, 2)]
    else:
        a[r.randrange(5)] = r.choice([-1, 54])
    return [a, b]


@task("v03", [("a", "[int]"), ("b", "[int]")], "int", """
Compare two poker hands that may hold jokers. Each hand is an array of cards;
a card is an integer 0..53. For c in 0..51 the card's rank is c % 13
(0 = two, 1 = three, ..., 8 = ten, 9 = jack, 10 = queen, 11 = king,
12 = ace) and its suit is c / 13 (integer division). Cards 52 and 53 are
jokers.
Return 1 if hand a beats hand b, -1 if b beats a, 0 if they tie, and 2 if
the input is invalid: a hand does not have exactly 5 cards, a card is
outside 0..53, or the same card number appears more than once among the ten
cards (both hands come from one deck holding each card, jokers included,
exactly once).
Jokers: each joker is replaced by whichever card 0..51 makes its hand's value
as high as possible (two jokers in one hand are chosen together, for the
best combination). A joker may become a card that is already in either hand.
Categories: a hand of five cards (after replacing jokers; ranks and even
whole cards may repeat) belongs to the FIRST of these that applies, listed
from highest to lowest:
  9 five of a kind: all five ranks equal.
  8 straight flush: a straight (see 4) whose five suits are all equal.
  7 four of a kind: four of the ranks equal.
  6 full house: three ranks equal and the other two ranks equal.
  5 flush: all five suits equal.
  4 straight: five different ranks that are consecutive (such as
    5-6-7-8-9), or exactly ace, two, three, four, five. The ace counts low
    only in that one case; there is no wrap-around such as
    queen-king-ace-two-three.
  3 three of a kind: three ranks equal.
  2 two pair: two pairs of equal ranks.
  1 one pair: two ranks equal.
  0 high card: none of the above.
A higher category always wins. Within the same category compare as below,
using the rank order two < three < ... < king < ace; if everything compared
is equal the hands tie (suits never break ties):
  - five of a kind: the rank.
  - straight flush and straight: the highest card, where ace-two-three-
    four-five counts as five-high (the lowest straight) and
    ten-jack-queen-king-ace is ace-high.
  - four of a kind: the rank of the four, then the fifth card.
  - full house: the rank of the three, then the rank of the pair.
  - flush and high card: all five ranks sorted in descending order,
    compared one by one (an ace is always high here).
  - three of a kind: the rank of the three, then the other two ranks in
    descending order.
  - two pair: the higher pair's rank, then the lower pair's, then the
    fifth card.
  - one pair: the pair's rank, then the other three ranks in descending
    order.
Values: each length 0 to 7; each card between -1 and 54.
""", _gen_poker, [
    [[12, 0, 1, 2, 3], [13 + 0, 13 + 1, 13 + 2, 13 + 3, 26 + 4]], [[12, 0, 1, 2, 3], [25, 26 + 0, 26 + 1, 26 + 2, 39 + 3]],
    [[12, 0, 1, 2, 52], [13 + 0, 13 + 1, 13 + 2, 13 + 3, 26 + 4]], [[52, 53, 12, 25, 38], [0, 1, 2, 3, 4]],
    [[52, 12, 25, 38, 51], [8, 9, 10, 11, 12 + 13]], [[52, 0, 1, 2, 3], [53, 13, 14, 15, 16]], [[11, 12, 0, 1, 2], [3, 17, 31, 45, 6]],
    [[0, 1, 2, 3, 5], [13, 14, 15, 16, 17]], [[52, 53, 0, 1, 2], [13, 14, 15, 16, 17]], [[0, 1, 2, 3, 4], [0, 14, 15, 16, 17]],
    [[0, 1, 2, 3], [13, 14, 15, 16, 17]], [[0, 1, 2, 3, 54], [13, 14, 15, 16, 17]], [[52, 52, 1, 2, 3], [13, 14, 15, 16, 17]],
    [[], []], [[12, 25, 38, 11, 24], [52, 53, 10, 23, 9]], [[12, 11, 10, 9, 7], [25, 24, 23, 22, 20]],
    [[12, 0, 1, 2, 4], [25, 26 + 0, 26 + 1, 26 + 2, 39 + 4]], [[52, 12, 11, 10, 9], [53, 25, 24, 23, 22]],
], brute=_pk_brute)
def poker_compare(a, b):
    if len(a) != 5 or len(b) != 5:
        return 2
    allc = a + b
    if any(not 0 <= c <= 53 for c in allc) or len(set(allc)) != 10:
        return 2
    ka, kb = _pk_best(a), _pk_best(b)
    return (ka > kb) - (ka < kb)


# ================================================================ v04 csv
def _csv_brute(s):
    """independent: regex tokenizer over the text as a string"""
    t = _txt(s)
    n = len(t)
    qre = re.compile(r'"((?:[^"]|"")*)"(?!")')
    ure = re.compile(r'[^,"\r\n]*')
    out, cnt, i = [], None, 0
    recs = 0
    while i < n:
        m = re.compile(r"\n|\r\n").match(t, i)
        if m:
            i = m.end()
            continue
        if t[i] == "\r":
            return [-1, i]
        lens = []
        while True:
            if i < n and t[i] == '"':
                m = qre.match(t, i)
                if not m:
                    return [-1, n]
                lens.append(len(m.group(1).replace('""', '"')))
                i = m.end()
                if i < n and t[i] not in ",\r\n":
                    return [-1, i]
            else:
                m = ure.match(t, i)
                lens.append(m.end() - i)
                i = m.end()
                if i < n and t[i] == '"':
                    return [-1, i]
            if i < n and t[i] == ",":
                i += 1
                continue
            break
        end = i
        if t.startswith("\r\n", i):
            i += 2
        elif t.startswith("\n", i):
            i += 1
        elif i < n:
            return [-1, i]
        if cnt is None:
            cnt = len(lens)
        elif cnt != len(lens):
            return [-1, end]
        recs += 1
        out += [len(lens)] + lens
    return [recs] + out


def _gen_csv(r):
    nf = r.choice([1, 1, 2, 3, 3, 4, 5])
    nrec = r.choice([0, 1, 2, 3, 3, 4, 5])
    lines = []
    for _ in range(nrec):
        k = nf if r.random() < 0.85 else max(1, nf + r.choice([-1, 1]))
        fs = []
        for _ in range(k):
            c = r.random()
            if c < 0.45:
                fs.append("".join(r.choice("ab  x") for _ in range(r.randint(0, 3))))
            else:
                inner = "".join(r.choice(['a', 'b', ',', '""', '\n', '\r\n', ' ', '""']) for _ in range(r.randint(0, 4)))
                fs.append('"' + inner + '"')
        lines.append(",".join(fs))
        if r.random() < 0.15:
            lines.append("")
    brk = lambda: r.choice(["\n", "\n", "\r\n"])
    s = ""
    for i, ln in enumerate(lines):
        s += ln + (brk() if i < len(lines) - 1 else "")
    if r.random() < 0.4:
        s += brk()
    if r.random() < 0.1:
        s = brk() + s
    if r.random() < 0.28 and s:
        i = r.randrange(len(s) + 1)
        s = s[:i] + r.choice(['"', '"', '\r', 'x', '" ', ',', '\n']) + s[i:]
    return [S(s[:80])]


@task("v04", [("s", "[int]")], "[int]", """
Parse CSV text. `s` is the text as ASCII codes. On success return
[R, n1, l(1,1), ..., l(1,n1), n2, l(2,1), ..., l(2,n2), ...]: R is the
number of records, and then for each record in order its number of fields
followed by the length of each field's content. On error return [-1, p],
where p is the 0-based index in s at which the first error is detected
when scanning from left to right (p = len(s) if it is detected at the end
of the text).
Rules:
- A line break is LF (10) or the pair CR LF (13 10). A CR outside a quoted
  field that is not immediately followed by LF is an error at that CR.
- The text is a sequence of lines. A line that is completely empty (a line
  break at the very start of the text, or right after another line break)
  is skipped and is not a record. Every other line is one record. A line
  break at the very end of the text ends the last record and does not start
  a new one. The empty text has no records, giving [0].
- A record is one or more fields separated by commas (44). A field that does
  not start with a double quote (34) is unquoted: it runs up to the next
  comma, line break or end of text, its content is exactly those characters
  (it may be empty), and a double quote inside it is an error at that
  quote. Spaces are ordinary characters, so a field that starts with a
  space and then has a quote is unquoted and that quote is an error.
- A field that starts with a double quote is quoted. Its content runs up to
  the next double quote that is not part of a pair of double quotes; inside,
  each pair "" stands for one double quote (counting 1 toward the length),
  and commas, CR and LF are ordinary content (a CR LF inside quotes counts
  2). If the text ends before the closing quote, that is an error at
  len(s). After the closing quote the next character must be a comma, a line
  break or the end of the text; any other character is an error at that
  character (a CR there that is not followed by LF is the lone-CR error,
  also at that CR).
- Every record must have the same number of fields as the first record. A
  record with a different number is an error at the index of the line break
  that ends it (the CR of a CR LF), or at len(s) if it ends at the end of
  the text. This check is made when the record ends, after its line break
  has been checked.
Values: length 0 to 80; codes 0..127.
""", _gen_csv, [
    [S("")], [S("\n")], [S("\r\n\r\n")], [S("a")], [S("a\n")], [S("a\n\nb")], [S('""')], [S('"",""\n')], [S(',')], [S('a,\n')],
    [S('"a""b",c')], [S('"a,b\r\nc",d')], [S('"abc')], [S('"a""')], [S('a"b')], [S(' "a"')], [S('"a" ,b')], [S('"a"x')],
    [S("a\rb")], [S("a\r")], [S('"a"\r')], [S('"a"\rb')], [S("a,b\nc")], [S("a,b\nc\n")], [S("a\nb,c,d\n\"")], [S("\r")],
    [S("a\n\r\nb")], [S("a,b\r\nc,d\r\n")], [S('"\n"')], [S('a,"b')],
], brute=_csv_brute)
def csv_fields(s):
    n = len(s)
    i, out, first, recs = 0, [], None, 0
    while i < n:
        if s[i] == 10:
            i += 1
            continue
        if s[i] == 13:
            if i + 1 < n and s[i + 1] == 10:
                i += 2
                continue
            return [-1, i]
        fields = []
        while True:
            if i < n and s[i] == 34:
                j, L = i + 1, 0
                while True:
                    if j >= n:
                        return [-1, n]
                    if s[j] == 34:
                        if j + 1 < n and s[j + 1] == 34:
                            L, j = L + 1, j + 2
                            continue
                        j += 1
                        break
                    L, j = L + 1, j + 1
                i = j
                if i < n and s[i] not in (44, 10, 13):
                    return [-1, i]
            else:
                L = 0
                while i < n and s[i] not in (44, 10, 13):
                    if s[i] == 34:
                        return [-1, i]
                    L, i = L + 1, i + 1
            fields.append(L)
            if i < n and s[i] == 44:
                i += 1
                continue
            break
        endpos = i
        if i < n:
            if s[i] == 13:
                if i + 1 < n and s[i + 1] == 10:
                    i += 2
                else:
                    return [-1, i]
            else:
                i += 1
        if first is None:
            first = len(fields)
        elif len(fields) != first:
            return [-1, endpos]
        recs += 1
        out += [len(fields)] + fields
    return [recs] + out


# ================================================================ v05 justify
def _just_brute(lens, width):
    """independent: build the actual lines as strings and read the gaps back"""
    if any(x == 0 for x in lens) or any(abs(x) > width for x in lens):
        return [-1]
    words = [("w" * abs(x)) + ("." if x < 0 else "") for x in lens]  # '.' marks a sentence end (zero width)

    def L(wd):
        return len(wd.rstrip("."))

    def sep(wd):
        return "  " if wd.endswith(".") else " "

    def minline(ws):
        return "".join(w.rstrip(".") + (sep(w) if k < len(ws) - 1 else "") for k, w in enumerate(ws))
    lines, cur = [], []
    for w in words:
        if cur and len(minline(cur + [w])) <= width:
            cur.append(w)
        else:
            if cur:
                lines.append(cur)
            cur = [w]
    if cur:
        lines.append(cur)
    out = []
    for no, ws in enumerate(lines, 1):
        if no == len(lines) or len(ws) == 1:
            txt = minline(ws)
            txt += " " * (width - len(txt))
        else:
            gaps = [len(sep(w)) for w in ws[:-1]]
            extra = width - len(minline(ws))
            order = list(range(len(gaps))) if no % 2 == 1 else list(range(len(gaps) - 1, -1, -1))
            k = 0
            while extra > 0:
                gaps[order[k % len(order)]] += 1
                extra -= 1
                k += 1
            txt = "".join(w.rstrip(".") + (" " * gaps[k] if k < len(gaps) else "") for k, w in enumerate(ws))
        assert len(txt) == width
        parts = re.findall(r"w+| +", txt)
        wc = sum(1 for p in parts if p[0] == "w")
        sp = [len(p) for p in parts if p[0] == " "]
        if not txt.endswith(" "):
            sp.append(0)
        out += [wc] + sp
    return out


def _gen_just(r):
    width = r.choice([1, 2, 5, 8, 10, 12, 16, 20, r.randint(1, 30), r.randint(10, 60)])
    n = r.choice([0, 1, 2, r.randint(2, 10), r.randint(5, 30)])
    mx = max(1, min(20, width))
    lens = []
    for _ in range(n):
        L = r.randint(1, max(1, min(mx, r.choice([3, 5, 8, mx]))))
        if r.random() < 0.3:
            L = -L
        lens.append(L)
    if lens and r.random() < 0.08:
        lens[r.randrange(len(lens))] = r.choice([0, width + 1, -(width + 1)]) if width < 20 else 0
    return [lens, width]


@task("v05", [("lens", "[int]"), ("width", "int")], "[int]", """
Fully justify a paragraph. `lens` describes the words in order: a value L > 0
is a word of length L, and a value -L (with L > 0) is a word of length L
that ends a sentence. `width` is the line width.
Return [-1] if some value in lens is 0 or some word is longer than width.
Otherwise lay out the words as below and return, for each line in order:
the number of words on the line, then the number of spaces in each gap
between consecutive words on it (from left to right), then the number of
spaces after its last word up to the width. With no words, return [].
Rules:
- The minimum gap after a word is 2 spaces if that word ends a sentence,
  otherwise 1. (A sentence-ending word at the end of a line has no gap
  after it on that line.)
- Lines are filled greedily: a line starts with the next word, then keeps
  taking words while the line still fits with minimum gaps, that is, while
  the sum of its word lengths plus its minimum gaps is at most width.
- The last line, and every line that holds a single word, keeps the
  minimum gaps and is padded on the right with spaces up to the width.
- Every other line is justified: its padding after the last word is 0, and
  the extra spaces E = width - (sum of word lengths + sum of minimum gaps)
  are added to its G gaps: every gap gets floor(E / G) extra spaces, and
  the remaining E mod G spaces go one each to E mod G of the gaps, namely
  the leftmost ones on odd-numbered lines and the rightmost ones on
  even-numbered lines. Lines are numbered from 1, counting every line
  (single-word lines included).
Values: 0 to 30 words, each value between -21 and 21; 1 <= width <= 60.
""", _gen_just, [
    [[], 5], [[3], 3], [[4], 3], [[-3], 3], [[0], 5], [[1, 1, 1], 1], [[1, 1, 1], 5], [[-1, 1], 4], [[-1, 1], 3], [[1, -1, 1], 5],
    [[2, 2, 2, 2, 2, 2], 7], [[1, 1, 1, 1, 1, 1, 1, 1, 1, 1], 6], [[3, 1, 1, 1, 3, 1, 1, 1], 9], [[-2, -2, -2, -2], 8],
    [[5, 5], 11], [[5, 5], 10], [[-5, 5], 11], [[-5, 5], 12], [[1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 13], [[20] * 3, 20],
], brute=_just_brute)
def justify(lens, width):
    if any(x == 0 or abs(x) > width for x in lens):
        return [-1]
    words = [(abs(x), x < 0) for x in lens]
    n = len(words)
    lines, i = [], 0
    while i < n:
        j, cur = i + 1, words[i][0]
        while j < n and cur + (2 if words[j - 1][1] else 1) + words[j][0] <= width:
            cur += (2 if words[j - 1][1] else 1) + words[j][0]
            j += 1
        lines.append((i, j))
        i = j
    out = []
    for li, (i, j) in enumerate(lines):
        k = j - i
        mins = [2 if words[t][1] else 1 for t in range(i, j - 1)]
        used = sum(w for w, _ in words[i:j]) + sum(mins)
        if li == len(lines) - 1 or k == 1:
            out += [k] + mins + [width - used]
        else:
            E, G = width - used, k - 1
            q, rem = divmod(E, G)
            gaps = [m + q for m in mins]
            idx = range(rem) if (li + 1) % 2 == 1 else range(G - rem, G)
            for t in idx:
                gaps[t] += 1
            out += [k] + gaps + [0]
    return out


# ================================================================ v06 C-like logic expressions
class _VErr(Exception):
    def __init__(self, code):
        self.code = code


_LOPS2 = ["||", "&&", "==", "!=", "<=", ">="]
_LOPS1 = "+-*/%!<>?:()"


def _ltok(s):
    t, i, out = _txt(s), 0, []
    while i < len(t):
        c = t[i]
        if c == " ":
            i += 1
        elif c.isdigit() and c.isascii():
            j = i
            while j < len(t) and "0" <= t[j] <= "9":
                j += 1
            out.append(("n", int(t[i:j])))
            i = j
        elif t[i:i + 2] in _LOPS2:
            out.append(("o", t[i:i + 2]))
            i += 2
        elif c in _LOPS1:
            out.append(("o", c))
            i += 1
        else:
            raise _VErr(1)
    return out


def _lparse(toks):
    pos = [0]

    def pk():
        return toks[pos[0]][1] if pos[0] < len(toks) and toks[pos[0]][0] == "o" else None

    def eat():
        pos[0] += 1

    def cond():
        c = lor()
        if pk() == "?":
            eat()
            a = cond()
            if pk() != ":":
                raise _VErr(1)
            eat()
            return ("?", c, a, cond())
        return c

    def lor():
        x = land()
        while pk() == "||":
            eat()
            x = ("||", x, land())
        return x

    def land():
        x = eq()
        while pk() == "&&":
            eat()
            x = ("&&", x, eq())
        return x

    def eq():
        x = rel()
        if pk() in ("==", "!="):
            op = pk()
            eat()
            x = (op, x, rel())
        return x

    def rel():
        x = add()
        if pk() in ("<", "<=", ">", ">="):
            op = pk()
            eat()
            x = (op, x, add())
        return x

    def add():
        x = mul()
        while pk() in ("+", "-"):
            op = pk()
            eat()
            x = (op, x, mul())
        return x

    def mul():
        x = un()
        while pk() in ("*", "/", "%"):
            op = pk()
            eat()
            x = (op, x, un())
        return x

    def un():
        if pk() in ("!", "-"):
            op = pk()
            eat()
            return ("u" + op, un())
        return prim()

    def prim():
        if pos[0] >= len(toks):
            raise _VErr(1)
        t = toks[pos[0]]
        if t[0] == "n":
            eat()
            return ("n", t[1])
        if t == ("o", "("):
            eat()
            x = cond()
            if pk() != ")":
                raise _VErr(1)
            eat()
            return x
        raise _VErr(1)
    x = cond()
    if pos[0] != len(toks):
        raise _VErr(1)
    return x


def _ck(v):
    if not I64_MIN <= v <= I64_MAX:
        raise _VErr(3)
    return v


def _tdiv(a, b):
    q = abs(a) // abs(b)
    return q if (a < 0) == (b < 0) else -q


def _lev(x):
    k = x[0]
    if k == "n":
        return _ck(x[1])
    if k == "u-":
        return _ck(-_lev(x[1]))
    if k == "u!":
        return 1 if _lev(x[1]) == 0 else 0
    if k == "?":
        return _lev(x[2]) if _lev(x[1]) != 0 else _lev(x[3])
    if k == "&&":
        return 0 if _lev(x[1]) == 0 else int(_lev(x[2]) != 0)
    if k == "||":
        return 1 if _lev(x[1]) != 0 else int(_lev(x[2]) != 0)
    a = _lev(x[1])
    b = _lev(x[2])
    if k == "+":
        return _ck(a + b)
    if k == "-":
        return _ck(a - b)
    if k == "*":
        return _ck(a * b)
    if k in ("/", "%"):
        if b == 0:
            raise _VErr(2)
        q = _ck(_tdiv(a, b))
        return q if k == "/" else a - b * q
    return int({"==": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[k])


def _logic_brute(s):
    """independent: Pratt parser producing closures, evaluated lazily"""
    t = _txt(s)
    toks, pos = [], 0
    tre = re.compile(r" *(?:([0-9]+)|(\|\||&&|==|!=|<=|>=|[-+*/%!<>?:()]))")
    while True:
        m = tre.match(t, pos)
        if not m or m.end() == pos:
            break
        toks.append(("N", int(m.group(1))) if m.group(1) else ("O", m.group(2)))
        pos = m.end()
    if t[pos:].strip(" ") != "" or not toks:
        return [1, 0]
    BP = {"||": 2, "&&": 3, "==": 4, "!=": 4, "<": 5, "<=": 5, ">": 5, ">=": 5, "+": 6, "-": 6, "*": 7, "/": 7, "%": 7}
    NONASSOC = {4, 5}
    p = [0]

    class Bad(Exception):
        pass

    def peek():
        return toks[p[0]] if p[0] < len(toks) else ("E", None)

    def fail(c):
        raise _VErr(c)

    def chk(v):
        return v if -2 ** 63 <= v < 2 ** 63 else fail(3)

    def nud():
        t0 = peek()
        p[0] += 1
        if t0[0] == "N":
            v = t0[1]
            return lambda: chk(v)
        if t0 == ("O", "("):
            e = expr(0)
            if peek() != ("O", ")"):
                raise Bad
            p[0] += 1
            return e
        if t0 in (("O", "-"), ("O", "!")):
            e = expr(8)
            if t0[1] == "-":
                return lambda: chk(-e())
            return lambda: int(e() == 0)
        raise Bad

    def apply(o, x, y):
        if o == "&&":
            return 0 if x() == 0 else int(y() != 0)
        if o == "||":
            return 1 if x() != 0 else int(y() != 0)
        a = x()
        b = y()
        if o in "+-*":
            return chk({"+": a + b, "-": a - b, "*": a * b}[o])
        if o in "/%":
            if b == 0:
                fail(2)
            q = abs(a) // abs(b) * (1 if (a >= 0) == (b >= 0) else -1)
            chk(q)
            return q if o == "/" else a - b * q
        return int({"==": a == b, "!=": a != b, "<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[o])

    def expr(minbp):
        left = nud()
        while True:
            t0 = peek()
            if t0[0] != "O":
                return left
            op = t0[1]
            if op == "?" and minbp <= 1:
                p[0] += 1
                mid = expr(0)
                if peek() != ("O", ":"):
                    raise Bad
                p[0] += 1
                right = expr(1)
                left = (lambda c, x, y: lambda: x() if c() != 0 else y())(left, mid, right)
                continue
            if op not in BP or BP[op] < minbp:
                return left
            bp = BP[op]
            p[0] += 1
            right = expr(bp + 1)
            if bp in NONASSOC and peek()[0] == "O" and BP.get(peek()[1]) == bp:
                raise Bad
            left = (lambda o, x, y: lambda: apply(o, x, y))(op, left, right)
    try:
        e = expr(0)
        if p[0] != len(toks):
            raise Bad
    except Bad:
        return [1, 0]
    try:
        return [0, e()]
    except _VErr as er:
        return [er.code, 0]


def _gen_logic(r):
    def num():
        c = r.random()
        if c < 0.55:
            return str(r.randint(0, 9))
        if c < 0.75:
            return str(r.randint(0, 200))
        return r.choice(["9223372036854775807", "9223372036854775808", "4611686018427387904", "3037000500", "0", "00", "1"])

    def e(d):
        if d <= 0 or r.random() < 0.25:
            return num()
        c = r.random()
        if c < 0.1:
            return r.choice(["-", "!", "!!", "- "]) + e(d - 1)
        if c < 0.2:
            return "(" + e(d - 1) + ")"
        if c < 0.3:
            return e(d - 1) + " ? " + e(d - 1) + " : " + e(d - 1)
        op = r.choice(["+", "-", "*", "/", "%", "&&", "||", "==", "!=", "<", "<=", ">", ">=", " && ", " || ", "/", "%"])
        return e(d - 1) + op + e(d - 1)
    s = e(r.randint(0, 5))
    if r.random() < 0.15 and s:
        i = r.randrange(len(s) + 1)
        s = s[:i] + r.choice(["(", ")", "&", "|", "=", "?", ":", "x", "<", "==1", "<2"]) + s[i:]
    if r.random() < 0.05:
        s = r.choice(["", " ", "1<2<3", "1==1==1", "(1<2)<3", "1<2==1", "0&&1/0", "1||1/0", "0?1/0:5", "1?2:0?1/0:4",
                      "-9223372036854775808", "-9223372036854775807-1", "(-9223372036854775807-1)%-1", "(-9223372036854775807-1)/-1",
                      "0&&99999999999999999999", "!=1", "1!=1", "1! =1", "7/-2", "-7%2"])
    return [S(s[:120])]


@task("v06", [("s", "[int]")], "[int]", """
Evaluate an expression in a small C-like language over signed 64-bit
integers. `s` is the text as ASCII codes. Return [0, value] on success or
[code, 0] on error.
Tokens: numbers (one or more digits 0-9; leading zeros allowed; any
length), the operators  ||  &&  ==  !=  <  <=  >  >=  +  -  *  /  %  !  ?  :
and the parentheses ( ). Tokens are read from left to right, always taking
the longest operator possible, so "<=" is one token and "!=" is always the
not-equal operator (never '!' followed by '='). Spaces (code 32) may appear
between tokens and at either end. Any other character, and a lone '&', '|'
or '=', is a syntax error.
Grammar, from lowest to highest precedence:
  cond    := or ( '?' cond ':' cond )?
  or      := and ( '||' and )*
  and     := eq ( '&&' eq )*
  eq      := rel ( ('==' | '!=') rel )?
  rel     := sum ( ('<' | '<=' | '>' | '>=') sum )?
  sum     := product ( ('+' | '-') product )*
  product := unary ( ('*' | '/' | '%') unary )*
  unary   := ('!' | '-') unary | primary
  primary := number | '(' cond ')'
eq and rel allow at most one operator: "1 < 2 < 3" and "1 == 1 == 1" are
syntax errors (write "(1 < 2) < 3"), while "1 < 2 == 1" is fine.
+ - * / % group to the left; ?: groups to the right (a ? b : c ? d : e
means a ? b : (c ? d : e)).
Semantics:
- Comparisons give 1 if true and 0 if false. !x gives 1 if x is 0 and 0
  otherwise. -x is negation.
- a && b: evaluate a; if it is 0 the result is 0 and b is NOT evaluated;
  otherwise the result is 1 if b is nonzero and 0 if b is 0.
- a || b: evaluate a; if it is nonzero the result is 1 and b is NOT
  evaluated; otherwise the result is 1 if b is nonzero and 0 if b is 0.
- c ? x : y: evaluate c; if it is nonzero evaluate only x, otherwise only y.
- / divides and truncates toward zero (7 / -2 = -3, -7 / 2 = -3); a % b is
  a - b * (a / b), so a nonzero remainder has the sign of a (-7 % 2 = -1).
- Every other binary operator evaluates its left operand completely, then
  its right operand, then applies the operation.
Errors, by code:
- 1 (syntax): the text does not follow the rules above (the empty text
  included). A syntax error is reported even if evaluation would also fail.
- 2 (division by zero): the right operand of / or % is 0.
- 3 (overflow): a number literal greater than 2^63 - 1 is evaluated, or the
  result of +, -, *, / or negation is outside -2^63 .. 2^63 - 1. a % b is an
  overflow exactly when a / b is one (a = -2^63 and b = -1). A literal that
  is never evaluated (skipped by && || or ?:) causes no error; and
  "-9223372036854775808" is an overflow, because its literal is too large.
For a syntactically valid text, report the first error met in evaluation
order.
Values: length 0 to 120; codes 0..127; nesting depth at most 30.
""", _gen_logic, [
    [S("")], [S(" ")], [S("1<2<3")], [S("1==1==1")], [S("(1<2)<3")], [S("1<2==1")], [S("0&&1/0")], [S("1||1/0")], [S("1&&1/0")],
    [S("0?1/0:5")], [S("1?2:0?1/0:4")], [S("1?2:3?4:5")], [S("0?2:0?4:5")], [S("-9223372036854775808")], [S("-9223372036854775807-1")],
    [S("(-9223372036854775807-1)%-1")], [S("(-9223372036854775807-1)/-1")], [S("0&&99999999999999999999")], [S("!=1")], [S("1!=1")],
    [S("1! =1")], [S("7/-2")], [S("-7%2")], [S("7%-2")], [S("5&&7")], [S("0||-3")], [S("!!5")], [S("--5")], [S("1&2")], [S("1=1")],
    [S("1?2")], [S("1?2:")], [S("(1?2:3)")], [S("1 ? 2 : 3 ? 4")], [S("!0+1")], [S("-2*3")], [S("2<=2>=1")], [S("1/0==1/0")],
    [S("9223372036854775807+1-1")], [S("3>2?9223372036854775808:0")],
], brute=_logic_brute)
def eval_logic(s):
    try:
        tree = _lparse(_ltok(s))
    except _VErr:
        return [1, 0]
    try:
        return [0, _lev(tree)]
    except _VErr as e:
        return [e.code, 0]


# ================================================================ v07 ledger
_LG_ARGS = {1: 1, 2: 2, 3: 2, 4: 3, 5: 1, 6: 0}


def _ledger_brute(ops):
    """independent: rule tables, evaluated in order"""
    cmds, i = [], 0
    while i < len(ops):
        if ops[i] not in _LG_ARGS or i + _LG_ARGS[ops[i]] > len(ops) - 1:
            return [-1]
        k = _LG_ARGS[ops[i]]
        cmds.append(ops[i:i + k + 1])
        i += k + 1
    acc = {}

    def good(a):
        return 1 <= a <= 9

    def op(a):
        return a in acc
    res = []
    for c in cmds:
        o = c[0]
        if o == 1:
            rules = [(lambda: not good(c[1]), 1), (lambda: op(c[1]), 2)]
        elif o == 2:
            rules = [(lambda: not good(c[1]), 1), (lambda: not op(c[1]), 3), (lambda: c[2] <= 0, 4)]
        elif o == 3:
            fee = lambda: 2 if acc[c[1]]["n"] >= 3 else 0
            rules = [(lambda: not good(c[1]), 1), (lambda: not op(c[1]), 3), (lambda: c[2] <= 0, 4),
                     (lambda: acc[c[1]]["fz"], 5), (lambda: acc[c[1]]["tot"] + c[2] > 500, 6),
                     (lambda: acc[c[1]]["bal"] - c[2] - fee() < -100, 7)]
        elif o == 4:
            rules = [(lambda: not (good(c[1]) and good(c[2])), 1), (lambda: c[1] == c[2], 8),
                     (lambda: not (op(c[1]) and op(c[2])), 3), (lambda: c[3] <= 0, 4),
                     (lambda: acc[c[1]]["fz"], 5), (lambda: acc[c[1]]["bal"] < c[3], 7)]
        elif o == 5:
            rules = [(lambda: not good(c[1]), 1), (lambda: not op(c[1]), 3), (lambda: acc[c[1]]["bal"] != 0, 9)]
        else:
            rules = []
        code = next((cd for pred, cd in rules if pred()), 0)
        res.append(code)
        if code:
            continue
        if o == 1:
            acc[c[1]] = {"bal": 0, "n": 0, "tot": 0, "fz": False}
        elif o == 2:
            acc[c[1]]["bal"] += c[2]
        elif o == 3:
            A = acc[c[1]]
            A["bal"] -= c[2] + (2 if A["n"] >= 3 else 0)
            A["n"] += 1
            A["tot"] += c[2]
        elif o == 4:
            acc[c[1]]["bal"] -= c[3]
            acc[c[2]]["bal"] += c[3]
        elif o == 5:
            del acc[c[1]]
        else:
            for a in sorted(acc):
                A = acc[a]
                if A["bal"] < 0:
                    A["bal"] -= (-A["bal"] + 9) // 10
                elif A["bal"] >= 1000:
                    A["bal"] += A["bal"] // 1000
                if A["bal"] < -100:
                    A["fz"] = True
                elif A["bal"] >= 0:
                    A["fz"] = False
                A["n"] = A["tot"] = 0
    return res + [acc[a]["bal"] if a in acc else 0 for a in range(1, 10)]


def _gen_ledger(r):
    ops = []
    accts = [1, 2, 3]
    for _ in range(r.randint(0, 34)):
        c = r.random()
        a = r.choice(accts) if r.random() < 0.9 else r.choice([0, 10, -1, 4, 9])
        x = r.choice([r.randint(1, 120), r.randint(1, 600), 100, 200, 300, 500, 501, 0, -5, r.randint(900, 3000), 10 ** 12])
        if c < 0.14:
            ops += [1, a]
        elif c < 0.34:
            ops += [2, a, x]
        elif c < 0.6:
            ops += [3, a, r.choice([x, r.randint(1, 150), 50, 100])]
        elif c < 0.72:
            ops += [4, a, r.choice(accts + [a]), x]
        elif c < 0.78:
            ops += [5, a]
        else:
            ops += [6]
        if len(ops) > 115:
            break
    if r.random() < 0.6:
        ops = [1, 1, 1, 2] + ops
    if r.random() < 0.08:
        k = r.random()
        if k < 0.5 and ops:
            ops = ops[:-1] if ops[-1] != 6 else ops + [3, 1]
        else:
            ops.insert(r.randrange(len(ops) + 1), r.choice([0, 7, -1]))
    return [ops[:120]]


@task("v07", [("ops", "[int]")], "[int]", """
Simulate a small bank. `ops` is a flat list of commands; each command is an
opcode followed by its arguments:
  1 a        OPEN account a
  2 a x      DEPOSIT x into account a
  3 a x      WITHDRAW x from account a
  4 a b x    TRANSFER x from account a to account b
  5 a        CLOSE account a
  6          END OF DAY
If ops cannot be split from the start into such commands (an unknown opcode
where an opcode is expected, or a command cut off by the end of the list),
return [-1]. Otherwise process the commands in order and return one result
code per command, followed by the final balances of accounts 1 to 9 (nine
numbers; an account that is not open has balance 0).
State: accounts are numbered 1..9 and are initially not open. An open
account has a balance (which may be negative), the number and the total
amount of withdrawals made today, and a frozen flag. OPEN sets the balance,
number and total to 0 and the flag to not frozen; reopening a closed account
does the same.
Each command is accepted (code 0, and its effect happens) or rejected with
the first reason, in the order of that command's list below, that applies
(and nothing changes). Reasons:
  1  an account number is not in 1..9
  2  the account is already open
  3  an account is not open
  4  the amount x is not positive
  5  the account the money leaves is frozen
  6  the day's withdrawal total plus x would be more than 500
  7  not enough money (see the command)
  8  a and b are the same account
  9  the balance is not 0
Lists: OPEN: 1, 2. DEPOSIT: 1, 3, 4. WITHDRAW: 1, 3, 4, 5, 6, 7.
TRANSFER: 1, 8, 3, 4, 5, 7 (reason 1 if a or b is not in 1..9, reason 3 if
a or b is not open). CLOSE: 1, 3, 9. END OF DAY is always accepted.
Effects and details:
- DEPOSIT adds x to the balance (a frozen account may receive deposits).
- WITHDRAW: the fee is 2 if the account has already made 3 or more
  withdrawals today, otherwise 0. Reason 7 applies if
  balance - x - fee < -100. If accepted, the balance goes down by x + fee,
  the day's number of withdrawals goes up by 1 and the day's total by x.
- TRANSFER: reason 7 applies if a's balance - x < 0 (a transfer cannot use
  an overdraft). If accepted, a's balance goes down by x and b's up by x.
  Transfers are not withdrawals; b may be frozen.
- CLOSE makes the account not open.
- END OF DAY: for each open account, from 1 to 9: if its balance is
  negative, it is charged ceil(-balance / 10) (the balance goes down by
  that); otherwise, if the balance is at least 1000, floor(balance / 1000)
  is added to it. Then, if the balance is below -100 the account becomes
  frozen, if it is 0 or more it becomes not frozen, and otherwise the flag
  stays as it was. Finally its day's number and total of withdrawals are
  reset to 0.
Values: length 0 to 120; every value between -10^12 and 10^12.
""", _gen_ledger, [
    [[]], [[6]], [[7]], [[2, 1]], [[1, 1, 1, 1]], [[1, 0]], [[2, 1, 5]], [[1, 1, 2, 1, 0]], [[1, 1, 3, 1, 100, 3, 1, 1]],
    [[1, 1, 3, 1, 50, 3, 1, 50, 3, 1, 1, 3, 1, 1, 6]], [[1, 1, 2, 1, 600, 3, 1, 500, 3, 1, 1, 6, 3, 1, 1]],
    [[1, 1, 3, 1, 100, 6, 3, 1, 1]], [[1, 1, 3, 1, 101]], [[1, 1, 1, 2, 4, 1, 2, 1]], [[1, 1, 1, 2, 4, 1, 1, 0]],
    [[1, 1, 4, 1, 3, 0]], [[1, 1, 4, 1, 10, 5]], [[1, 1, 2, 1, 999, 6, 2, 1, 1, 6, 6]], [[1, 1, 3, 1, 99, 6, 6, 6, 2, 1, 200, 6]],
    [[1, 1, 3, 1, 100, 6, 2, 1, 200, 3, 1, 1, 6, 3, 1, 1]], [[1, 1, 5, 1, 1, 1, 2, 1, 7, 5, 1]], [[1, 1, 2, 1, 1000000000000, 6]],
], brute=_ledger_brute)
def ledger(ops):
    cmds, i = [], 0
    while i < len(ops):
        o = ops[i]
        if o not in _LG_ARGS or i + _LG_ARGS[o] >= len(ops) + (0 if _LG_ARGS[o] else 1):
            return [-1]
        cmds.append(ops[i:i + _LG_ARGS[o] + 1])
        i += _LG_ARGS[o] + 1
    open_ = [False] * 10
    bal, cnt, tot, frz = [0] * 10, [0] * 10, [0] * 10, [False] * 10
    ok = lambda a: 1 <= a <= 9
    res = []
    for c in cmds:
        o, code = c[0], 0
        if o == 1:
            a = c[1]
            code = 1 if not ok(a) else 2 if open_[a] else 0
            if not code:
                open_[a], bal[a], cnt[a], tot[a], frz[a] = True, 0, 0, 0, False
        elif o == 2:
            a, x = c[1], c[2]
            code = 1 if not ok(a) else 3 if not open_[a] else 4 if x <= 0 else 0
            if not code:
                bal[a] += x
        elif o == 3:
            a, x = c[1], c[2]
            if not ok(a):
                code = 1
            elif not open_[a]:
                code = 3
            elif x <= 0:
                code = 4
            elif frz[a]:
                code = 5
            elif tot[a] + x > 500:
                code = 6
            else:
                fee = 2 if cnt[a] >= 3 else 0
                if bal[a] - x - fee < -100:
                    code = 7
                else:
                    bal[a] -= x + fee
                    cnt[a] += 1
                    tot[a] += x
        elif o == 4:
            a, b, x = c[1], c[2], c[3]
            if not ok(a) or not ok(b):
                code = 1
            elif a == b:
                code = 8
            elif not open_[a] or not open_[b]:
                code = 3
            elif x <= 0:
                code = 4
            elif frz[a]:
                code = 5
            elif bal[a] - x < 0:
                code = 7
            else:
                bal[a] -= x
                bal[b] += x
        elif o == 5:
            a = c[1]
            code = 1 if not ok(a) else 3 if not open_[a] else 9 if bal[a] != 0 else 0
            if not code:
                open_[a] = False
                bal[a] = 0
        else:
            for a in range(1, 10):
                if not open_[a]:
                    continue
                if bal[a] < 0:
                    bal[a] -= -(bal[a] // 10)  # ceil(-b/10) == -floor(b/10)
                elif bal[a] >= 1000:
                    bal[a] += bal[a] // 1000
                if bal[a] < -100:
                    frz[a] = True
                elif bal[a] >= 0:
                    frz[a] = False
                cnt[a] = tot[a] = 0
        res.append(code)
    return res + [bal[a] if open_[a] else 0 for a in range(1, 10)]


# ================================================================ v08 IBAN
_IB = {"AD": (24, "8n12c"), "BE": (16, "12n"), "CH": (21, "5n12c"), "DE": (22, "18n"), "FR": (27, "10n11c2n"),
       "GB": (22, "4a14n"), "IT": (27, "1a10n12c"), "LC": (32, "4a24c"), "MT": (31, "4a5n18c"), "NL": (18, "4a10n"),
       "NO": (15, "11n"), "SA": (24, "2n18c")}


def _ib_kinds(pat):
    out = []
    for k, ch in re.findall(r"(\d+)([nac])", pat):
        out += [ch] * int(k)
    return out


def _ib_num(t):
    return int("".join(str(int(c, 36)) for c in t))


def _iban_brute(s):
    """independent: regex structure checks, chunked mod 97"""
    x = _txt(s)
    if not re.fullmatch(r"[A-Z0-9 ]*", x):
        return 1
    t = x.replace(" ", "")
    grouped = " ".join(re.findall(r".{1,4}", t))
    if x != t and x != grouped:
        return 1
    if not re.match(r"[A-Z]{2}[0-9]{2}", t):
        return 1
    if t[:2] not in _IB:
        return 2
    L, pat = _IB[t[:2]]
    if len(t) != L:
        return 3
    rx = "".join("%s{%s}" % ({"n": "[0-9]", "a": "[A-Z]", "c": "[A-Z0-9]"}[ch], k) for k, ch in re.findall(r"(\d+)([nac])", pat))
    if not re.fullmatch(rx, t[4:]):
        return 4
    if not 2 <= int(t[2:4]) <= 98:
        return 5

    def mod97(u):
        digits = "".join(c if c.isdigit() else str(ord(c) - 55) for c in u[4:] + u[:4])
        r = 0
        while digits:
            r = int(str(r) + digits[:7]) % 97
            digits = digits[7:]
        return r
    if mod97(t) == 1:
        return 0
    return 100 + 98 - mod97(t[:2] + "00" + t[4:])


def _gen_iban(r):
    cc = r.choice(list(_IB))
    if r.random() < 0.05:
        cc = r.choice(["XX", "US", "GR", "DK"])
    L, pat = _IB.get(cc, (r.randint(15, 30), "%dc" % 26))
    kinds = _ib_kinds(pat)
    acct = "".join(r.choice("0123456789") if k == "n" else r.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ") if k == "a"
                   else r.choice("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ") for k in kinds)[:max(0, L - 4)]
    k = 98 - _ib_num(acct + cc + "00") % 97
    t = cc + "%02d" % k + acct
    c = r.random()
    if c < 0.4:
        pass
    elif c < 0.55:  # change one check digit or account char
        i = r.randrange(2, len(t))
        t = t[:i] + (str((int(t[i]) + r.randint(1, 9)) % 10) if t[i].isdigit() else chr(65 + (ord(t[i]) - 65 + r.randint(1, 25)) % 26)) + t[i + 1:]
    elif c < 0.62 and len(t) > 6:  # swap neighbours
        i = r.randrange(4, len(t) - 1)
        t = t[:i] + t[i + 1] + t[i] + t[i + 2:]
    elif c < 0.7:
        t = t[:2] + r.choice(["00", "01", "99", "02", "98"]) + t[4:]
    elif c < 0.78:
        t = t[:-1] if r.random() < 0.5 else t + r.choice("0A")
    elif c < 0.86:  # pattern violation
        i = r.randrange(4, len(t))
        t = t[:i] + ("A" if t[i].isdigit() else "1") + t[i + 1:]
    elif c < 0.93:
        t = t.lower() if r.random() < 0.3 else t[:r.randint(0, 4)] + r.choice(["-", "a", "", "1", "Z"]) + t[r.randint(2, 5):]
    else:
        t = r.choice(["", "DE", "DE8", "D", "12DE", "DEAB", "GB82 WEST", "NO9386011117947"])
    if r.random() < 0.35:
        s = " ".join(re.findall(r".{1,4}", t))
        if r.random() < 0.2 and " " in s:
            j = s.index(" ")
            s = s[:j] + r.choice(["  ", "", " " + s[j + 1], ""]) + s[j + 1:]
    elif r.random() < 0.05:
        s = " " + t
    else:
        s = t
    return [S(s[:45])]


@task("v08", [("s", "[int]")], "int", """
Validate an IBAN-style account number. `s` is ASCII codes. Check the rules
below in order and return the code of the first one that fails:
  1. Format. s contains only uppercase letters A-Z, digits 0-9 and spaces.
     Let t be s with all spaces removed. s must be exactly t, or exactly t
     cut into groups of 4 characters from the left (the last group has 1 to
     4 characters) joined by single spaces. t has at least 4 characters, its
     first two characters (the country code) are letters, and its third and
     fourth characters (the check digits) are digits.          -> code 1
  2. The country code is in the table below.                  -> code 2
  3. The length of t equals the country's length.             -> code 3
  4. The account part (t after its first four characters) fits the
     country's pattern, where "kn" means k digits, "ka" k uppercase letters
     and "kc" k characters that are each a letter or a digit, in the order
     given.                                                   -> code 4
  5. The check digits, read as a two-digit number, are between 2 and 98.
                                                              -> code 5
  6. Checksum: move the first four characters of t to the end, replace every
     letter by two digits (A = 10, B = 11, ..., Z = 35), and read the result
     as one decimal number N. N modulo 97 must be 1. If it is not, let M be
     the number built the same way from t with its check digits replaced by
     "00", and return 100 + (98 - (M modulo 97)) (the check digits that
     would make it valid).
If every rule holds, return 0.
Table (country code, length of t, pattern of the account part):
  AD 24 8n12c     BE 16 12n       CH 21 5n12c     DE 22 18n
  FR 27 10n11c2n  GB 22 4a14n     IT 27 1a10n12c  LC 32 4a24c
  MT 31 4a5n18c   NL 18 4a10n     NO 15 11n       SA 24 2n18c
Use exactly this table, even where it differs from real-world rules.
Values: length 0 to 45; codes 0..127.
""", _gen_iban, [
    [S("")], [S("GB82WEST12345698765432")], [S("GB82 WEST 1234 5698 7654 32")], [S("GB82 WEST 1234 5698 765432")],
    [S("GB82  WEST12345698765432")], [S("gb82WEST12345698765432")], [S("GB83WEST12345698765432")], [S("GB00WEST12345698765432")],
    [S("GB01WEST12345698765432")], [S("GB99WEST12345698765432")], [S("XX82WEST12345698765432")], [S("GB82WEST1234569876543")],
    [S("GB82WES112345698765432")], [S("DE89370400440532013000")], [S("NO9386011117947")], [S("NO93 8601 1117 947")],
    [S("NO93 8601 1117 947 ")], [S(" NO9386011117947")], [S("DE8")], [S("DEXX")], [S("D")], [S("BE68539007547034")],
    [S("NL91ABNA0417164300")], [S("FR1420041010050500013M02606")], [S("SA0380000000608010167519")], [S("CH9300762011623852957")],
], brute=_iban_brute)
def iban_check(s):
    if any(not (65 <= c <= 90 or 48 <= c <= 57 or c == 32) for c in s):
        return 1
    x = _txt(s)
    t = x.replace(" ", "")
    if x != t and x != " ".join(t[i:i + 4] for i in range(0, len(t), 4)):
        return 1
    if len(t) < 4 or not (t[0].isalpha() and t[1].isalpha() and t[2].isdigit() and t[3].isdigit()):
        return 1
    if t[:2] not in _IB:
        return 2
    L, pat = _IB[t[:2]]
    if len(t) != L:
        return 3
    for ch, k in zip(t[4:], _ib_kinds(pat)):
        if (k == "n" and not ch.isdigit()) or (k == "a" and not ch.isalpha()):
            return 4
    if not 2 <= int(t[2:4]) <= 98:
        return 5
    if _ib_num(t[4:] + t[:4]) % 97 == 1:
        return 0
    return 100 + 98 - _ib_num(t[4:] + t[:2] + "00") % 97
