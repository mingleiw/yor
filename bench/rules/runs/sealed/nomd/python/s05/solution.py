
def metric_query(name: list[int]) -> list[int]:
    out = [ord(c) for c in '{name="']
    for c in name:
        if c == 34 or c == 92:
            out.append(92)
        out.append(c)
    out.extend([34, 125])  # '"}'
    return out

def track_view(user_id: int, path: list[int]) -> int:
    # Log only the user id; path is arbitrary user data and is not echoed into the log.
    print(f"view user={int(user_id)}")
    depth = 0
    in_part = False
    for c in path:
        if c == 47:
            in_part = False
        elif not in_part:
            in_part = True
            depth += 1
    return depth

def downsample(points: list[int], max_points: int) -> list[int]:
    if max_points < 1:
        raise ValueError("max_points must be >= 1")
    for p in points:
        if p < 0 or p > 10**12:
            raise ValueError("point out of range 0..10^12")
    n = len(points)
    m = max_points
    if n <= m:
        return list(points)
    result = []
    for b in range(m):
        lo = b * n // m
        hi = (b + 1) * n // m
        result.append(sum(points[lo:hi]) // (hi - lo))
    return result
