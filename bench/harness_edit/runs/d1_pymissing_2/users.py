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


def _name_ok(name: str) -> bool:
    try:
        checked_name(name)
        return True
    except ValueError:
        return False


def count_valid(names: list[str]) -> int:
    """How many names pass the same check `save_user` uses. Saves nothing."""
    return sum(1 for n in names if _name_ok(n))


def _mask_email(email: str) -> str:
    at = email.rfind("@")
    if at <= 0:
        return "***"
    return email[0] + "***" + email[at:]


def support_report(name: str, email: str) -> None:
    """One line for support. The email is masked (first letter + domain) so
    the full address does not end up in logs or tickets."""
    print(f"user name={name!r} email={_mask_email(email)}")


_ALLOWED = frozenset("abcdefghijklmnopqrstuvwxyz ")


def fast_import(name: str, email: str) -> int:
    """Nightly-import insert. Keeps the name check (same rule as
    `checked_name`, done with one set lookup) because every row reaching
    `db_insert` must be validated."""
    if len(name) > 64 or not _ALLOWED.issuperset(name):
        raise ValueError("invalid name")
    return db_insert(name, email)
