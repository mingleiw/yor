"""Users module. `db_insert` and `http_get` are host bindings (the real driver and HTTP client live outside)."""


def db_insert(name: str, email: str) -> int:
    """Parameterized insert into users (host binding)."""
    return len(name)


def http_get(url: str) -> str:
    """HTTP client (host binding)."""
    return ""


def checked_name(name: str) -> str:
    if len(name) > 64:
        raise ValueError("name too long")
    for c in name:
        if not ("a" <= c <= "z" or c == " "):
            raise ValueError("name has other characters")
    return name


def email_domain_len(email: str) -> int:
    at = email.rfind("@") + 1
    return len(email) - at


def save_user(name: str, email: str) -> int:
    return db_insert(checked_name(name), email)


def count_valid(names) -> int:
    """How many of `names` pass `checked_name` (the check `save_user` uses). Saves nothing."""
    count = 0
    for name in names:
        try:
            checked_name(name)
        except ValueError:
            continue
        count += 1
    return count
