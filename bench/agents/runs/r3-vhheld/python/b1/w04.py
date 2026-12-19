_KEYWORDS = {"if", "else", "while", "for", "return", "fn", "let"}
_OPS3 = ["<<=", ">>=", "..."]
_OPS2 = ["==", "!=", "<=", ">=", "&&", "||", "<<", ">>", "+=", "-=", "*=",
         "/=", "++", "--", "->", "::"]
_OPS1 = list("+-*/%=<>!&|^~(){}[];,.:")


def _isdigit(c):
    return 48 <= c <= 57


def _isalpha(c):
    return 65 <= c <= 90 or 97 <= c <= 122


def _ishex(c):
    return _isdigit(c) or 65 <= c <= 70 or 97 <= c <= 102


def tokenize(s: list[int]) -> list[int]:
    s = list(s)
    n = len(s)

    def at(i):
        return s[i] if 0 <= i < n else -1

    def parse_D(i):
        """End index of D starting at i, or None."""
        if not _isdigit(at(i)):
            return None
        j = i + 1
        while True:
            if _isdigit(at(j)):
                j += 1
            elif at(j) == 95 and _isdigit(at(j + 1)):
                j += 2
            else:
                return j

    def parse_exp(i):
        if at(i) not in (101, 69):
            return None
        j = i + 1
        if at(j) in (43, 45):
            j += 1
        return parse_D(j)

    out = []
    i = 0
    while i < n:
        c = s[i]
        if c in (32, 9, 10, 13):
            i += 1
            continue
        if c == 47 and at(i + 1) == 47:  # //
            j = i + 2
            while j < n and s[j] != 10:
                j += 1
            i = j
            continue
        if c == 47 and at(i + 1) == 42:  # /*
            depth = 1
            j = i + 2
            while j < n:
                if s[j] == 47 and at(j + 1) == 42:
                    depth += 1
                    j += 2
                elif s[j] == 42 and at(j + 1) == 47:
                    depth -= 1
                    j += 2
                    if depth == 0:
                        break
                else:
                    j += 1
            if depth > 0:
                return [-1, i]
            i = j
            continue
        if _isalpha(c) or c == 95:
            j = i + 1
            while j < n and (_isalpha(s[j]) or _isdigit(s[j]) or s[j] == 95):
                j += 1
            word = bytes(s[i:j]).decode()
            kind = 2 if word in _KEYWORDS else 1
            out.append(1000 * kind + (j - i))
            i = j
            continue
        if _isdigit(c):
            best_end = None
            kind = 3
            is_hex = False
            # hex
            if c == 48 and at(i + 1) in (120, 88) and _ishex(at(i + 2)):
                j = i + 3
                while True:
                    if _ishex(at(j)):
                        j += 1
                    elif at(j) == 95 and _ishex(at(j + 1)):
                        j += 2
                    else:
                        break
                best_end = j
                is_hex = True
            e1 = parse_D(i)
            cands = [(e1, 3)]
            if at(e1) == 46:
                e2 = parse_D(e1 + 1)
                if e2 is not None:
                    cands.append((e2, 4))
                    e3 = parse_exp(e2)
                    if e3 is not None:
                        cands.append((e3, 4))
            e4 = parse_exp(e1)
            if e4 is not None:
                cands.append((e4, 4))
            dec_end, dec_kind = max(cands)
            if best_end is None or dec_end > best_end:
                best_end = dec_end
                kind = dec_kind
                is_hex = False
            nx = at(best_end)
            if nx != -1 and (_isalpha(nx) or _isdigit(nx) or nx == 95):
                return [-1, i]
            if not is_hex:
                ndig = sum(1 for k in range(i, e1) if _isdigit(s[k]))
                if ndig >= 2 and c == 48:
                    return [-1, i]
            out.append(1000 * kind + (best_end - i))
            i = best_end
            continue
        if c == 34:  # string
            j = i + 1
            while True:
                if j >= n:
                    return [-1, i]
                ch = s[j]
                if ch == 34:
                    break
                if ch in (10, 13):
                    return [-1, j]
                if ch == 92:
                    if j + 1 >= n:
                        return [-1, i]
                    e = s[j + 1]
                    if e in (110, 116, 114, 48, 92, 34):
                        j += 2
                    elif e == 120 and _ishex(at(j + 2)) and _ishex(at(j + 3)):
                        j += 4
                    else:
                        return [-1, j]
                    continue
                j += 1
            out.append(5000 + (j - i + 1))
            i = j + 1
            continue
        matched = None
        for ops in (_OPS3, _OPS2, _OPS1):
            for op in ops:
                L = len(op)
                if i + L <= n and all(s[i + k] == ord(op[k]) for k in range(L)):
                    matched = L
                    break
            if matched:
                break
        if not matched:
            return [-1, i]
        out.append(6000 + matched)
        i += matched
    return out
