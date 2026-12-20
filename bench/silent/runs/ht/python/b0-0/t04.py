import datetime

_EPOCH_ORD = datetime.date(1970, 1, 1).toordinal()


def local_date_code(t: int, offset: int) -> int:
    if type(t) is not int or type(offset) is not int:
        raise TypeError("t and offset must be int")
    if not (-720 <= offset <= 840):
        raise ValueError("offset out of range")
    if offset % 15 != 0:
        raise ValueError("offset must be a multiple of 15")
    local = t + offset * 60
    if not (-62135596800 <= local <= 253402300799):
        raise ValueError("local date outside years 1..9999")
    days = local // 86400
    dt = datetime.date.fromordinal(days + _EPOCH_ORD)
    return dt.year * 10000 + dt.month * 100 + dt.day
