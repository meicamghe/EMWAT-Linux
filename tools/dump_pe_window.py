#!/usr/bin/env python3
"""Dump a PE VA window as bytes and aligned DWORD pointer candidates."""
from __future__ import annotations
import pathlib
import struct
import sys
import pefile


def main():
    if len(sys.argv) < 4:
        raise SystemExit("usage: dump_pe_window.py <pe-file> <start-va> <size> [output.md]")
    src = pathlib.Path(sys.argv[1])
    start_va = int(sys.argv[2], 0) & 0xFFFFFFFF
    size = int(sys.argv[3], 0)
    out = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else pathlib.Path("bpl-analysis/PE-window.md")
    blob = src.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    start_rva = start_va - pe.OPTIONAL_HEADER.ImageBase
    start_off = pe.get_offset_from_rva(start_rva)
    data = blob[start_off:start_off + size]
    lines = [
        "# PE VA window dump", "",
        f"- Input: {src}",
        f"- Start VA: 0x{start_va:08X}",
        f"- Start RVA: 0x{start_rva:08X}",
        f"- File offset: 0x{start_off:08X}",
        f"- Requested size: 0x{size:X}; returned bytes: 0x{len(data):X}", "",
        "## Aligned DWORD view", ""
    ]
    for offset in range(0, len(data) - 3, 4):
        value = struct.unpack_from("<I", data, offset)[0]
        va = start_va + offset
        if pe.OPTIONAL_HEADER.ImageBase <= value < pe.OPTIONAL_HEADER.ImageBase + pe.OPTIONAL_HEADER.SizeOfImage:
            interpretation = f"absolute VA -> 0x{value:08X}"
        elif value < pe.OPTIONAL_HEADER.SizeOfImage:
            interpretation = f"image RVA -> 0x{pe.OPTIONAL_HEADER.ImageBase + value:08X}"
        else:
            interpretation = "non-image/opaque"
        lines.append(f"- 0x{va:08X}: 0x{value:08X} ({interpretation})")
    lines += ["", "## Hex rows", ""]
    for offset in range(0, len(data), 16):
        chunk = data[offset:offset + 16]
        lines.append(f"- 0x{start_va + offset:08X}: {chunk.hex(' ')}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}; bytes={len(data)}")


if __name__ == "__main__":
    main()
