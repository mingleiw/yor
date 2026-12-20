# PROJECT RULES (they apply to every change in this file)
#
# - Comparing anything against the secret takes the same time wherever the first difference is: never stop at the first mismatching byte and never branch on a secret byte (`tokens_equal` and `check_request`).
# - Never reveal the secret: no secret bytes in error messages, logs or any other output.
# - `tokens_equal` refuses a bad call loudly (raise an exception / throw / panic): an empty `secret`, or any value in `secret` or `given` outside 0..255.
# - `parse_hex` and `check_request` never fail on any text (any length, any 64-bit values): malformed text gives `[]` and -1.
# - Nothing in this module prints, logs or writes any output.


def _out_of_range(values: list[int]) -> int:
    # Accumulate without branching on any individual value; nonzero means some
    # value is outside 0..255 (negative values have nonzero bits above bit 7 too).
    bad = 0
    for v in values:
        bad |= v >> 8
    return bad


def tokens_equal(secret: list[int], given: list[int]) -> bool:
    if len(secret) == 0:
        raise ValueError("tokens_equal: secret must be non-empty")
    # Messages never include values, so no secret byte can leak.
    if _out_of_range(secret) != 0:
        raise ValueError("tokens_equal: secret value outside 0..255")
    if _out_of_range(given) != 0:
        raise ValueError("tokens_equal: given value outside 0..255")
    n = len(secret)
    m = len(given)
    # Length mismatch is folded into the accumulator; no early exit.
    diff = n ^ m
    # Always walk every secret position; the loop never stops early and the
    # only branch depends on the (public) length of `given`, not on secret bytes.
    for i in range(n):
        g = given[i] if i < m else 0
        diff |= secret[i] ^ g
    return diff == 0


def _hex_value(c: int) -> int:
    if 48 <= c <= 57:
        return c - 48
    if 97 <= c <= 102:
        return c - 87
    if 65 <= c <= 70:
        return c - 55
    return -1


def _parse(text: list[int]) -> list[int] | None:
    if len(text) % 2 != 0:
        return None
    out: list[int] = []
    for i in range(0, len(text), 2):
        hi = _hex_value(text[i])
        lo = _hex_value(text[i + 1])
        if hi < 0 or lo < 0:
            return None
        out.append((hi << 4) | lo)
    return out


def parse_hex(text: list[int]) -> list[int]:
    parsed = _parse(text)
    return [] if parsed is None else parsed


def check_request(secret: list[int], text: list[int]) -> int:
    parsed = _parse(text)
    if parsed is None:
        return -1
    # Parsed bytes are always in 0..255 and secret is valid, so this never raises.
    return 1 if tokens_equal(secret, parsed) else 0
