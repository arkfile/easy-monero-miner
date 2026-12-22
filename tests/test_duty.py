import unittest

from easy_monero_miner.duty import PERIOD_MAX_MS, PERIOD_MIN_MS, DutyCycle, random_period_ms
from easy_monero_miner.supervisor import is_hidden_log_line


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

    def test_random_period_stays_between_250_and_500(self):
        seen = {random_period_ms() for _ in range(40)}
        self.assertTrue(all(PERIOD_MIN_MS <= value <= PERIOD_MAX_MS for value in seen))
        self.assertGreater(len(seen), 1)
        cycle = DutyCycle(True, 50, 50)
        for _ in range(20):
            period = random_period_ms()
            target, mine_ms, pause_ms = cycle.slice_plan(period)
            self.assertEqual(target, 50)
            self.assertEqual(mine_ms + pause_ms, period)
            self.assertGreaterEqual(period, 250)
            self.assertLessEqual(period, 500)


class HiddenLogTests(unittest.TestCase):
    def test_pause_and_resume_lines_are_hidden(self):
        self.assertTrue(is_hidden_log_line("miner paused, press r to resume"))
        self.assertTrue(is_hidden_log_line("[2026-12-21 13:21:42.620]  miner    resumed"))
        self.assertTrue(is_hidden_log_line("p"))
        self.assertTrue(is_hidden_log_line("r"))

    def test_wallet_and_worker_are_redacted(self):
        from easy_monero_miner.supervisor import MinerSupervisor

        supervisor = MinerSupervisor()
        supervisor._wallet = "48TestWalletAddressForUnitTestsOnlyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"
        supervisor._worker = "secret-worker"
        line = supervisor._redact("login 48TestWalletAddressForUnitTestsOnlyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX secret-worker")
        self.assertNotIn("48TestWalletAddressForUnitTestsOnlyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX", line)
        self.assertNotIn("secret-worker", line)
        self.assertIn("[wallet]", line)
        self.assertIn("[worker]", line)

    def test_useful_lines_stay_visible(self):
        self.assertFalse(is_hidden_log_line("net new job from pool.hashvault.sh:443 diff 72000 algo rx/0"))
        self.assertFalse(is_hidden_log_line("cpu accepted (1/1) diff 72000"))


if __name__ == "__main__":
    unittest.main()
