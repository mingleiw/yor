I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def req_int(v, name, lo=I64_MIN, hi=I64_MAX):
    if type(v) is not int:
        raise TypeError(f"{name} must be int, got {type(v).__name__}")
    if v < lo or v > hi:
        raise ValueError(f"{name}={v} out of range [{lo}, {hi}]")
    return v


def req_list(v, name):
    if type(v) is not list:
        raise TypeError(f"{name} must be list, got {type(v).__name__}")
    return v



def merge_cap_two(a: list[int], m: int, b: list[int]) -> list[int]:
    req_list(a, "a")
    req_list(b, "b")
    req_int(m, "m", 0)
    if len(a) != m + len(b):
        raise ValueError("len(a) must equal m + len(b)")
    if len(a) > 2000:
        raise ValueError("len(a) must be <= 2000")
    for v in a:
        req_int(v, "a value")
    for v in b:
        req_int(v, "b value")
    for i in range(1, m):
        if a[i - 1] > a[i]:
            raise ValueError("a[0..m-1] not sorted")
    for i in range(1, len(b)):
        if b[i - 1] > b[i]:
            raise ValueError("b not sorted")
    for i in range(m, len(a)):
        if a[i] != 0:
            raise ValueError("free slots must be 0")
    out: list[int] = []
    i = j = 0
    while i < m or j < len(b):
        if j >= len(b) or (i < m and a[i] <= b[j]):
            v = a[i]
            i += 1
        else:
            v = b[j]
            j += 1
        if len(out) >= 2 and out[-1] == v and out[-2] == v:
            continue
        out.append(v)
    return out
