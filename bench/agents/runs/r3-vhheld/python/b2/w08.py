def isbn13(s: list[int]) -> int:
    text = "".join(chr(c) for c in s)
    label = None
    for lab in ("ISBN-10 ", "ISBN-13 ", "ISBN "):
        if text.startswith(lab):
            label = lab
            text = text[len(lab):]
            break
    body = text
    allowed = set("0123456789X- ")
    if any(ch not in allowed for ch in body):
        return -1
    seps = [ch for ch in body if ch in "- "]
    if seps:
        if len(set(seps)) > 1:
            return -1
        if body[0] in "- " or body[-1] in "- ":
            return -1
        for i in range(len(body) - 1):
            if body[i] in "- " and body[i + 1] in "- ":
                return -1
    t = "".join(ch for ch in body if ch not in "- ")
    if len(t) not in (10, 13):
        return -1
    for i, ch in enumerate(t):
        if ch == "X" and not (len(t) == 10 and i == 9):
            return -1
    if seps:
        groups = body.split(seps[0])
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
        vals = [10 if ch == "X" else int(ch) for ch in t]
        if sum((10 - i) * v for i, v in enumerate(vals)) % 11 != 0:
            return -2
        base = "978" + t[:9]
        tot = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(base))
        check = (10 - tot % 10) % 10
        return int(base + str(check))
    tot = sum((1 if i % 2 == 0 else 3) * int(ch) for i, ch in enumerate(t))
    if tot % 10 != 0:
        return -2
    return int(t)
