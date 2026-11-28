#!/usr/bin/env python3
"""Find absolute, image-RVA, and rel32 references to a PE VA."""
from __future__ import annotations
import pathlib
import struct
import sys
import pefile


def signed32(value: int) -> int:
    return value - 0x100000000 if value & 0x80000000 else value


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: scan_pe_pointer_refs_extended.py <pe-file> <target-va> [output.md]")
    src = pathlib.Path(sys.argv[1])
    target = int(sys.argv[2], 0) & 0xFFFFFFFF
    out = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else "bpl-analysis/PE-pointer-refs-extended.md")
    blob = src.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    image_base = pe.OPTIONAL_HEADER.ImageBase
    rows = []
    for section in pe.sections:
        data = section.get_data()
        if not data:
            continue
        name = section.Name.rstrip(b"\0").decode("ascii", "replace")
        section_va = image_base + section.VirtualAddress
        for offset in range(0, max(0, len(data) - 3)):
            value = struct.unpack_from("<I", data, offset)[0]
            field_va = section_va + offset
            kind = None
            if value == target:
                kind = "absolute VA"
            elif (image_base + value) & 0xFFFFFFFF == target:
                kind = "image RVA"
            elif (field_va + 4 + signed32(value)) & 0xFFFFFFFF == target:
                kind = "rel32 from end of field"
            if kind:
                rows.append((name, field_va, section.PointerToRawData + offset, kind, value, data[max(0, offset - 12):offset].hex(" "), data[offset + 4:min(len(data), offset + 20)].hex(" ")))
    lines = [
        "# Extended PE pointer-reference scan", "",
        f"- Input: {src}",
        f"- Target VA: 0x{target:08X}",
        "- Encodings checked: absolute VA, image-relative RVA, and signed rel32 from the end of the field.",
        "- A byte-pattern hit is a candidate reference, not proof of a live callback or VMT entry.", ""
    ]
    if not rows:
        lines.append("- No matching absolute/RVA/rel32 references found.")
    for index, (name, va, raw, kind, value, before, after) in enumerate(rows, 1):
        lines += [
            f"## Match {index}", "",
            f"- Section: {name}",
            f"- Field VA: 0x{va:08X}",
            f"- File offset: 0x{raw:08X}",
            f"- Encoding: {kind}",
            f"- Stored DWORD: 0x{value:08X}",
            f"- Bytes before: {before}",
            f"- Bytes after: {after}", ""
        ]
    lines.append(f"- Total candidate matches: {len(rows)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}; candidate matches={len(rows)}")


if __name__ == "__main__":
    main()
