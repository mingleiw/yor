from _common import check_int, check_list


def bucket_counts(a: list[int], origin: int, width: int, nb: int) -> list[int]:
    check_list(a, "a")
    check_int(origin, "origin")
    check_int(width, "width")
    check_int(nb, "nb")
    if len(a) > 1000:
        raise ValueError("len(a) > 1000")
    if width < 1:
        raise ValueError("width must be >= 1")
    if not (1 <= nb <= 64):
        raise ValueError("nb must be in [1, 64]")
    out = [0] * (nb + 2)
    for v in a:
        q = (v - origin) // width
        if q < 0:
            out[0] += 1
        elif q >= nb:
            out[nb + 1] += 1
        else:
            out[q + 1] += 1
    return out
