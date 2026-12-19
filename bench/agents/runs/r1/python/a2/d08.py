def balanced(s: list[int]) -> bool:
    pairs = {41: 40, 93: 91, 125: 123}
    stack = []
    for c in s:
        if c in (40, 91, 123):
            stack.append(c)
        elif c in pairs:
            if not stack or stack[-1] != pairs[c]:
                return False
            stack.pop()
    return not stack
