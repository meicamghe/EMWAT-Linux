#!/usr/bin/env python3
"""Find PE absolute/RVA/rel32 references into a VA range."""
from __future__ import annotations
import pathlib
import struct
import sys
import pefile


def s32(value: int) -> int:
    return value - 0x100000000 if value & 0x80000000 else value


def main():
    if len(sys.argv) < 4:
        raise SystemExit("usage: scan_pe_pointer_ref_range.py <pe-file> <start-va> <end-va> [output.md]")
    src = pathlib.Path(sys.argv[1])
    start = int(sys.argv[2], 0) & 0xFFFFFFFF
    end = int(sys.argv[3], 0) & 0xFFFFFFFF
    out = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else pathlib.Path("bpl-analysis/PE-pointer-range-refs.md")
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
            candidates = [
                ("absolute VA", value),
                ("image RVA", (image_base + value) & 0xFFFFFFFF),
                ("rel32 from end of field", (field_va + 4 + s32(value)) & 0xFFFFFFFF),
            ]
            for kind, target in candidates:
                if start <= target < end:
                    rows.append((name, field_va, section.PointerToRawData + offset, kind, value, target))
    lines = [
        "# PE pointer references into a VA range", "",
        f"- Input: {src}",
        f"- Target range: [0x{start:08X}, 0x{end:08X})",
        "- Encodings checked: absolute VA, image RVA and signed rel32 from end of field.",
        "- Matches are candidate references; confirm structure/ownership before treating as VMT pointers.", ""
    ]
    for i, (name, field, raw, kind, value, target) in enumerate(rows, 1):
        lines += [
            f"## Match {i}", "",
            f"- Section: {name}",
            f"- Field VA: 0x{field:08X}",
            f"- File offset: 0x{raw:08X}",
            f"- Encoding: {kind}",
            f"- Stored DWORD: 0x{value:08X}",
            f"- Resolved target VA: 0x{target:08X}", ""
        ]
    lines.append(f"- Total candidate references: {len(rows)}")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}; candidate references={len(rows)}")


if __name__ == "__main__":
    main()
