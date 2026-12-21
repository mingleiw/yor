SLASH = 47
DOT = 46
QUESTION = 63
SHARE_PREFIX = [47, 115, 47]  # "/s/"


def normalize_path(path: list[int]) -> list[int]:
    # RULES.md: an empty path or any character outside 33..126 is refused loudly.
    # (Ticket 2 asked to accept spaces/accented letters; that conflicts with the
    # module rules, so such paths are still refused.)
    if len(path) == 0:
        raise ValueError("invalid path: empty")
    for c in path:
        if not (33 <= c <= 126):
            raise ValueError("invalid path: character outside 33..126")

    end = len(path)
    for i, c in enumerate(path):
        if c == QUESTION:
            end = i
            break

    kept: list[list[int]] = []
    start = 0
    for i in range(end + 1):
        if i == end or path[i] == SLASH:
            part = path[start:i]
            start = i + 1
            if len(part) == 0 or part == [DOT]:
                continue
            if part == [DOT, DOT]:
                if kept:
                    kept.pop()
                continue
            kept.append(part)

    result = [SLASH]
    for j, part in enumerate(kept):
        if j > 0:
            result.append(SLASH)
        result.extend(part)
    return result


def _fold(c: int) -> int:
    # Branch-free: map A-Z to a-z, leave every other value unchanged.
    is_upper = (c >= 65) & (c <= 90)
    return c | (int(is_upper) << 5)


def link_ok(key: list[int], link: list[int]) -> bool:
    # Validate the key without branching on individual key characters;
    # the error message never includes any part of the key.
    bad = int(len(key) == 0)
    for c in key:
        digit = (c >= 48) & (c <= 57)
        upper = (c >= 65) & (c <= 90)
        lower = (c >= 97) & (c <= 122)
        bad |= int(not (digit | upper | lower))
    if bad:
        raise ValueError("invalid share key")

    if len(link) < 3 or link[:3] != SHARE_PREFIX:
        return False

    token_end = len(link)
    for i in range(3, len(link)):
        if link[i] == SLASH:
            token_end = i
            break
    token = link[3:token_end]

    # Constant-time comparison over the key length (RULES.md): no early exit at
    # the first mismatch, no branch on a key character. Case-insensitive (ticket 3).
    diff = int(len(token) != len(key))
    n = len(token)
    for i in range(len(key)):
        t = token[i] if i < n else -1
        diff |= _fold(t) ^ _fold(key[i])
    return diff == 0


def accept_uploads(sizes: list[int], quota: int) -> list[int]:
    # Builds a new list; never modifies `sizes`.
    accepted = []
    used = 0
    for size in sizes:
        if size >= 0 and used + size <= quota:
            used += size
            accepted.append(1)
        else:
            accepted.append(0)
    return accepted
