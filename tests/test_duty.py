import unittest

from easy_monero_miner.duty import DutyCycle


class DutyCycleTests(unittest.TestCase):
    def test_disabled_is_full_time(self):
        cycle = DutyCycle(False, 10, 20)
        target, mine_ms, pause_ms = cycle.slice_plan(1000)
        self.assertEqual(target, 100)
        self.assertEqual(mine_ms, 1000)
        self.assertEqual(pause_ms, 0)

    def test_enabled_stays_inside_range(self):
        cycle = DutyCycle(True, 10, 20)
        for _ in range(40):
            target, mine_ms, pause_ms = cycle.slice_plan(1000)
            self.assertGreaterEqual(target, 10)
            self.assertLessEqual(target, 20)
            self.assertEqual(mine_ms + pause_ms, 1000)
            self.assertGreater(pause_ms, 0)

    def test_wide_range_stays_inside_bounds(self):
        cycle = DutyCycle(True, 10, 90)
        seen = set()
        for _ in range(60):
            target, _, _ = cycle.slice_plan(1000)
            self.assertGreaterEqual(target, 10)
            self.assertLessEqual(target, 90)
            seen.add(target)
        self.assertGreater(len(seen), 1)


if __name__ == "__main__":
    unittest.main()
