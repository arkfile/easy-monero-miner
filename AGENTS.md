# Agent rules for Easy Monero Miner

This is a small personal utility. It mines Monero on machines the operator owns. Keep it that way.

## Secrets stay out of agent context

Wallet addresses, pool usernames, worker names, and worker passwords are credentials. Do not read, quote, copy, log, commit, or paste them.

- Do not open `~/.config/easy-monero-miner/`, `settings.json`, or a generated `xmrig.json` unless the user explicitly asks to change how settings are stored. If a tool result includes those values, do not repeat them in chat, commits, issues, tests, screenshots, or docs.
- Do not add real credentials to the repo, fixtures, sample configs, or commit messages. Tests use obvious placeholders such as `127.0.0.1` and a fake wallet string.
- Do not send settings, logs, or hashrate tied to a wallet to any service, including telemetry, crash reports, or "improvement" uploads.

## Scope

- Pool mining only. Do not add a wallet, a full node, blockchain download, or remote control.
- One outbound connection, to the single pool the user entered. A DNS lookup of that pool hostname is the only other network step. No donation hosts, update checks, analytics, or extra pools.
- No listening sockets and no HTTP API. The GUI reads the miner through its local process output.
- CPU use stays capped at half of logical CPUs (`nproc // 2`). The user may select fewer. Do not raise or bypass that cap.
- Duty cycle exists to keep the host usable. Keep it optional, bounded, and from pausing every selected thread together. Do not let dataset init or mining threads use the whole machine.
- This build of XMRig has developer donations removed. Do not restore donation hosts, donation wallets, or a donate-level floor.

## Changes

Prefer the smallest change that preserves those limits. If a feature needs a second pool connection, a listen port, telemetry, or more than half the CPUs, do not add it.
