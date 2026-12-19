_MIN = -(1 << 63)
_MAX = (1 << 63) - 1
_DIGITS = frozenset("0123456789")


def _is_literal(t: str) -> bool:
    body = t[1:] if t.startswith("-") else t
    return len(body) > 0 and all(ch in _DIGITS for ch in body)


def rpn(s: list[int]) -> list[int]:
    text = "".join(chr(c) for c in s)
    tokens = text.split(" ")  # "" -> [""] which is an invalid empty token
    stack: list[int] = []
    for t in tokens:
        if t in ("+", "-", "*", "/", "%"):
            if len(stack) < 2:
                return [1, 0]
            b = stack.pop()
            a = stack.pop()
            if t == "+":
                r = a + b
            elif t == "-":
                r = a - b
            elif t == "*":
                r = a * b
            else:
                if b == 0:
                    return [2, 0]
                q = a // b  # floor division
                r = q if t == "/" else a - b * q
            if r < _MIN or r > _MAX:
                return [3, 0]
            stack.append(r)
        elif _is_literal(t):
            v = int(t, 10)
            if v < _MIN or v > _MAX:
                return [3, 0]
            stack.append(v)
        else:
            return [1, 0]
    if len(stack) != 1:
        return [1, 0]
    return [0, stack[0]]
