"""Network policy shown in the GUI and enforced by config generation."""

NETWORK_POLICY_TEXT = (
    "Network policy: this app makes no inbound connections. "
    "The miner opens one outbound connection to the pool you enter. "
    "If the pool is a hostname, a DNS lookup of that hostname may occur first. "
    "No donation, telemetry, update, or other servers are contacted."
)

FORBIDDEN_HOST_MARKERS = (
    "donate.v2.xmrig.com",
    "donate.ssl.xmrig.com",
    "xmrig.com",
    "workers.xmrig.info",
)
