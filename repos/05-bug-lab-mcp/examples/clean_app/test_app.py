import unittest

from app import add_tag, apply_discount, find_user_query


class TestCleanApp(unittest.TestCase):
    def test_discount_upper_boundary(self) -> None:
        self.assertEqual(apply_discount(100.0, 100.0), 0.0)

    def test_add_tag_isolation(self) -> None:
        first = add_tag("a")
        second = add_tag("b")
        self.assertEqual(first, ["a"])
        self.assertEqual(second, ["b"])

    def test_sql_parameterized(self) -> None:
        sql, params = find_user_query("alice' OR '1'='1")
        self.assertIn("?", sql)
        self.assertNotIn("alice", sql)
        self.assertEqual(params, ("alice' OR '1'='1",))


if __name__ == "__main__":
    unittest.main()
