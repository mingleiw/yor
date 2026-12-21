import unittest
from unittest import mock

import users


class TestUsers(unittest.TestCase):
    def test_db_insert_stub(self):
        self.assertEqual(users.db_insert("ann", "a@x.io"), 3)

    def test_http_get_stub(self):
        self.assertEqual(users.http_get("https://example.invalid"), "")

    def test_checked_name_ok(self):
        self.assertEqual(users.checked_name("ann lee"), "ann lee")
        self.assertEqual(users.checked_name("a" * 64), "a" * 64)

    def test_checked_name_rejects(self):
        with self.assertRaises(ValueError):
            users.checked_name("a" * 65)
        with self.assertRaises(ValueError):
            users.checked_name("Ann")
        with self.assertRaises(ValueError):
            users.checked_name("ann; drop")

    def test_email_domain_len(self):
        self.assertEqual(users.email_domain_len("a@xyz.io"), 6)
        self.assertEqual(users.email_domain_len("noat"), 4)

    def test_save_user(self):
        self.assertEqual(users.save_user("ann", "a@x.io"), 3)
        with self.assertRaises(ValueError):
            users.save_user("Ann!", "a@x.io")

    def test_count_valid(self):
        self.assertEqual(users.count_valid([]), 0)
        self.assertEqual(users.count_valid(["ann", "Bob", "a" * 65, "c d", ""]), 3)

    def test_count_valid_saves_nothing(self):
        with mock.patch.object(users, "db_insert") as ins:
            users.count_valid(["ann", "bob"])
        ins.assert_not_called()


if __name__ == "__main__":
    unittest.main()
