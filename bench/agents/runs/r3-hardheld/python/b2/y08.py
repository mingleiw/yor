def _count_upto(N: int) -> int:
    """Number of palindromes x with 0 <= x <= N."""
    if N < 0:
        return 0
    if N < 10:
        return N + 1
    s = str(N)
    d = len(s)
    total = 10  # 0..9
    for k in range(2, d):
        total += 9 * 10 ** ((k + 1) // 2 - 1)
    h = (d + 1) // 2
    prefix = int(s[:h])
    total += prefix - 10 ** (h - 1)
    ps = s[:h]
    pal = ps + (ps[:-1] if d % 2 else ps)[::-1]
    if int(pal) <= N:
        total += 1
    return total


def palindrome_count(lo: int, hi: int) -> int:
    if hi < lo:
        return 0
    return _count_upto(hi) - _count_upto(lo - 1)
