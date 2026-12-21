# Easy Monero Miner

A small Linux GUI for Monero pool mining. It does not download the blockchain and it does not run a full node. You enter a pool and a wallet address; the app starts a patched XMRig build and shows hashrate.

This is not official XMRig.

## What it does

- Mines to one pool that you choose.
- Caps CPU threads at half of logical CPUs (`nproc / 2`). On an 8-CPU machine you may select 1 to 4 threads. 5 is rejected.
- Lets selected threads run at 100% when duty cycle is off.
- Optional duty cycle, toggleable, with a minimum and maximum between 10% and 90%. Examples: 10-20%, 40-60%, 10-90%.
- Makes no inbound connections. The miner does not open an HTTP API port.
- Talks only to your pool. Hostname pools may need a DNS lookup of that name.

The GUI states this connection policy on the main window.

## License

This project is GPL-3.0-or-later. See `LICENSE` and `NOTICE`.

The miner is a modified copy of XMRig 6.27.0 with developer donations removed. See `vendor/xmrig/MODIFICATIONS.md`.

## Requirements

- x86_64 Linux
- For a source run: Python 3 with tkinter (`python3-tk` on Debian/Ubuntu, `python3-tkinter` on RHEL/Fedora)
- At least 2 logical CPUs
- About 256 MB RAM for RandomX light mode, or about 2.5 GB for fast mode

## Build the AppImage

```bash
./scripts/build-xmrig.sh
```

The script builds the patched miner inside Debian 12 when Podman is available, checks that the binary contains no XMRig donation hosts or donation wallet, then writes:

- `releases/EasyMoneroMiner-0.1.0-x86_64.AppImage`
- `releases/SHA256SUMS`

## Run

From a release AppImage:

```bash
chmod +x releases/EasyMoneroMiner-0.1.0-x86_64.AppImage
./releases/EasyMoneroMiner-0.1.0-x86_64.AppImage
```

If the system has no FUSE support:

```bash
./releases/EasyMoneroMiner-0.1.0-x86_64.AppImage --appimage-extract-and-run
```

From a source checkout:

```bash
python3 -m easy_monero_miner
```

Settings are stored in `~/.config/easy-monero-miner/`.

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The network isolation test starts the patched miner against a local mock pool and checks that the process:

- opens no listening sockets
- makes outbound connections only to that pool

## Notes for VMs

Give the guest enough RAM for RandomX. Hugepages and MSR tweaks often fail inside VMs; the miner continues without them. Keep the guest from taking every host core.
