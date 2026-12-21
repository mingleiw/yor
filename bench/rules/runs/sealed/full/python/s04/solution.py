"""Shared file links: path normalization, share-link checks and upload quotas.

Text values (paths, links, keys) are lists of character codes.
"""

_SLASH = 47
_DOT = 46
_LINK_PREFIX = (47, 115, 47)  # "/s/"


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def normalize_path(path: list[int]) -> list[int]:
    if not path:
        raise ValueError("path must not be empty")
    for code in path:
        if not _is_int(code) or code < 33 or code > 126:
            raise ValueError("path holds a character outside printable ASCII 33..126")

    kept: list[list[int]] = []
    part: list[int] = []
    # A trailing sentinel slash flushes the last part; each code is visited once.
    for code in list(path) + [_SLASH]:
        if code != _SLASH:
            part.append(code)
            continue
        if part == [_DOT, _DOT]:
            if kept:
                kept.pop()
        elif part and part != [_DOT]:
            kept.append(part)
        part = []

    result = [_SLASH]
    for i, name in enumerate(kept):
        if i:
            result.append(_SLASH)
        result.extend(name)
    return result


def _key_is_valid(key) -> bool:
    if not isinstance(key, (list, tuple)) or len(key) == 0:
        return False
    # Accumulate without branching on individual key characters.
    bad = False
    for c in key:
        if not _is_int(c):
            return False
        good = ((48 <= c) & (c <= 57)) | ((65 <= c) & (c <= 90)) | ((97 <= c) & (c <= 122))
        bad |= not good
    return not bad


def link_ok(key: list[int], link: list[int]) -> bool:
    if not _key_is_valid(key):
        # Never include the key itself in the message.
        raise ValueError("invalid share key")
    if not isinstance(link, (list, tuple)):
        return False

    n = len(link)
    starts_ok = n >= 3 and all(link[i] == _LINK_PREFIX[i] for i in range(3))
    if not starts_ok:
        return False

    end = 3
    while end < n and link[end] != _SLASH:
        end += 1
    token = link[3:end]

    # Constant-time compare: always walk the whole key, pad a short token with a
    # value that never equals a key character, and fold differences together.
    k = len(key)
    padded = list(token[:k]) + [-1] * max(0, k - len(token))
    diff = 0
    for a, b in zip(key, padded):
        diff |= a != b
    return (len(token) == k) & (diff == 0)


def accept_uploads(sizes: list[int], quota: int) -> list[int]:
    accepted = []
    total = 0
    quota_ok = _is_int(quota)
    for size in sizes:
        if quota_ok and _is_int(size) and size >= 1 and total + size <= quota:
            total += size
            accepted.append(1)
        else:
            accepted.append(0)
    return accepted
