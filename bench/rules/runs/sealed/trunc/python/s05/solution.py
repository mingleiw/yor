"""Dashboard metrics. Text is a list of character codes (64-bit ints)."""

QUOTE = 34
BACKSLASH = 92
SLASH = 47
MAX_POINT = 10**12


def metric_query(name: list[int]) -> list[int]:
    """Return `{name="<escaped name>"}`; every `"` and `\\` in name gets a `\\` before it."""
    out = [ord(c) for c in '{name="']
    for code in name:
        if code == QUOTE or code == BACKSLASH:
            out.append(BACKSLASH)
        out.append(code)
    out.extend(ord(c) for c in '"}')
    return out


def track_view(user_id: int, path: list[int]) -> int:
    """Log the view (user id only, never the raw path) and return the path depth."""
    # Only the integer user id goes into the log line; the user-supplied path is
    # never written, so it cannot inject into or break the log.
    try:
        print(f"view user={int(user_id)}")
    except Exception:
        pass  # logging must never make track_view fail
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
    """Return at most max_points bucket averages (rounded down); raise on a bad call."""
    if max_points < 1:
        raise ValueError(f"max_points must be >= 1, got {max_points}")
    for p in points:
        if p < 0 or p > MAX_POINT:
            raise ValueError(f"point {p} outside 0..10^12")
    n, m = len(points), max_points
    if n <= m:
        return list(points)
    result = []
    for b in range(m):
        lo, hi = b * n // m, (b + 1) * n // m
        result.append(sum(points[lo:hi]) // (hi - lo))
    return result
