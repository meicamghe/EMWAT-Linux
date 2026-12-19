#!/usr/bin/env python3
"""Find direct CALL xrefs to many VAs with one TD32 parse/disassembly pass."""
from __future__ import annotations
import pathlib
import sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, x86_const
from analyze_emwat_td32 import find_td32, parse_td32


def main():
    if len(sys.argv) < 4:
        raise SystemExit("usage: trace_td32_multi_callers.py <pe-file> <output.md> <target-va> [target-va ...]")
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    targets = {int(value, 0) & 0xFFFFFFFF for value in sys.argv[3:]}
    blob = src.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    hit = find_td32(blob)
    if not hit:
        raise SystemExit("TD32 debug signature not found")
    base, end, directory, _ = hit
    _, _, modules, procedures = parse_td32(blob, base, end, directory)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    rows = {target: [] for target in targets}

    for proc in procedures:
        if not (1 <= proc["segment"] <= len(pe.sections)):
            continue
        section = pe.sections[proc["segment"] - 1]
        module = modules.get(proc["module"])
        segment = next((item for item in module[1] if item[0] == proc["segment"]), None) if module else None
        if not segment:
            continue
        _, _, segbase, segsize = segment
        if not (segbase <= proc["offset"] and proc["offset"] + proc["size"] <= segbase + segsize):
            continue
        if proc["offset"] + proc["size"] > section.SizeOfRawData:
            continue
        raw = section.PointerToRawData + proc["offset"]
        va = pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress + proc["offset"]
        instructions = list(md.disasm(blob[raw:raw + proc["size"]], va))
        for index, ins in enumerate(instructions):
            if ins.mnemonic != "call" or not ins.operands:
                continue
            operand = ins.operands[0]
            if operand.type != x86_const.X86_OP_IMM:
                continue
            target = operand.imm & 0xFFFFFFFF
            if target not in rows:
                continue
            lo, hi = max(0, index - 4), min(len(instructions), index + 5)
            context = "\n".join(
                f"  {item.address:08X}  {item.mnemonic:<8} {item.op_str}"
                for item in instructions[lo:hi]
            )
            rows[target].append((proc["name"], ins.address, context))

    lines = [
        "# Batched direct TD32 call-site scan", "",
        f"- Input: {src}",
        f"- Targets: {', '.join(f'0x{target:08X}' for target in sorted(targets))}",
        "- One TD32 parse and one disassembly pass are used for all targets.",
        "- Only direct immediate CALL instructions are listed; VMT/interface calls are not resolved.", ""
    ]
    for target in sorted(targets):
        hits = sorted(rows[target], key=lambda item: item[1])
        lines += [f"## Target 0x{target:08X}", ""]
        if not hits:
            lines += ["- No direct CALL xrefs found.", ""]
        for name, address, context in hits:
            lines += [f"### {name} — call at 0x{address:08X}", "", "ASM:", context, ""]
        lines += [f"- Total direct callsites: {len(hits)}", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {out}; targets={len(targets)}; callsites={sum(len(v) for v in rows.values())}")


if __name__ == "__main__":
    main()
