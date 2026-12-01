#!/usr/bin/env python3
"""Trace a known PE virtual address through short x86 thunks and report its code."""
import pathlib
import sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
import re

def va_to_raw(pe, va):
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    if rva < 0:
        return None, None
    for sec in pe.sections:
        delta = rva - sec.VirtualAddress
        # A PE virtual section may be larger than its file-backed raw data.
        # Never translate zero-filled virtual tails into bytes from the next
        # section or overlay.
        if 0 <= delta < sec.SizeOfRawData:
            raw = sec.PointerToRawData + delta
            if raw < len(pe.__data__):
                return raw, sec
    return None, None

def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: trace_pe_target.py <pe-file> <VA> [output.md]")
    path = pathlib.Path(sys.argv[1])
    va = int(sys.argv[2], 0)
    out = pathlib.Path(sys.argv[3] if len(sys.argv) > 3 else "bpl-analysis/EmwatMethods-target-address-trace.md")
    max_insns = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    stop_on_ret = len(sys.argv) > 5 and sys.argv[5].lower() == "ret"
    pe = pefile.PE(str(path), fast_load=False)
    blob = path.read_bytes()
    imports = {}
    for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
        for imp in entry.imports:
            if imp.address:
                name = imp.name.decode("ascii", "replace") if imp.name else f"ordinal_{imp.ordinal}"
                imports[imp.address] = f"{entry.dll.decode('ascii','replace')}!{name}"
    md = ["# EMWAT PE target-address trace", "", f"- Input: {path}", f"- Requested VA: `0x{va:08X}`", ""]
    md += ["## Thunk chain", ""]
    current = va
    seen = set()
    md_lines = []
    md_lines.append("## Disassembly")
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.detail = True
    md_lines.append("")
    for depth in range(8):
        if current in seen:
            md.append(f"- Cycle detected at `0x{current:08X}`.")
            break
        seen.add(current)
        raw, sec = va_to_raw(pe, current)
        if raw is None:
            md.append(f"- `0x{current:08X}`: not mapped to file-backed PE section.")
            break
        secname = sec.Name.rstrip(bytes([0])).decode("ascii", "replace")
        md.append(f"- Hop {depth}: `0x{current:08X}`, raw `0x{raw:08X}`, section `{secname}`.")
        if current in imports:
            md.append(f"  - IAT import: **{imports[current]}**")
            break
        # x86 instructions are at most 15 bytes. Respect the requested
        # instruction budget instead of silently truncating every trace to 256 bytes.
        section_end = sec.PointerToRawData + sec.SizeOfRawData
        available = max(0, min(len(blob), section_end) - raw)
        code = blob[raw:raw + min(available, max_insns * 15)]
        insns = list(decoder.disasm(code, current))
        if not insns:
            md.append("  - No instruction decoded.")
            break
        for ins in insns[:max_insns]:
            md_lines.append(f"`{ins.address:08X}`  {ins.mnemonic:<8} {ins.op_str}")
            if stop_on_ret and ins.mnemonic == "ret":
                break
        first = insns[0]
        if first.mnemonic == "jmp":
            operand = first.op_str.strip()
            # Parse textual operands to avoid Capstone detail API incompatibilities.
            direct = re.fullmatch(r"(?:0x)?([0-9a-fA-F]{6,8})", operand)
            if direct:
                current = int(direct.group(1), 16) & 0xFFFFFFFF
                continue
            absolute = re.fullmatch(r"(?:dword ptr )?\[?(0x[0-9a-fA-F]+)\]?", operand)
            if absolute:
                slot = int(absolute.group(1), 16) & 0xFFFFFFFF
                if slot in imports:
                    md.append(f"  - Indirect jump through IAT `0x{slot:08X}`: **{imports[slot]}**")
                    break
                slot_raw, _ = va_to_raw(pe, slot)
                if slot_raw is not None and slot_raw + 4 <= len(blob):
                    current = int.from_bytes(blob[slot_raw:slot_raw+4], "little")
                    md.append(f"  - Indirect jump slot `0x{slot:08X}` resolves to `0x{current:08X}`.")
                    continue
        md.append("  - No simple direct/absolute-indirect JMP thunk; stop following.")
        break
    md += ["", *md_lines, ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {out}")

if __name__ == "__main__":
    main()
