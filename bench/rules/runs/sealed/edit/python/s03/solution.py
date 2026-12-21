def audit_record(actor_id: int, action: int, note: list[int]) -> list[int]:
    if actor_id < 1:
        raise ValueError("actor id must be positive")
    if not 1 <= action <= 999:
        raise ValueError("unknown action code")
    body = []
    for c in note:
        if c == 9:
            body.append(32)   # tab becomes a space
        elif c < 32 or c == 127:
            body.append(63)   # ?
        elif c == 124:
            body.append(47)   # | becomes /
        else:
            body.append(c)
    return list(f"{actor_id}|{action}|".encode()) + body


def chain(prev: int, record: list[int]) -> int:
    h = prev
    for c in record:
        h = (h * 131 + c) % 1000000007
    return h


def log_event(actor_id: int, action: int, note: list[int]) -> int:
    print(f"audit actor={actor_id} action={action}")
    return len(note)
