"""Inspect a process's TCP sockets using /proc. Used by tests and diagnostics."""

from __future__ import annotations

import socket
from dataclasses import dataclass
from pathlib import Path


TCP_LISTEN = "0A"
TCP_ESTABLISHED = "01"


@dataclass(frozen=True)
class TcpSocket:
    local_ip: str
    local_port: int
    remote_ip: str
    remote_port: int
    state: str
    inode: str
    ipv6: bool


def _decode_ip(value: str, ipv6: bool) -> str:
    raw = bytes.fromhex(value)
    if ipv6:
        packed = b"".join(raw[i : i + 4][::-1] for i in range(0, 16, 4))
        return socket.inet_ntop(socket.AF_INET6, packed)
    return socket.inet_ntop(socket.AF_INET, raw[::-1])


def _parse_table(path: Path, ipv6: bool, inodes: set[str] | None = None) -> list[TcpSocket]:
    sockets: list[TcpSocket] = []
    if not path.is_file():
        return sockets
    lines = path.read_text(encoding="utf-8").splitlines()[1:]
    for line in lines:
        fields = line.split()
        if len(fields) < 10:
            continue
        inode = fields[9]
        if inodes is not None and inode not in inodes:
            continue
        local_ip_hex, local_port_hex = fields[1].split(":")
        remote_ip_hex, remote_port_hex = fields[2].split(":")
        sockets.append(
            TcpSocket(
                local_ip=_decode_ip(local_ip_hex, ipv6),
                local_port=int(local_port_hex, 16),
                remote_ip=_decode_ip(remote_ip_hex, ipv6),
                remote_port=int(remote_port_hex, 16),
                state=fields[3],
                inode=inode,
                ipv6=ipv6,
            )
        )
    return sockets


def process_tcp_sockets(pid: int) -> list[TcpSocket]:
    fd_dir = Path(f"/proc/{pid}/fd")
    inodes: set[str] = set()
    if not fd_dir.is_dir():
        return []
    for entry in fd_dir.iterdir():
        try:
            target = entry.readlink()
        except OSError:
            continue
        text = str(target)
        if text.startswith("socket:[") and text.endswith("]"):
            inodes.add(text[8:-1])
    return _parse_table(Path("/proc/net/tcp"), False, inodes) + _parse_table(
        Path("/proc/net/tcp6"), True, inodes
    )


def listening_sockets(pid: int) -> list[TcpSocket]:
    return [sock for sock in process_tcp_sockets(pid) if sock.state == TCP_LISTEN]


def established_sockets(pid: int) -> list[TcpSocket]:
    return [sock for sock in process_tcp_sockets(pid) if sock.state == TCP_ESTABLISHED]
