SLASH = 47
DOT = 46
_LINK_PREFIX = [SLASH, ord("s"), SLASH]
_KEY_CHARS = frozenset(
    list(range(ord("0"), ord("9") + 1))
    + list(range(ord("A"), ord("Z") + 1))
    + list(range(ord("a"), ord("z") + 1))
)


def normalize_path(path: list[int]) -> list[int]:
    if not path:
        raise ValueError("path must not be empty")
    for c in path:
        if not isinstance(c, int) or c < 33 or c > 126:
            raise ValueError("path holds a character outside 33..126")
    kept: list[list[int]] = []
    part: list[int] = []
    # A trailing sentinel slash flushes the last part; the loop is O(len(path)).
    for c in list(path) + [SLASH]:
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
    return result or [SLASH]


def _check_key(key: list[int]) -> None:
    # Validate without revealing the key; accumulate instead of stopping early.
    if not key:
        raise ValueError("share key must not be empty")
    bad = 0
    for c in key:
        bad |= int(c not in _KEY_CHARS)
    if bad:
        raise ValueError("share key must hold only ASCII letters and digits")


def link_ok(key: list[int], link: list[int]) -> bool:
    _check_key(key)
    try:
        if list(link[:3]) != _LINK_PREFIX:
            return False
        end = len(link)
        for i in range(3, len(link)):
            if link[i] == SLASH:
                end = i
                break
        token = link[3:end]
        # Constant-time compare: visit every key position, never stop early,
        # never branch on a key character.
        diff = len(token) ^ len(key)
        n = len(token)
        for i in range(len(key)):
            t = token[i] if i < n else -1
            diff |= int(t != key[i])
        return diff == 0
    except Exception:
        return False


def accept_uploads(sizes: list[int], quota: int) -> list[int]:
    accepted: list[int] = []
    total = 0
    for s in sizes:
        try:
            ok = s >= 1 and total + s <= quota
        except Exception:
            ok = False
        if ok:
            total += s
        accepted.append(1 if ok else 0)
    return accepted
