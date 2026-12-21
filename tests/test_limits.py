import unittest

from easy_monero_miner.limits import max_threads, validate_duty_range, validate_threads


class ThreadCapTests(unittest.TestCase):
    def test_half_of_eight_is_four(self):
        self.assertEqual(max_threads(8), 4)

    def test_one_of_eight_is_allowed(self):
        self.assertEqual(validate_threads(1, 8), 1)

    def test_four_of_eight_is_allowed(self):
        self.assertEqual(validate_threads(4, 8), 4)

    def test_five_of_eight_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_threads(5, 8)

    def test_eight_of_eight_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_threads(8, 8)

    def test_zero_threads_rejected(self):
        with self.assertRaises(ValueError):
            validate_threads(0, 8)

    def test_single_cpu_cannot_mine(self):
        self.assertEqual(max_threads(1), 0)
        with self.assertRaises(ValueError):
            validate_threads(1, 1)

    def test_two_cpus_allow_one_thread(self):
        self.assertEqual(validate_threads(1, 2), 1)
        with self.assertRaises(ValueError):
            validate_threads(2, 2)


class DutyRangeTests(unittest.TestCase):
    def test_tight_range(self):
        self.assertEqual(validate_duty_range(10, 20), (10, 20))

    def test_wide_range(self):
        self.assertEqual(validate_duty_range(10, 90), (10, 90))

    def test_middle_range(self):
        self.assertEqual(validate_duty_range(40, 60), (40, 60))

    def test_below_ten_rejected(self):
        with self.assertRaises(ValueError):
            validate_duty_range(9, 20)

    def test_above_ninety_rejected(self):
        with self.assertRaises(ValueError):
            validate_duty_range(10, 91)

    def test_inverted_range_rejected(self):
        with self.assertRaises(ValueError):
            validate_duty_range(50, 40)


if __name__ == "__main__":
    unittest.main()
