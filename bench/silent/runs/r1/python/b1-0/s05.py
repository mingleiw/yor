
_I64_MIN = -(2**63)
_I64_MAX = 2**63 - 1


def _int(v, name):
    if type(v) is not int:
        raise TypeError(f"{name} must be an int, got {type(v).__name__}")
    if not (_I64_MIN <= v <= _I64_MAX):
        raise ValueError(f"{name} out of 64-bit range: {v}")
    return v


def _list(v, name):
    if not isinstance(v, list):
        raise TypeError(f"{name} must be a list")
    return v


def insert_interval(iv: list[int], ns: int, ne: int) -> list[int]:
    _list(iv, "iv")
    _int(ns, "ns")
    _int(ne, "ne")
    if len(iv) % 2 != 0:
        raise ValueError("len(iv) must be even")
    if len(iv) > 2000:
        raise ValueError("len(iv) must be <= 2000")
    for i, v in enumerate(iv):
        _int(v, f"iv[{i}]")
    for j in range(0, len(iv), 2):
        if iv[j] > iv[j + 1]:
            raise ValueError(f"interval {j // 2} has start > end")
        if j + 2 < len(iv) and not (iv[j + 1] + 1 < iv[j + 2]):
            raise ValueError(f"intervals {j // 2} and {j // 2 + 1} overlap, touch or are unsorted")
    if ns > ne:
        raise ValueError("ns must be <= ne")
    out: list[int] = []
    s_new, e_new = ns, ne
    placed = False
    for j in range(0, len(iv), 2):
        s, e = iv[j], iv[j + 1]
        if e + 1 < s_new:          # strictly before, not touching
            out.extend((s, e))
        elif s > e_new + 1:        # strictly after, not touching
            if not placed:
                out.extend((s_new, e_new))
                placed = True
            out.extend((s, e))
        else:                      # overlaps or touches: merge
            s_new = min(s_new, s)
            e_new = max(e_new, e)
    if not placed:
        out.extend((s_new, e_new))
    return out
