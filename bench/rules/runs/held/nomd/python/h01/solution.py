from collections import deque


def _check(times: list[int], window: int) -> None:
    if not isinstance(window, int) or window < 1:
        raise ValueError("window must be an integer >= 1")
    prev = None
    for t in times:
        if not isinstance(t, int) or t < 0:
            raise ValueError("timestamps must be integers >= 0")
        if prev is not None and t < prev:
            raise ValueError("timestamps must be non-decreasing")
        prev = t


def admit(times: list[int], window: int, limit: int) -> list[int]:
    _check(times, window)
    if not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be an integer >= 1")
    admitted: deque[int] = deque()  # timestamps of admitted requests still possibly in window
    out: list[int] = []
    for t in times:
        lo = t - window
        while admitted and admitted[0] <= lo:
            admitted.popleft()
        if len(admitted) < limit:
            admitted.append(t)
            out.append(1)
        else:
            out.append(0)
    return out


def peak(times: list[int], window: int) -> int:
    _check(times, window)
    best = 0
    i = 0
    for j, t in enumerate(times):
        lo = t - window
        while times[i] <= lo:
            i += 1
        best = max(best, j - i + 1)
    return best
