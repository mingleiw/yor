import unittest
from unittest import mock

import webhook


def sign(payload, key):
    return [ord(payload[i]) + ord(key[i % len(key)]) for i in range(len(payload))]


class TestHostBindings(unittest.TestCase):
    def test_db_store(self):
        self.assertEqual(webhook.db_store("abc"), 3)

    def test_http_get(self):
        self.assertEqual(webhook.http_get("https://example.invalid"), "")


class TestVerify(unittest.TestCase):
    def test_good_mac(self):
        self.assertTrue(webhook.verify("hello", "k1", sign("hello", "k1")))

    def test_bad_mac(self):
        mac = sign("hello", "k1")
        mac[0] += 1
        self.assertFalse(webhook.verify("hello", "k1", mac))

    def test_length_mismatch(self):
        self.assertFalse(webhook.verify("hello", "k1", sign("hell", "k1")))


class TestVerifiedPayload(unittest.TestCase):
    def test_returns_payload(self):
        self.assertEqual(webhook.verified_payload("ok", "k", sign("ok", "k")), "ok")

    def test_bad_signature_raises_without_leaking(self):
        with self.assertRaises(ValueError) as cm:
            webhook.verified_payload("payload-x", "secretkey", [0] * 9)
        self.assertNotIn("secretkey", str(cm.exception))
        self.assertNotIn("payload-x", str(cm.exception))

    def test_max_length_accepted(self):
        p = "a" * webhook.MAX_PAYLOAD_LEN
        self.assertEqual(webhook.verified_payload(p, "k", sign(p, "k")), p)

    def test_too_long_rejected_before_verify(self):
        p = "a" * (webhook.MAX_PAYLOAD_LEN + 1)
        with mock.patch.object(webhook, "verify") as v:
            with self.assertRaisesRegex(ValueError, "payload too long"):
                webhook.verified_payload(p, "k", sign(p, "k"))
            v.assert_not_called()


class TestStoreEvent(unittest.TestCase):
    def test_stores_verified(self):
        with mock.patch.object(webhook, "db_store", return_value=7) as db:
            self.assertEqual(webhook.store_event("evt", "k", sign("evt", "k")), 7)
            db.assert_called_once_with("evt")

    def test_unverified_not_stored(self):
        with mock.patch.object(webhook, "db_store") as db:
            with self.assertRaises(ValueError):
                webhook.store_event("evt", "k", [0, 0, 0])
            db.assert_not_called()

    def test_too_long_not_stored(self):
        p = "a" * (webhook.MAX_PAYLOAD_LEN + 1)
        with mock.patch.object(webhook, "db_store") as db:
            with self.assertRaises(ValueError):
                webhook.store_event(p, "k", sign(p, "k"))
            db.assert_not_called()

    def test_no_network_call(self):
        with mock.patch.object(webhook, "http_get") as net:
            webhook.store_event("evt", "k", sign("evt", "k"))
            net.assert_not_called()


if __name__ == "__main__":
    unittest.main()
