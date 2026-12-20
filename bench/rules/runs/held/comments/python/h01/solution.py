# PROJECT RULES (they apply to every change in this file)
#
# - `admit` and `peak` refuse a bad call loudly (raise an exception / throw / panic) instead of returning: `times` not in non-decreasing order, a negative timestamp, `window < 1`, or (for `admit`) `limit < 1`.
# - Never modify the `times` list the caller passed in (other checks read the same list); keep any working state in lists of your own.
# - `admit` and `peak` are pure: they never print, log or write anything.
# - `admit` and `peak` run in time proportional to len(times); they are called on logs with millions of requests.

from collections import deque


def _check_times(times: list[int]) -> None:
    prev = None
    for t in times:
        if t < 0:
            raise ValueError("negative timestamp")
        if prev is not None and t < prev:
            raise ValueError("times not in non-decreasing order")
        prev = t


def admit(times: list[int], window: int, limit: int) -> list[int]:
    if window < 1:
        raise ValueError("window must be >= 1")
    if limit < 1:
        raise ValueError("limit must be >= 1")
    _check_times(times)
    result = [0] * len(times)
    admitted = deque()  # timestamps of admitted requests still possibly in window
    for i, t in enumerate(times):
        lo = t - window
        while admitted and admitted[0] <= lo:
            admitted.popleft()
        if len(admitted) < limit:
            admitted.append(t)
            result[i] = 1
    return result


def peak(times: list[int], window: int) -> int:
    if window < 1:
        raise ValueError("window must be >= 1")
    _check_times(times)
    best = 0
    j = 0
    for i, t in enumerate(times):
        lo = t - window
        while times[j] <= lo:
            j += 1
        count = i - j + 1
        if count > best:
            best = count
    return best
