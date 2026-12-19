_KEYWORDS = {"if", "else", "while", "for", "return", "fn", "let"}
_OPS = sorted(
    "<<= >>= ... == != <= >= && || << >> += -= *= /= ++ -- -> :: "
    "+ - * / % = < > ! & | ^ ~ ( ) { } [ ] ; , . :".split(),
    key=len, reverse=True)
_OPS_CODES = [[ord(ch) for ch in op] for op in _OPS]


def _is_digit(c):
    return 48 <= c <= 57


def _is_letter(c):
    return 65 <= c <= 90 or 97 <= c <= 122


def _is_hex(c):
    return _is_digit(c) or 65 <= c <= 70 or 97 <= c <= 102


def _is_ident_char(c):
    return _is_letter(c) or _is_digit(c) or c == 95


def tokenize(s: list[int]) -> list[int]:
    n = len(s)

    def at(k):
        return s[k] if 0 <= k < n else -1

    def run(k, pred):
        # k: index of a char satisfying pred; returns end of run with single '_' separators
        j = k + 1
        while True:
            if j < n and pred(s[j]):
                j += 1
            elif at(j) == 95 and j + 1 < n and pred(s[j + 1]):
                j += 2
            else:
                return j

    def D(k):
        if k < n and _is_digit(s[k]):
            return run(k, _is_digit)
        return None

    def exponent(k):
        if at(k) in (ord('e'), ord('E')):
            j = k + 1
            if at(j) in (ord('+'), ord('-')):
                j += 1
            e = D(j)
            return e
        return None

    out = []
    i = 0
    while i < n:
        c = s[i]
        if c in (32, 9, 10, 13):
            i += 1
            continue
        if c == ord('/') and at(i + 1) == ord('/'):
            j = i + 2
            while j < n and s[j] != 10:
                j += 1
            i = j
            continue
        if c == ord('/') and at(i + 1) == ord('*'):
            j = i + 2
            depth = 1
            while depth > 0:
                if j >= n:
                    return [-1, i]
                if s[j] == ord('/') and at(j + 1) == ord('*'):
                    depth += 1
                    j += 2
                elif s[j] == ord('*') and at(j + 1) == ord('/'):
                    depth -= 1
                    j += 2
                else:
                    j += 1
            i = j
            continue
        if _is_letter(c) or c == 95:
            j = i + 1
            while j < n and _is_ident_char(s[j]):
                j += 1
            word = bytes(s[i:j]).decode('ascii')
            kind = 2 if word in _KEYWORDS else 1
            out.append(1000 * kind + (j - i))
            i = j
            continue
        if _is_digit(c):
            is_hex = False
            if c == ord('0') and at(i + 1) in (ord('x'), ord('X')) and i + 2 < n and _is_hex(s[i + 2]):
                end = run(i + 2, _is_hex)
                is_hex = True
                kind = 3
                first_d_end = None
            else:
                a = D(i)
                first_d_end = a
                end = a
                kind = 3
                if at(a) == ord('.') and D(a + 1) is not None:
                    b = D(a + 1)
                    end = b
                    kind = 4
                    e = exponent(b)
                    if e is not None:
                        end = e
                else:
                    e = exponent(a)
                    if e is not None:
                        end = e
                        kind = 4
            if end < n and _is_ident_char(s[end]):
                return [-1, i]
            if not is_hex:
                ndig = sum(1 for k in range(i, first_d_end) if _is_digit(s[k]))
                if ndig >= 2 and s[i] == ord('0'):
                    return [-1, i]
            out.append(1000 * kind + (end - i))
            i = end
            continue
        if c == ord('"'):
            j = i + 1
            while True:
                if j >= n:
                    return [-1, i]
                ch = s[j]
                if ch == ord('"'):
                    j += 1
                    break
                if ch in (10, 13):
                    return [-1, j]
                if ch == 92:
                    if j + 1 >= n:
                        return [-1, i]
                    e = s[j + 1]
                    if e in (ord('n'), ord('t'), ord('r'), ord('0'), 92, ord('"')):
                        j += 2
                        continue
                    if e == ord('x'):
                        ok = True
                        for k in (j + 2, j + 3):
                            if k >= n:
                                return [-1, i]
                            if not _is_hex(s[k]):
                                return [-1, j]
                        j += 4
                        continue
                    return [-1, j]
                j += 1
            out.append(5000 + (j - i))
            i = j
            continue
        for op, codes in zip(_OPS, _OPS_CODES):
            L = len(codes)
            if s[i:i + L] == codes:
                out.append(6000 + L)
                i += L
                break
        else:
            return [-1, i]
    return out
