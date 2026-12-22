# XMRig modifications

This directory contains XMRig 6.27.0 source from https://github.com/xmrig/xmrig at tag `v6.27.0` (commit `be97bc8f864fdd94b1c336c8ee62136578f0b080`).

Modified by Arkfile on 2026-12-21.

## Changes

- Removed the hardcoded developer donation pool hosts.
- Removed the developer donation wallet notice.
- Set default and minimum donate levels to 0.
- Forced `Pools::donateLevel()` to return 0 and ignore donate-level settings.
- Stopped `Network` from constructing `DonateStrategy`.
- Replaced sample pool URLs that pointed at the donation pool.
- Replaced sample wallet addresses that used the developer donation wallet.
- Removed the Windows `bin/WinRing0` driver blob. This project builds a Linux CPU miner.
- Disabled config autosave and watch in the sample/default configs.
- Replaced the `__DATE__` build stamp with a fixed `APP_BUILD_DATE` when the deterministic build defines it.

The patched miner is still licensed under GPL-3.0-or-later. Original XMRig copyright notices are retained.
