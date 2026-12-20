from collections import deque


def _check_log(times: list[int], window: int) -> None:
    """Raise ValueError if the log or window breaks the spec's preconditions."""
    if window < 1:
        raise ValueError(f"window must be >= 1, got {window}")
    prev = None
    for i, t in enumerate(times):
        if t < 0:
            raise ValueError(f"negative timestamp {t} at index {i}")
        if prev is not None and t < prev:
            raise ValueError(f"times not non-decreasing at index {i}: {prev} then {t}")
        prev = t


def admit(times: list[int], window: int, limit: int) -> list[int]:
    _check_log(times, window)
    if limit < 1:
        raise ValueError(f"limit must be >= 1, got {limit}")
    recent = deque()  # timestamps of admitted requests still inside the window
    result = []
    for t in times:
        # Timestamps are non-decreasing, so anything at or before t - window
        # is outside every later window too.
        while recent and recent[0] <= t - window:
            recent.popleft()
        if len(recent) < limit:
            recent.append(t)
            result.append(1)
        else:
            result.append(0)
    return result


def peak(times: list[int], window: int) -> int:
    _check_log(times, window)
    best = 0
    left = 0
    for right, t in enumerate(times):
        while times[left] <= t - window:
            left += 1
        best = max(best, right - left + 1)
    return best
