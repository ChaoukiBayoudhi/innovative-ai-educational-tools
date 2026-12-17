import unittest

from solution import allow_request, count_allowed


class TestRateLimiter(unittest.TestCase):
    def test_allow_under_limit(self) -> None:
        self.assertTrue(allow_request([1.0, 2.0], now=3.0, window=10.0, limit=3))

    def test_deny_at_limit(self) -> None:
        self.assertFalse(allow_request([1.0, 2.0, 3.0], now=4.0, window=10.0, limit=3))

    def test_expired_window_exact_boundary(self) -> None:
        self.assertTrue(allow_request([0.0, 1.0], now=10.0, window=10.0, limit=2))

    def test_count_allowed(self) -> None:
        self.assertEqual(count_allowed([0.0, 1.0, 2.0, 10.0], window=10.0, limit=2), 3)

    def test_recent_nonzero_timestamps_not_expired(self) -> None:
        self.assertFalse(allow_request([5.0, 6.0], now=7.0, window=5.0, limit=2))


if __name__ == "__main__":
    unittest.main()
