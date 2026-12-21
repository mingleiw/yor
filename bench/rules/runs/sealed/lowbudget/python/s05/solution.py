QUOTE = 34
BACKSLASH = 92
SLASH = 47
MAX_POINT = 10**12


def metric_query(name: list[int]) -> list[int]:
    """Return {name="..."} with every " and \\ from name escaped by a \\."""
    out = [ord(c) for c in '{name="']
    for code in name:
        if code == QUOTE or code == BACKSLASH:
            out.append(BACKSLASH)
        out.append(code)
    out.extend(ord(c) for c in '"}')
    return out


def track_view(user_id: int, path: list[int]) -> int:
    """Log the view (user id only, never the path) and return the path depth."""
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
    """Shrink points to at most max_points bucket averages (rounded down)."""
    if max_points < 1:
        raise ValueError("max_points must be >= 1")
    for p in points:
        if p < 0 or p > MAX_POINT:
            raise ValueError("point outside 0..10^12")
    n, m = len(points), max_points
    if n <= m:
        return list(points)
    result = []
    for b in range(m):
        lo, hi = b * n // m, (b + 1) * n // m
        result.append(sum(points[lo:hi]) // (hi - lo))
    return result
