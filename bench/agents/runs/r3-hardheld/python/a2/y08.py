def _count_upto(N: int) -> int:
    """Number of palindromes x with 0 <= x <= N."""
    if N < 0:
        return 0
    if N < 10:
        return N + 1
    s = str(N)
    L = len(s)
    total = 10  # length 1: 0..9
    for l in range(2, L):
        total += 9 * 10 ** ((l + 1) // 2 - 1)
    k = (L + 1) // 2
    h = int(s[:k])
    total += h - 10 ** (k - 1)
    hs = str(h)
    pal = hs + (hs[:-1] if L % 2 else hs)[::-1]
    if int(pal) <= N:
        total += 1
    return total


def palindrome_count(lo: int, hi: int) -> int:
    if hi < lo:
        return 0
    return _count_upto(hi) - _count_upto(lo - 1)
