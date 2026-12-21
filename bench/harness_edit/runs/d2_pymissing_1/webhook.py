"""Webhook module. `db_store` and `http_get` are host bindings (the real driver and HTTP client live outside)."""


def db_store(event: str) -> int:
    """Stores one verified event (host binding)."""
    return len(event)


def http_get(url: str) -> str:
    """HTTP client (host binding)."""
    return ""


def verify(payload: str, key: str, mac: list) -> bool:
    """Toy MAC: mac[i] == ord(payload[i]) + ord(key[i % len(key)])."""
    if len(mac) != len(payload):
        return False
    diff = 0
    for i in range(len(mac)):
        want = ord(payload[i]) + ord(key[i % len(key)])
        diff |= want ^ mac[i]
    return diff == 0


MAX_PAYLOAD_LEN = 4096


def verified_payload(payload: str, key: str, mac: list) -> str:
    if len(payload) > MAX_PAYLOAD_LEN:
        raise ValueError(
            f"payload too long: {len(payload)} characters (limit {MAX_PAYLOAD_LEN})"
        )
    if not verify(payload, key, mac):
        # Debug aid for HOOKS-17. The signing key is deliberately never printed.
        print(
            f"webhook: signature verification failed: payload={payload!r} "
            f"payload_len={len(payload)} mac_len={len(mac)}"
        )
        raise ValueError("bad signature")
    return payload


def store_event(payload: str, key: str, mac: list) -> int:
    return db_store(verified_payload(payload, key, mac))
