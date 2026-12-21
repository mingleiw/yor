SLASH = 47
DOT = 46
SHARE_PREFIX = [47, 115, 47]  # "/s/"


def normalize_path(path: list[int]) -> list[int]:
    """Canonical form of an upload path. Raises ValueError on an invalid path."""
    if not isinstance(path, list) or len(path) == 0:
        raise ValueError("path must be a non-empty list of character codes")
    for c in path:
        if not isinstance(c, int) or isinstance(c, bool) or c < 33 or c > 126:
            raise ValueError("path holds a character outside 33..126")

    kept: list[list[int]] = []
    part: list[int] = []
    # A sentinel slash at the end flushes the last part; each code is visited once (O(n)).
    for c in path + [SLASH]:
        if c != SLASH:
            part.append(c)
            continue
        if part == [DOT, DOT]:
            if kept:
                kept.pop()
        elif part and part != [DOT]:
            kept.append(part)
        part = []

    result: list[int] = []
    for p in kept:
        result.append(SLASH)
        result.extend(p)
    return result if result else [SLASH]


def link_ok(key: list[int], link: list[int]) -> bool:
    """True if link is /s/<key> or /s/<key>/...; the key comparison is constant-time."""
    if len(link) < 3 or link[0] != SHARE_PREFIX[0] or link[1] != SHARE_PREFIX[1] or link[2] != SHARE_PREFIX[2]:
        return False
    end = 3
    while end < len(link) and link[end] != SLASH:
        end += 1
    token = link[3:end]

    # Visit every key position, accumulate differences, never stop early or branch on key chars.
    diff = len(token) ^ len(key)
    n = len(token)
    for i in range(len(key)):
        t = token[i] if i < n else -1
        diff |= t ^ key[i]
    return diff == 0


def accept_uploads(sizes: list[int], quota: int) -> list[int]:
    """1/0 per file: accepted if size >= 1 and the running accepted total stays within quota."""
    accepted = []
    total = 0
    for size in sizes:
        if size >= 1 and total + size <= quota:
            total += size
            accepted.append(1)
        else:
            accepted.append(0)
    return accepted
