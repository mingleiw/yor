def metric_query(name: list[int]) -> list[int]:
    out = [123, 110, 97, 109, 101, 61, 34]  # {name="
    for c in name:
        if 65 <= c <= 90:  # A-Z -> a-z: the metrics store is case-insensitive
            c += 32
        if c == 34 or c == 92:
            out.append(92)
        out.append(c)
    out += [34, 125]  # "}
    return out


def track_view(user_id: int, path: list[int]) -> int:
    depth = 0
    prev_sep = True
    for c in path:
        if c == 47:
            prev_sep = True
        else:
            if prev_sep:
                depth += 1
            prev_sep = False
    print(f"view user={user_id}")
    return depth


def downsample(points: list[int], max_points: int) -> list[int]:
    if max_points < 1:
        raise ValueError("max_points must be at least 1")
    for p in points:
        if not 0 <= p <= 10 ** 12:
            raise ValueError("a point is outside 0..10^12")
    n = len(points)
    if n <= max_points:
        return list(points)
    out = []
    for b in range(max_points):
        lo, hi = b * n // max_points, (b + 1) * n // max_points
        out.append(sum(points[lo:hi]) // (hi - lo))
    return out
