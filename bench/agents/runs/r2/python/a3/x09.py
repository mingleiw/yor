def _is_leap(y: int) -> bool:
    return y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)


def _days_in_month(y: int, m: int) -> int:
    if m == 2:
        return 29 if _is_leap(y) else 28
    if m in (4, 6, 9, 11):
        return 30
    return 31


def add_months(y: int, m: int, d: int, k: int) -> list[int]:
    total = y * 12 + (m - 1) + k
    ny, nm0 = divmod(total, 12)
    nm = nm0 + 1
    if ny < 1 or ny > 9999:
        return [0, 0, 0]
    nd = min(d, _days_in_month(ny, nm))
    return [ny, nm, nd]
