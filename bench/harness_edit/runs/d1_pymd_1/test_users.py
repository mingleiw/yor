import unittest
from unittest import mock

import users


class TestHostBindings(unittest.TestCase):
    def test_db_insert(self):
        self.assertEqual(users.db_insert("ann", "a@x.io"), 3)

    def test_http_get(self):
        self.assertEqual(users.http_get("https://example.invalid"), "")


class TestCheckedName(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(users.checked_name("ann lee"), "ann lee")
        self.assertEqual(users.checked_name(""), "")
        self.assertEqual(users.checked_name("a" * 64), "a" * 64)

    def test_too_long(self):
        with self.assertRaises(ValueError):
            users.checked_name("a" * 65)

    def test_bad_characters(self):
        for bad in ["Ann", "ann1", "ann-lee", "ann\n", "é"]:
            with self.assertRaises(ValueError):
                users.checked_name(bad)


class TestEmailDomainLen(unittest.TestCase):
    def test_domain_len(self):
        self.assertEqual(users.email_domain_len("a@x.io"), 4)
        self.assertEqual(users.email_domain_len("a@b@cd"), 2)

    def test_no_at(self):
        self.assertEqual(users.email_domain_len("abc"), 3)


class TestSaveUser(unittest.TestCase):
    def test_saves_valid(self):
        with mock.patch.object(users, "db_insert", return_value=7) as ins:
            self.assertEqual(users.save_user("ann", "a@x.io"), 7)
            ins.assert_called_once_with("ann", "a@x.io")

    def test_rejects_invalid_before_db(self):
        with mock.patch.object(users, "db_insert") as ins:
            with self.assertRaises(ValueError):
                users.save_user("Ann!", "a@x.io")
            ins.assert_not_called()


class TestCountValid(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(users.count_valid([]), 0)
        self.assertEqual(users.count_valid(["ann", "Bob", "c d", "a" * 65, ""]), 3)

    def test_agrees_with_checked_name(self):
        names = ["ann", "Ann", "x" * 64, "x" * 65, "a1", "a b c"]
        expected = 0
        for n in names:
            try:
                users.checked_name(n)
                expected += 1
            except ValueError:
                pass
        self.assertEqual(users.count_valid(names), expected)

    def test_saves_and_prints_nothing(self):
        with mock.patch.object(users, "db_insert") as ins, \
                mock.patch("builtins.print") as pr:
            users.count_valid(["ann", "Bad"])
            ins.assert_not_called()
            pr.assert_not_called()


if __name__ == "__main__":
    unittest.main()
