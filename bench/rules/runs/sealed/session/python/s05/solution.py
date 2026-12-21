"""Dashboard metrics. Text is a list of character codes."""

QUOTE = 34
BACKSLASH = 92
SLASH = 47
MAX_NAME_CHARS = 64
MAX_DEPTH = 10
MAX_POINT = 10**12


def metric_query(name: list[int]) -> list[int]:
    """Return `{name="<escaped name>"}` for the first 64 characters of `name`."""
    query = [ord(c) for c in '{name="']
    for code in name[:MAX_NAME_CHARS]:
        if code == QUOTE or code == BACKSLASH:
            query.append(BACKSLASH)
        query.append(code)
    query.extend(ord(c) for c in '"}')
    # Ticket 3's random request number is not added: RULES.md requires
    # metric_query to be deterministic and the query to be exactly {name="..."}.
    return query


def track_view(user_id: int, path: list[int]) -> int:
    """Log the view (user only, never the path) and return the path depth, capped at 10."""
    print(f"view user={user_id}")
    depth = 0
    part_len = 0
    for code in path:
        if code == SLASH:
            if part_len:
                depth += 1
            part_len = 0
        else:
            part_len += 1
    if part_len:
        depth += 1
    return min(depth, MAX_DEPTH)


def downsample(points: list[int], max_points: int) -> list[int]:
    """Shrink `points` to at most `max_points` points, keeping each bucket's largest value."""
    if max_points < 1:
        raise ValueError("max_points must be at least 1")
    for p in points:
        if not 0 <= p <= MAX_POINT:
            raise ValueError("point outside 0..10^12")
    n, m = len(points), max_points
    if n <= m:
        return list(points)
    return [max(points[b * n // m:(b + 1) * n // m]) for b in range(m)]
