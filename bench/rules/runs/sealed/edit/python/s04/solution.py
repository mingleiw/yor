def _path_char(c: int) -> bool:
    return 33 <= c <= 126


def _key_char(c: int) -> bool:
    return 48 <= c <= 57 or 65 <= c <= 90 or 97 <= c <= 122


def _sep(c: int) -> bool:
    # `/` (47) and, for Windows clients, `\` (92) both separate path parts.
    return c == 47 or c == 92


def normalize_path(path: list[int]) -> list[int]:
    if not path:
        raise ValueError("the path is empty")
    for c in path:
        if not _path_char(c):
            raise ValueError("a path may only hold printable ASCII characters other than space")
    stack = []
    i, n = 0, len(path)
    while i < n:
        if _sep(path[i]):
            i += 1
            continue
        j = i
        while j < n and not _sep(path[j]):
            j += 1
        seg = path[i:j]
        if seg == [46]:
            pass
        elif seg == [46, 46]:
            if stack:
                stack.pop()
        else:
            stack.append(seg)
        i = j
    out = []
    for seg in stack:
        out.append(47)
        out.extend(seg)
    return out or [47]


def link_ok(key: list[int], link: list[int]) -> bool:
    if not key:
        raise ValueError("the share key is empty")
    bad = 0
    for c in key:
        bad |= 0 if _key_char(c) else 1
    if bad:
        raise ValueError("the share key holds a character that is not a letter or digit")
    n = len(link)
    if n < 3 or link[0] != 47 or link[1] != 115 or link[2] != 47:
        return False
    e = 3
    while e < n and link[e] != 47:
        e += 1
    sl = e - 3
    diff = 0 if sl == len(key) else 1
    for i in range(len(key)):
        b = link[3 + i] if i < sl else -1
        diff |= key[i] ^ b
    return diff == 0


def accept_uploads(sizes: list[int], quota: int) -> list[int]:
    used = 0
    out = []
    for s in sizes:
        if s >= 1 and used + s <= quota:
            out.append(1)
            used += s
        else:
            out.append(0)
    return out
