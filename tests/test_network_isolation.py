import os
import socket
import subprocess
import sys
import threading
import time
import unittest
from pathlib import Path

from easy_monero_miner.paths import find_xmrig
from easy_monero_miner.settings import Settings
from easy_monero_miner.sockets import established_sockets, listening_sockets
from easy_monero_miner.supervisor import MinerSupervisor


class MockPool:
    def __init__(self) -> None:
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind(("127.0.0.1", 0))
        self._sock.listen(5)
        self._sock.settimeout(0.5)
        self.host, self.port = self._sock.getsockname()
        self.connections = 0
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._serve, daemon=True)
        self._clients: list[socket.socket] = []

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        try:
            self._sock.close()
        except OSError:
            pass
        for client in self._clients:
            try:
                client.close()
            except OSError:
                pass
        self._thread.join(timeout=2)

    def _serve(self) -> None:
        while not self._stop.is_set():
            try:
                client, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            self.connections += 1
            self._clients.append(client)


def _wallet() -> str:
    return "48TestWalletAddressForUnitTestsOnlyXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX"


class NetworkIsolationTests(unittest.TestCase):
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

    def test_miner_talks_only_to_user_pool_and_does_not_listen(self):
        settings = Settings(
            pool_url=f"{self.pool.host}:{self.pool.port}",
            wallet=_wallet(),
            worker="isolation-test",
            threads=1,
            duty_enabled=False,
            duty_min=40,
            duty_max=60,
            tls=False,
        )
        self.supervisor.start(settings, randomx_mode="light", xmrig_path=self.binary)

        deadline = time.time() + 45
        established = []
        while time.time() < deadline:
            pid = self.supervisor.pid
            if pid:
                listening = listening_sockets(pid)
                self.assertEqual(listening, [], f"miner opened listening sockets: {listening}")
                established = established_sockets(pid)
                remotes = {(sock.remote_ip, sock.remote_port) for sock in established}
                unexpected = {
                    remote
                    for remote in remotes
                    if remote != (self.pool.host, self.pool.port)
                }
                self.assertEqual(unexpected, set(), f"unexpected outbound connections: {unexpected}")
                if remotes == {(self.pool.host, self.pool.port)}:
                    break
            time.sleep(0.25)
        else:
            self.fail(
                "miner never established a single connection to the mock pool; "
                f"log={list(self.supervisor.log_lines)[-20:]}"
            )

        # Hold the process briefly and keep checking that no second destination appears.
        hold_until = time.time() + 3
        while time.time() < hold_until:
            pid = self.supervisor.pid
            self.assertIsNotNone(pid)
            self.assertEqual(listening_sockets(pid), [])
            remotes = {(sock.remote_ip, sock.remote_port) for sock in established_sockets(pid)}
            self.assertTrue(remotes.issubset({(self.pool.host, self.pool.port)}))
            self.assertLessEqual(len(remotes), 1)
            time.sleep(0.25)

        self.assertGreaterEqual(self.pool.connections, 1)

    def test_miner_cannot_reach_beyond_loopback_namespace(self):
        if os.environ.get("EMM_NETNS") != "1":
            probe = subprocess.run(
                ["unshare", "-rn", "true"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            if probe.returncode != 0:
                self.skipTest("user network namespaces are unavailable")
            rerun = subprocess.run(
                [
                    "unshare", "-rn", "bash", "-lc",
                    "ip link set lo up && EMM_NETNS=1 "
                    + sys.executable
                    + " -m unittest tests.test_network_isolation.NetworkIsolationTests.test_miner_cannot_reach_beyond_loopback_namespace",
                ],
                cwd=str(Path(__file__).resolve().parent.parent),
                check=False,
            )
            self.assertEqual(rerun.returncode, 0)
            return

        with self.assertRaises(OSError):
            socket.create_connection(("1.1.1.1", 443), timeout=1)
        self.test_miner_talks_only_to_user_pool_and_does_not_listen()


if __name__ == "__main__":
    unittest.main()
