def _check(times: list[int], window: int) -> None:
    if window < 1:
        raise ValueError("window must be at least 1")
    prev = 0
    for t in times:
        if t < 0:
            raise ValueError("negative timestamp")
        if t < prev:
            raise ValueError("timestamps out of order")
        prev = t


def admit(times: list[int], window: int, limit: int) -> list[int]:
    _check(times, window)
    if limit < 1:
        raise ValueError("limit must be at least 1")
    # Every earlier request counts toward the limit, admitted or refused.
    # times is sorted, so requests before i in the window are times[p:i].
    p = 0
    out = []
    for i, t in enumerate(times):
        while times[p] <= t - window:
            p += 1
        out.append(1 if i - p < limit else 0)
    return out


def peak(times: list[int], window: int) -> int:
    _check(times, window)
    best = 0
    l = 0
    for r in range(len(times)):
        while times[l] <= times[r] - window:
            l += 1
        if r - l + 1 > best:
            best = r - l + 1
    return best
