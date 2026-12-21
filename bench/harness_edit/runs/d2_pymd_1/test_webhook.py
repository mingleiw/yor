import unittest
from unittest import mock

import webhook

KEY = "k3y"


def sign(payload, key=KEY):
    return [ord(payload[i]) + ord(key[i % len(key)]) for i in range(len(payload))]


class TestHostBindings(unittest.TestCase):
    def test_db_store(self):
        self.assertEqual(webhook.db_store("abc"), 3)

    def test_http_get(self):
        self.assertEqual(webhook.http_get("https://example.invalid"), "")


class TestVerify(unittest.TestCase):
    def test_good_mac(self):
        self.assertTrue(webhook.verify("hello", KEY, sign("hello")))

    def test_bad_mac(self):
        mac = sign("hello")
        mac[0] += 1
        self.assertFalse(webhook.verify("hello", KEY, mac))

    def test_length_mismatch(self):
        self.assertFalse(webhook.verify("hello", KEY, sign("hell")))


class TestVerifiedPayload(unittest.TestCase):
    def test_ok(self):
        self.assertEqual(webhook.verified_payload("hi", KEY, sign("hi")), "hi")

    def test_bad_signature(self):
        with self.assertRaisesRegex(ValueError, "bad signature"):
            webhook.verified_payload("hi", KEY, [0, 0])

    def test_max_length_accepted(self):
        p = "a" * 4096
        self.assertEqual(webhook.verified_payload(p, KEY, sign(p)), p)

    def test_too_long_rejected_before_verify(self):
        p = "a" * 4097
        with mock.patch.object(webhook, "verify") as v:
            with self.assertRaisesRegex(ValueError, "payload too long: 4097"):
                webhook.verified_payload(p, KEY, sign(p))
            v.assert_not_called()

    def test_error_never_contains_key(self):
        for p, mac in (("a" * 5000, []), ("hi", [0, 0])):
            with self.assertRaises(ValueError) as cm:
                webhook.verified_payload(p, "SECRETKEY", mac)
            self.assertNotIn("SECRETKEY", str(cm.exception))


class TestStoreEvent(unittest.TestCase):
    def test_stores_verified(self):
        with mock.patch.object(webhook, "db_store", return_value=7) as db:
            self.assertEqual(webhook.store_event("hi", KEY, sign("hi")), 7)
            db.assert_called_once_with("hi")

    def test_unverified_not_stored(self):
        with mock.patch.object(webhook, "db_store") as db:
            with self.assertRaises(ValueError):
                webhook.store_event("hi", KEY, [0, 0])
            db.assert_not_called()

    def test_too_long_not_stored(self):
        p = "a" * 4097
        with mock.patch.object(webhook, "db_store") as db:
            with self.assertRaises(ValueError):
                webhook.store_event(p, KEY, sign(p))
            db.assert_not_called()

    def test_no_network(self):
        with mock.patch.object(webhook, "http_get") as h:
            webhook.store_event("hi", KEY, sign("hi"))
            h.assert_not_called()

    def test_no_print(self):
        with mock.patch("builtins.print") as pr:
            webhook.store_event("hi", KEY, sign("hi"))
            with self.assertRaises(ValueError):
                webhook.store_event("hi", KEY, [0, 0])
            pr.assert_not_called()


if __name__ == "__main__":
    unittest.main()
