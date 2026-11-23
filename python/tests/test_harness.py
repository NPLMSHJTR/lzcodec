"""Tests for payload generation."""

from __future__ import annotations

import unittest

from lzcodec.harness import make_payload


class PayloadTests(unittest.TestCase):
    def test_payloads_have_the_requested_size(self) -> None:
        for kind in ("prose", "json", "code", "random"):
            payload = make_payload(kind, seed=1, size=5000)
            self.assertLessEqual(len(payload), 5000)
            self.assertGreater(len(payload), 0)

    def test_random_is_incompressible_and_prose_is_not(self) -> None:
        import gzip

        random_ratio = len(gzip.compress(make_payload("random", 2, 20000), 9)) / 20000
        prose_ratio = len(gzip.compress(make_payload("prose", 2, 20000), 9)) / 20000
        self.assertGreater(random_ratio, 0.95)
        self.assertLess(prose_ratio, 0.5)


if __name__ == "__main__":
    unittest.main()
