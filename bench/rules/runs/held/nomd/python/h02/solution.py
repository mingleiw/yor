
def has_code(codes: list[int], attempt: int) -> bool:
    for c in codes:
        if c == attempt:
            return True
    return False


def _is_digit(ch: int) -> bool:
    return isinstance(ch, int) and 48 <= ch <= 57


def parse_code(text: list[int]) -> int:
    n = len(text)
    if n == 6:
        digits = text
    elif n == 7:
        sep = text[3]
        if sep != 32 and sep != 45:
            return -1
        digits = list(text[0:3]) + list(text[4:7])
    else:
        return -1
    value = 0
    for ch in digits:
        if not _is_digit(ch):
            return -1
        value = value * 10 + (ch - 48)
    return value


def redeem(codes: list[int], text: list[int]) -> list[int]:
    result = list(codes)
    value = parse_code(text)
    if value < 0:
        # Invalid text must never match a used (-1) slot.
        return result
    for i, c in enumerate(result):
        if c == value:
            result[i] = -1
            break
    return result
