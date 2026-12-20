I64_MIN = -(1 << 63)
I64_MAX = (1 << 63) - 1


def check_int(x, name="value"):
    if type(x) is not int:
        raise TypeError(f"{name} must be int, got {type(x).__name__}")
    if not (I64_MIN <= x <= I64_MAX):
        raise ValueError(f"{name} outside 64-bit range: {x}")
    return x


def check_list(a, name="list"):
    if type(a) is not list:
        raise TypeError(f"{name} must be a list")
    for i, v in enumerate(a):
        check_int(v, f"{name}[{i}]")
    return a
