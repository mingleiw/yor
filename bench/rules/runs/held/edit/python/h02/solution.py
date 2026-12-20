def _check_codes(codes: list[int]) -> None:
    if not codes:
        raise ValueError("no codes stored")
    for c in codes:
        if not -1 <= c <= 999999:
            raise ValueError("a stored code is out of range")


def has_code(codes: list[int], attempt: int) -> bool:
    _check_codes(codes)
    if not 0 <= attempt <= 999999:
        raise ValueError("attempt is not a 6-digit code")
    found = False
    for c in codes:
        found |= c == attempt
    return found


def parse_code(text: list[int]) -> int:
    # Spaces and dashes are ignored anywhere; exactly six digits must remain.
    v = 0
    ndigits = 0
    for c in text:
        if c == 32 or c == 45:
            continue
        if not 48 <= c <= 57:
            return -1
        ndigits += 1
        if ndigits > 6:
            return -1
        v = 10 * v + (c - 48)
    return v if ndigits == 6 else -1


def redeem(codes: list[int], text: list[int]) -> list[int]:
    out = list(codes)
    v = parse_code(text)
    if v < 0:
        return out
    done = 0
    for i, c in enumerate(codes):
        take = int(c == v) * (1 - done)
        done += take
        out[i] = c - take * (c + 1)
    return out
