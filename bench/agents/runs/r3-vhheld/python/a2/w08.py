def isbn13(s: list[int]) -> int:
    text = ''.join(chr(c) for c in s)
    label = None
    for lab in ("ISBN-10 ", "ISBN-13 ", "ISBN "):
        if text.startswith(lab):
            label = lab
            text = text[len(lab):]
            break
    body = text
    if body == '':
        return -1
    for ch in body:
        if not (('0' <= ch <= '9') or ch in 'X- '):
            return -1
    has_h = '-' in body
    has_s = ' ' in body
    if has_h and has_s:
        return -1
    seps = '- '
    if body[0] in seps or body[-1] in seps:
        return -1
    for i in range(len(body) - 1):
        if body[i] in seps and body[i + 1] in seps:
            return -1
    sep = '-' if has_h else (' ' if has_s else None)
    t = body.replace('-', '').replace(' ', '')
    if len(t) not in (10, 13):
        return -1
    for i, ch in enumerate(t):
        if ch == 'X' and not (len(t) == 10 and i == 9):
            return -1
    if sep is not None:
        groups = body.split(sep)
        if len(t) == 10:
            if len(groups) != 4 or len(groups[-1]) != 1:
                return -1
        else:
            if len(groups) != 5 or len(groups[0]) != 3 or len(groups[-1]) != 1:
                return -1
    if label == "ISBN-10 " and len(t) != 10:
        return -4
    if label == "ISBN-13 " and len(t) != 13:
        return -4
    if len(t) == 13 and not (t.startswith("978") or t.startswith("979")):
        return -3
    if len(t) == 10:
        vals = [10 if ch == 'X' else int(ch) for ch in t]
        if sum((10 - i) * v for i, v in enumerate(vals)) % 11 != 0:
            return -2
        d = "978" + t[:9]
        tot = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(d))
        d += str((10 - tot % 10) % 10)
        return int(d)
    tot = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(t))
    if tot % 10 != 0:
        return -2
    return int(t)
