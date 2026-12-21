import time
import unittest

from easy_monero_miner.limits import logical_cpu_count, max_threads
from easy_monero_miner.paths import find_xmrig
from easy_monero_miner.settings import Settings
from easy_monero_miner.supervisor import MinerSupervisor
from tests.test_network_isolation import MockPool, _wallet


class RuntimeGuardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            cls.binary = find_xmrig()
        except FileNotFoundError:
            cls.binary = None

    def setUp(self):
        if self.binary is None:
            self.skipTest("patched xmrig binary is not built yet")
        self.pool = MockPool()
        self.pool.start()
        self.supervisor = MinerSupervisor()

    def tearDown(self):
        if getattr(self, "supervisor", None):
            self.supervisor.stop()
        if getattr(self, "pool", None):
            self.pool.stop()

    def _settings(self, **kwargs):
        data = dict(
            pool_url=f"{self.pool.host}:{self.pool.port}",
            wallet=_wallet(),
            worker="runtime-test",
            threads=1,
            duty_enabled=False,
            duty_min=10,
            duty_max=20,
            tls=False,
        )
        data.update(kwargs)
        return Settings(**data)

    def test_supervisor_rejects_more_than_half_nproc(self):
        too_many = max_threads(logical_cpu_count()) + 1
        with self.assertRaises(ValueError):
            self.supervisor.start(self._settings(threads=too_many), randomx_mode="light", xmrig_path=self.binary)
        self.assertFalse(self.supervisor.running)

    def test_duty_cycle_pauses_and_resumes(self):
        self.supervisor.start(
            self._settings(duty_enabled=True, duty_min=10, duty_max=20),
            randomx_mode="light",
            xmrig_path=self.binary,
        )
        deadline = time.time() + 12
        paused = False
        resumed = False
        while time.time() < deadline:
            text = "\n".join(self.supervisor.log_lines).lower()
            paused = paused or "paused" in text
            resumed = resumed or "resumed" in text
            if paused and resumed:
                break
            time.sleep(0.2)
        self.assertTrue(paused, "duty cycle never paused the miner")
        self.assertTrue(resumed, "duty cycle never resumed the miner")
        self.assertGreaterEqual(self.supervisor.current_duty, 10)
        self.assertLessEqual(self.supervisor.current_duty, 20)


if __name__ == "__main__":
    unittest.main()
