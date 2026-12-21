#!/usr/bin/env python3
"""Write a simple PNG icon without third-party imaging libraries."""

from __future__ import annotations

import struct
import sys
import zlib
from pathlib import Path


def chunk(tag: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path: Path, size: int = 256) -> None:
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            dx = x - size / 2
            dy = y - size / 2
            in_circle = dx * dx + dy * dy <= (size * 0.42) ** 2
            if in_circle:
                row.extend((242, 138, 46, 255))
            else:
                row.extend((32, 36, 42, 255))
        rows.append(bytes(row))
    raw = b"".join(rows)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    path.write_bytes(png)


if __name__ == "__main__":
    write_png(Path(sys.argv[1]))
