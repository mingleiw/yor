def bucket_counts(a: list[int], origin: int, width: int, nb: int) -> list[int]:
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
