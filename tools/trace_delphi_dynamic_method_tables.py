#!/usr/bin/env python3
"""Dump Delphi VMT dynamic-method table candidates without assuming their ABI.

ProcessWords contains a CallDynaInst invocation with SI=-20. This tool
inventories the VMT dynamic-table pointer and emits raw bytes plus a
candidate 6-byte (signed ID + 32-bit address) interpretation. A match is
not accepted as a method identity until table layout and receiver class
are independently confirmed.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import struct

import pefile

VMT_SELF = -0x58
VMT_PARENT = -0x30
VMT_DYNAMIC = -0x3C
VMT_CLASSNAME = -0x38
VMT_INSTANCESIZE = -0x34
DEFAULT_CLASSES = (
    "TImageEnIO", "TImageEnMIO", "TImageEnView", "TImageEnProc",
    "TBitmap", "TCanvas", "TCustomCanvas", "TGraphic",
)


def u16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=pathlib.Path)
    parser.add_argument("output", type=pathlib.Path)
    parser.add_argument("--classes", nargs="*", default=list(DEFAULT_CLASSES))
    parser.add_argument("--ids", nargs="*", type=int, default=[-20])
    parser.add_argument("--max-entries", type=int, default=512)
    parser.add_argument("--probe-layouts", action="store_true", help="emit mapped-target counts for packed and split-array candidates on every table")
    args = parser.parse_args()

    blob = args.input.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    image_base = pe.OPTIONAL_HEADER.ImageBase

    def va_to_raw(va: int | None) -> int | None:
        if va is None:
            return None
        rva = va - image_base
        for section in pe.sections:
            span = max(section.Misc_VirtualSize, section.SizeOfRawData)
            if section.VirtualAddress <= rva < section.VirtualAddress + span:
                delta = rva - section.VirtualAddress
                if delta < section.SizeOfRawData:
                    return section.PointerToRawData + delta
        return None

    def raw_to_va(raw: int) -> int | None:
        for section in pe.sections:
            if section.PointerToRawData <= raw < section.PointerToRawData + section.SizeOfRawData:
                return image_base + section.VirtualAddress + raw - section.PointerToRawData
        return None

    def ptr(va: int) -> int | None:
        raw = va_to_raw(va)
        if raw is None or raw + 4 > len(blob):
            return None
        return u32(blob, raw)

    def short_name(raw: int) -> str | None:
        if raw < 0 or raw >= len(blob):
            return None
        size = blob[raw]
        if not 1 <= size <= 120 or raw + 1 + size > len(blob):
            return None
        try:
            return blob[raw + 1:raw + 1 + size].decode("ascii")
        except UnicodeDecodeError:
            return None

    wanted = {name.casefold() for name in args.classes}
    names_by_va: dict[int, str] = {}
    for match in re.finditer(rb"[\x01-\x78][A-Za-z_][A-Za-z0-9_@$]{2,100}", blob):
        name = short_name(match.start())
        if name and name.casefold() in wanted:
            name_va = raw_to_va(match.start())
            if name_va is not None:
                names_by_va[name_va] = name
                if name_va >= 2:
                    names_by_va[name_va - 2] = name

    candidates: dict[int, tuple[str, int, int]] = {}
    for offset in range(0, len(blob) - 4, 4):
        name = names_by_va.get(u32(blob, offset))
        if name is None:
            continue
        field_va = raw_to_va(offset)
        if field_va is None:
            continue
        vmt = field_va - VMT_CLASSNAME
        if va_to_raw(vmt) is None or ptr(vmt + VMT_SELF) != vmt:
            continue
        size = ptr(vmt + VMT_INSTANCESIZE)
        if size is None or not 8 <= size <= 0x10000:
            continue
        dynamic_table = ptr(vmt + VMT_DYNAMIC)
        candidates[vmt] = (name, size, dynamic_table or 0)

    # Walk validated VMT parent links so inherited dynamic methods are not
    # missed merely because the declaring class is outside the initial list.
    # Parent pointers and class-name pointers remain candidate interpretations.
    expanded = dict(candidates)
    for child_vmt, (_child_name, _child_size, _child_table) in list(candidates.items()):
        current = child_vmt
        seen = {current}
        for _depth in range(32):
            parent = ptr(current + VMT_PARENT)
            if not parent or parent in seen:
                break
            if va_to_raw(parent) is None or ptr(parent + VMT_SELF) != parent:
                break
            seen.add(parent)
            name_ptr = ptr(parent + VMT_CLASSNAME)
            name_raw = va_to_raw(name_ptr) if name_ptr else None
            parent_name = short_name(name_raw) if name_raw is not None else None
            parent_size = ptr(parent + VMT_INSTANCESIZE)
            if not parent_name or parent_size is None or not 8 <= parent_size <= 0x10000:
                break
            parent_table = ptr(parent + VMT_DYNAMIC) or 0
            expanded.setdefault(parent, (parent_name, parent_size, parent_table))
            current = parent

    lines = [
        "# Delphi dynamic-method table candidate inventory",
        "",
        f"- Input: {args.input}",
        f"- PE32 ImageBase: 0x{image_base:08X}",
        "- VMT offsets: self -0x58, dynamic table -0x3C, class name -0x38, instance size -0x34.",
        f"- Requested signed method IDs: {', '.join(str(x) for x in args.ids)}",
        "- ABI caution: raw table bytes are authoritative. The 6-byte entry interpretation below is a candidate only.",
        f"- Direct candidate VMTs passing self-pointer and instance-size checks: {len(candidates)}",
        f"- Direct candidates plus validated parent-chain VMTs: {len(expanded)}",
        "- Parent-chain traversal: max 32 links; each parent requires a mapped VMT, self-pointer, class-name shortstring, and plausible instance size.",
        "",
    ]

    for vmt, (name, size, table_va) in sorted(expanded.items()):
        lines += [
            f"## {name} — VMT 0x{vmt:08X}",
            "",
            f"- Instance size: 0x{size:X}",
            f"- Dynamic-table pointer: 0x{table_va:08X}",
        ]
        if not table_va:
            lines += ["- Dynamic-table pointer is null.", ""]
            continue
        table_raw = va_to_raw(table_va)
        if table_raw is None or table_raw + 2 > len(blob):
            lines += ["- Dynamic-table pointer is not mapped to raw data.", ""]
            continue

        count = u16(blob, table_raw)
        lines.append(f"- First WORD at table pointer (candidate count): {count}")
        if args.probe_layouts and count <= args.max_entries:
            id_values = [
                struct.unpack_from("<h", blob, table_raw + 2 + index * 2)[0]
                for index in range(count)
                if table_raw + 4 + index * 2 <= len(blob)
            ]
            split_base_probe = table_raw + 2 + count * 2
            split_targets = [
                u32(blob, split_base_probe + index * 4)
                for index in range(count)
                if split_base_probe + (index + 1) * 4 <= len(blob)
            ]
            split_mapped = sum(va_to_raw(target) is not None for target in split_targets)
            split_exec = 0
            for target in split_targets:
                rva = target - image_base
                if any(
                    section.VirtualAddress <= rva < section.VirtualAddress + max(section.Misc_VirtualSize, section.SizeOfRawData)
                    and bool(section.Characteristics & 0x20000000)
                    for section in pe.sections
                ):
                    split_exec += 1
            packed_targets = [
                u32(blob, table_raw + 2 + index * 6 + 2)
                for index in range(count)
                if table_raw + 2 + index * 6 + 6 <= len(blob)
            ]
            packed_mapped = sum(va_to_raw(target) is not None for target in packed_targets)
            probe = (
                f"- DMT-LAYOUT-PROBE: class={name}, count={count}, "
                f"ids={chr(44).join(str(value) for value in id_values)}, "
                f"split_targets={len(split_targets)}, split_mapped={split_mapped}, "
                f"split_executable={split_exec}, packed_targets={len(packed_targets)}, "
                f"packed_mapped={packed_mapped}"
            )
            lines.append(probe)
            print(probe)
        if count > args.max_entries:
            lines += [f"- Count exceeds safety limit {args.max_entries}; table not expanded.", ""]
            continue

        raw_end = min(len(blob), table_raw + 2 + min(256, max(1, count) * 6))
        lines.append(f"- Raw table prefix: {blob[table_raw:raw_end].hex(' ')}")
        lines.append("- Candidate 6-byte entries (signed WORD ID + DWORD address; unverified layout):")
        found = False
        for index in range(count):
            entry = table_raw + 2 + index * 6
            if entry + 6 > len(blob):
                lines.append(f"  - Entry {index}: truncated")
                break
            method_id = struct.unpack_from("<h", blob, entry)[0]
            target = u32(blob, entry + 2)
            target_raw = va_to_raw(target)
            marker = " REQUESTED-ID" if method_id in args.ids else ""
            section = "mapped" if target_raw is not None else "unmapped"
            lines.append(
                f"  - Entry {index}: id {method_id}, target 0x{target:08X} ({section}){marker}; raw {blob[entry:entry+6].hex(' ')}"
            )
            if method_id in args.ids:
                found = True
        if not found:
            lines.append("- No requested ID matched this candidate 6-byte interpretation.")
        else:
            for index in range(count):
                entry = table_raw + 2 + index * 6
                if entry + 6 > len(blob):
                    break
                method_id = struct.unpack_from("<h", blob, entry)[0]
                target = u32(blob, entry + 2)
                if method_id in args.ids:
                    entry_raw = blob[entry:entry + 6]
                    target_raw = va_to_raw(target)
                    target_state = f"raw=0x{target_raw:X}" if target_raw is not None else "raw=UNMAPPED"
                    lines.append(
                        f"- SUMMARY: class={name}, vmt=0x{vmt:08X}, table=0x{table_va:08X}, "
                        f"count={count}, entry_index={index}, entry_file_offset=0x{entry:X}, "
                        f"id={method_id}, target=0x{target:08X}, {target_state}, "
                        f"entry_bytes={entry_raw.hex(' ')}"
                    )
                    window_start = max(table_raw, entry - 12)
                    window_end = min(len(blob), entry + 18)
                    lines.append(
                        f"- RAW-MATCH-WINDOW: file=0x{window_start:X}..0x{window_end:X}, "
                        f"bytes={blob[window_start:window_end].hex(' ')}"
                    )
                    table_end = min(len(blob), table_raw + 2 + count * 6)
                    lines.append(
                        f"- RAW-CANDIDATE-TABLE: file=0x{table_raw:X}..0x{table_end:X}, "
                        f"bytes={blob[table_raw:table_end].hex(' ')}"
                    )
        # Diagnostic alternative: a WORD ID array followed by a DWORD VA array.
        # Keep this labelled as a hypothesis until checked against independent
        # Delphi DMT instances and the CallDynaInst consumer.
        split_base = table_raw + 2 + count * 2
        split_end = split_base + count * 4
        if count <= args.max_entries and split_end <= len(blob):
            lines.append("- Candidate split-array layout (WORD IDs[count], then DWORD VAs[count]; unverified):")
            for index in range(count):
                method_id = struct.unpack_from("<h", blob, table_raw + 2 + index * 2)[0]
                target = u32(blob, split_base + index * 4)
                if method_id not in args.ids:
                    continue
                target_raw = va_to_raw(target)
                target_section = None
                target_exec = False
                target_rva = target - image_base
                for section in pe.sections:
                    span = max(section.Misc_VirtualSize, section.SizeOfRawData)
                    if section.VirtualAddress <= target_rva < section.VirtualAddress + span:
                        target_section = section.Name.rstrip(bytes([0])).decode("ascii", "replace")
                        target_exec = bool(section.Characteristics & 0x20000000)
                        break
                state = f"raw=0x{target_raw:X}" if target_raw is not None else "raw=UNMAPPED"
                lines.append(
                    f"- SPLIT-CANDIDATE: class={name}, index={index}, id={method_id}, "
                    f"target=0x{target:08X}, {state}, section={target_section}, executable={target_exec}, "
                    f"id_bytes={blob[table_raw + 2 + index * 2:table_raw + 4 + index * 2].hex(chr(32))}, "
                    f"target_bytes={blob[split_base + index * 4:split_base + index * 4 + 4].hex(chr(32))}"
                )
            lines.append(
                f"- SPLIT-RAW-TABLE: file=0x{table_raw:X}..0x{split_end:X}, "
                f"bytes={blob[table_raw:split_end].hex(chr(32))}"
            )
        lines.append("")

    if not expanded:
        lines.append("- No matching VMT candidates found in this module.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}; direct candidate VMTs={len(candidates)}; parent-chain VMTs={len(expanded)}")
    for line in lines:
        if line.startswith(("- SUMMARY:", "- RAW-MATCH-WINDOW:", "- RAW-CANDIDATE-TABLE:", "- SPLIT-CANDIDATE:", "- SPLIT-RAW-TABLE:")):
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
