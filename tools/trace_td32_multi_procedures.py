#!/usr/bin/env python3
"""Trace many TD32 procedure targets with one PE/TD32 parse."""
from __future__ import annotations
import pathlib
import sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from analyze_emwat_td32 import find_td32, parse_td32


def main():
    if len(sys.argv) < 4:
        raise SystemExit("usage: trace_td32_multi_procedures.py <pe-file> <output-dir> <target-va> [target-va ...]")
    src = pathlib.Path(sys.argv[1])
    out_dir = pathlib.Path(sys.argv[2])
    targets = {int(value, 0) & 0xFFFFFFFF for value in sys.argv[3:]}
    blob = src.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    hit = find_td32(blob)
    if not hit:
        raise SystemExit("TD32 debug signature not found")
    base, end, directory, _ = hit
    _, names, modules, procedures = parse_td32(blob, base, end, directory)
    decoder = Cs(CS_ARCH_X86, CS_MODE_32)
    decoder.skipdata = True
    results = {target: None for target in targets}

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
        start_va = pe.OPTIONAL_HEADER.ImageBase + section.VirtualAddress + proc["offset"]
        end_va = start_va + proc["size"]
        matches = [target for target in targets if start_va <= target < end_va]
        if not matches:
            continue
        raw = section.PointerToRawData + proc["offset"]
        code = blob[raw:raw + proc["size"]]
        decoded = list(decoder.disasm(code, start_va))
        decoded_bytes = sum(ins.size for ins in decoded)
        data_count = sum(1 for ins in decoded if ins.mnemonic == ".byte")
        name_idx = module[0] if module else -1
        module_name = names[name_idx] if 0 <= name_idx < len(names) else str(proc["module"])
        rendered = [
            "# TD32 procedure trace (batched; Capstone skipdata enabled)", "",
            "- Warning: .byte entries are undecoded data bytes, not instructions.",
            "- Skipdata continues after inline data; validate control-flow targets before interpreting later instructions.", "",
            f"- Input: {src}",
            f"- Module: {module_name}",
            f"- Procedure: {proc['name']}",
            f"- Segment: {proc['segment']}",
            f"- Procedure VA range: 0x{start_va:08X}–0x{end_va - 1:08X}",
            f"- Procedure size: 0x{proc['size']:X} ({proc['size']} bytes)",
            f"- PE section: {section.Name.rstrip(bytes([0])).decode('ascii', errors='replace')}",
            f"- File offset: 0x{raw:08X}",
            f"- Requested target VAs in this procedure: {', '.join(f'0x{x:08X}' for x in sorted(matches))}",
            f"- Decoded byte coverage: {decoded_bytes}/{len(code)}",
            f"- .byte pseudo-instruction count: {data_count}", "",
            "ASM:"
        ]
        rendered.extend(f"{ins.address:08X}  {ins.mnemonic:<8} {ins.op_str}" for ins in decoded)
        rendered.append("")
        text = "\n".join(rendered)
        for target in matches:
            results[target] = text

    out_dir.mkdir(parents=True, exist_ok=True)
    missing = []
    for target, content in results.items():
        path = out_dir / f"procedure-{target:08X}.md"
        if content is None:
            missing.append(target)
            path.write_text(
                f"# TD32 procedure trace\n\n- Input: {src}\n- Requested VA: 0x{target:08X}\n- No TD32 procedure range contains this target.\n",
                encoding="utf-8",
            )
        else:
            path.write_text(content, encoding="utf-8")
    print(f"Wrote {len(results)} target reports to {out_dir}; unmatched={len(missing)}")


if __name__ == "__main__":
    main()
