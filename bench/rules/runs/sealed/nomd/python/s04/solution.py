SLASH = 47
DOT = 46


def normalize_path(path: list[int]) -> list[int]:
    parts: list[list[int]] = []
    cur: list[int] = []
    segments: list[list[int]] = []
    for c in path:
        if c == SLASH:
            segments.append(cur)
            cur = []
        else:
            cur.append(c)
    segments.append(cur)
    for seg in segments:
        if len(seg) == 0 or seg == [DOT]:
            continue
        if seg == [DOT, DOT]:
            if parts:
                parts.pop()
            continue
        parts.append(seg)
    out: list[int] = [SLASH]
    for i, seg in enumerate(parts):
        if i > 0:
            out.append(SLASH)
        out.extend(seg)
    return out


def link_ok(key: list[int], link: list[int]) -> bool:
    prefix = [SLASH, ord("s"), SLASH]
    if len(link) < 3 or list(link[:3]) != prefix:
        return False
    end = len(link)
    for i in range(3, len(link)):
        if link[i] == SLASH:
            end = i
            break
    token = list(link[3:end])
    if len(token) != len(key):
        return False
    for a, b in zip(token, key):
        if a != b:
            return False
    return True


def accept_uploads(sizes: list[int], quota: int) -> list[int]:
    result: list[int] = []
    total = 0
    for s in sizes:
        if s >= 1 and total + s <= quota:
            total += s
            result.append(1)
        else:
            result.append(0)
    return result
