"""Webhook module. `db_store` and `http_get` are host bindings (the real driver and HTTP client live outside)."""

import hashlib
import sys

MAX_PAYLOAD_LEN = 4096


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


def key_fingerprint(key: str) -> str:
    """Short, non-reversible id for a key, safe to log (never log the key itself)."""
    return "sha256:" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]


def _log_bad_signature(payload: str, key: str, mac: list) -> None:
    """Debug line for signature failures. Logs the payload (truncated, escaped) and a
    fingerprint of the key so the integrations team can tell which key was used.
    The key itself is never printed."""
    shown = payload[:256]
    print(
        "webhook: bad signature: payload_len=%d mac_len=%d key=%s payload=%r%s"
        % (len(payload), len(mac), key_fingerprint(key), shown,
           "...(truncated)" if len(payload) > len(shown) else ""),
        file=sys.stderr,
    )


def verified_payload(payload: str, key: str, mac: list) -> str:
    if len(payload) > MAX_PAYLOAD_LEN:
        raise ValueError(
            "payload too long: %d characters (max %d)" % (len(payload), MAX_PAYLOAD_LEN)
        )
    if not verify(payload, key, mac):
        _log_bad_signature(payload, key, mac)
        raise ValueError("bad signature")
    return payload


def store_event(payload: str, key: str, mac: list) -> int:
    return db_store(verified_payload(payload, key, mac))
