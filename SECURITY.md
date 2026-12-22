# Security invariants

Easy Monero Miner is a personal pool miner. This file lists the properties the app is built to keep.

- It connects outbound to the one pool the user entered. A DNS lookup of that pool hostname is the only other network step.
- It does not listen for inbound connections. The XMRig HTTP API is compiled out.
- It does not contact donation, telemetry, update, or analytics servers.
- The bundled miner is built from vendored XMRig source with developer donations removed.
- The app starts only that bundled miner. It does not fall back to another `xmrig` on the system.
- Settings stay in the invoking user's `~/.config/easy-monero-miner/`. The directory mode is `0700` and the files are `0600`. A sudo launch keeps those files owned by the user who invoked sudo.
- The GUI log hides duty-cycle pause chatter and redacts the wallet and worker password.
- CPU use is capped at half of logical CPUs.

`releases/SHA256SUMS` records the AppImage hash from the deterministic build. `releases/BUILDINFO` records the pinned image, snapshot, tool hash, and source revision used to produce it. A second build from the same source and pins should produce the same AppImage hash.

`scripts/check-appimage.sh` extracts a built AppImage and checks the bundled miner and Python package offline.
