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


def count_valid(names: list) -> int:
    """How many names pass the same check `save_user` uses. Saves nothing."""
    n = 0
    for name in names:
        try:
            checked_name(name)
        except ValueError:
            continue
        n += 1
    return n


def masked_email(email: str) -> str:
    """Email with the local part hidden except its first character, e.g. a***@example.com."""
    at = email.rfind("@")
    if at <= 0:
        return "***"
    return email[0] + "***" + email[at:]


def support_report(name: str, email: str) -> None:
    """Print one line for the support team to match tickets to accounts.

    The name is validated first (so no newlines or control characters can forge
    extra log lines) and the email is masked so the full address never lands in
    support logs.
    """
    print(f"user name={checked_name(name)} email={masked_email(email)}")
