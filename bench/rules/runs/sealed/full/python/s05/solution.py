"""Dashboard metrics. Text is a list of character codes (64-bit integers)."""

QUOTE = 34      # "
BACKSLASH = 92  # \
SLASH = 47      # /
MAX_POINT = 10**12

_QUERY_PREFIX = [ord(c) for c in '{name="']
_QUERY_SUFFIX = [ord(c) for c in '"}']


def metric_query(name: list[int]) -> list[int]:
    """Return `{name="..."}` with every `"` and `\\` from `name` escaped by a `\\`."""
    out = list(_QUERY_PREFIX)
    for code in name:
        if code == QUOTE or code == BACKSLASH:
            out.append(BACKSLASH)
        out.append(code)
    out.extend(_QUERY_SUFFIX)
    return out


def track_view(user_id: int, path: list[int]) -> int:
    """Log the view (user id only, never the path) and return the path's depth."""
    # The path may hold personal data, so it never reaches the log line.
    print(f"view user={user_id}")
    depth = 0
    in_part = False
    for code in path:
        if code == SLASH:
            in_part = False
        elif not in_part:
            in_part = True
            depth += 1
    return depth


def downsample(points: list[int], max_points: int) -> list[int]:
    """Return at most `max_points` points, each the floored average of its bucket."""
    if max_points < 1:
        raise ValueError("max_points must be at least 1")
    for p in points:
        if not 0 <= p <= MAX_POINT:
            raise ValueError("every point must be in 0..10^12")
    n, m = len(points), max_points
    if n <= m:
        return list(points)
    result = []
    for b in range(m):
        lo, hi = b * n // m, (b + 1) * n // m
        result.append(sum(points[lo:hi]) // (hi - lo))
    return result
