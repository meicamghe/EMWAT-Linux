#!/usr/bin/env python3
"""Find indirect CALL sites through Delphi interface/VMT slot displacements."""
from __future__ import annotations
import pathlib
import sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32, x86_const
from analyze_emwat_td32 import find_td32, parse_td32


def main():
    if len(sys.argv) < 4:
        raise SystemExit("usage: scan_td32_indirect_vtable_calls.py <pe-file> <output.md> <slot-offset> [slot-offset ...] [--modules=name1,name2]")
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2])
    slots = set()
    module_filter = None
    for value in sys.argv[3:]:
        if value.startswith("--modules="):
            module_filter = set(value.split("=", 1)[1].split(","))
        else:
            slots.add(int(value, 0))
    if not slots:
        raise SystemExit("at least one slot offset is required")
    blob = src.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    hit = find_td32(blob)
    if not hit:
        raise SystemExit("TD32 debug signature not found")
    base, end, directory, _ = hit
    _, names, modules, procedures = parse_td32(blob, base, end, directory)
    md = Cs(CS_ARCH_X86, CS_MODE_32)
    md.detail = True
    rows = {slot: [] for slot in slots}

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
        module_name = names[module[0]] if module and 0 <= module[0] < len(names) else str(proc["module"])
        if module_filter is not None and module_name not in module_filter:
            continue
        for index, ins in enumerate(instructions):
            if ins.mnemonic != "call" or not ins.operands:
                continue
            operand = ins.operands[0]
            if operand.type != x86_const.X86_OP_MEM:
                continue
            displacement = operand.mem.disp
            if displacement not in rows:
                continue
            base_reg = ins.reg_name(operand.mem.base) if operand.mem.base else "none"
            index_reg = ins.reg_name(operand.mem.index) if operand.mem.index else "none"
            lo, hi = max(0, index - 5), min(len(instructions), index + 6)
            context = "\n".join(
                f"  {item.address:08X}  {item.mnemonic:<8} {item.op_str}"
                for item in instructions[lo:hi]
            )
            rows[displacement].append((module_name, proc["name"], ins.address, base_reg, index_reg, ins.op_str, context))

    module_desc = ", ".join(sorted(module_filter)) if module_filter is not None else "all modules"
    lines = [
        "# Batched indirect Delphi VMT/interface call scan", "",
        f"- Input: {src}",
        f"- Slot displacements: {', '.join(f'0x{x:X}' for x in sorted(slots))}",
        "- Scans TD32 procedure bodies once; identifies CALL memory operands by displacement.",
        f"- Module filter: {module_desc}",
        "- A slot displacement alone does not identify the interface type or target method; correlate with the relevant vtable table.", ""
    ]
    for slot in sorted(slots):
        hits = sorted(rows[slot], key=lambda item: item[2])
        lines += [f"## Slot +0x{slot:X}", ""]
        if not hits:
            lines += ["- No indirect CALL sites found.", ""]
        for module_name, proc_name, address, base_reg, index_reg, op_str, context in hits:
            lines += [
                f"### {module_name}.{proc_name} — 0x{address:08X}",
                f"- Base register: {base_reg}; index register: {index_reg}; operand: {op_str}",
                "ASM:", context, ""
            ]
        lines += [f"- Total callsites: {len(hits)}", ""]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}; total callsites={sum(len(v) for v in rows.values())}")


if __name__ == "__main__":
    main()
