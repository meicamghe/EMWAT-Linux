#!/usr/bin/env python3
"""Locate Delphi Win32 VMTs by their class-name RTTI and resolve selected slots."""
import pathlib, struct, sys
import pefile
from capstone import Cs, CS_ARCH_X86, CS_MODE_32
from analyze_emwat_td32 import find_td32, parse_td32

TARGET_CLASSES = (
    "TfrmSimpleImageEditor", "TfrmGScanPreview", "TfrmImageTools",
    "TGearImgProc", "TfrmScanError", "TImageProcessor",
    "TResultImage", "TMultiPageImage", "TSetOfMultiPageImages",
    "TSetOfSinglePageImages", "TProcessResult", "TScanCommand",
    "TEmwatMethod", "TEditWordDocument", "TScanDocument", "TWordViwer", "TEDPController",
    "TXMLResponseScanType", "TXMLScanedImageType", "TXMLConfigType", "TXMLOutputType",
    "TXMLWorddocumentType", "TXMLCaptionType", "TXMLAttributeType",
    "TEmwatDocPrintHandler", "TWordDocument", "TXMLFieldType", "TXMLFieldsType", "TWordFields", "TWordField",
    "TWordFieldCollection", "TWordRange", "TWordSelection", "TCaptionItem",
    "TWordViwer", "TImageEnIO", "TImageEnView", "TImageEnProc", "TImageEnMIO",
    "TCanvas", "TCustomCanvas", "TBitmap", "TCustomBitmap", "TFont", "TCustomFont",
    "TObject", "TPersistent", "TComponent", "TGraphic",
    "TStream", "TFileStream", "TMemoryStream", "THandleStream",
    "TStringList", "TStrings",
    "T7zArchive", "T7zPlugin", "T7zInArchive", "T7zOutArchive",
)
SLOTS = tuple(range(0x00, 0x300, 4))
VMT_SELF = -88
VMT_INTF_TABLE = -84
VMT_CLASSNAME = -56
VMT_INSTANCESIZE = -52
VMT_PARENT = -48

def u32(data, off):
    return struct.unpack_from("<I", data, off)[0]

def va_to_raw(pe, va):
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    for s in pe.sections:
        span = max(s.Misc_VirtualSize, s.SizeOfRawData)
        if s.VirtualAddress <= rva < s.VirtualAddress + span:
            delta = rva - s.VirtualAddress
            if delta < s.SizeOfRawData:
                return s.PointerToRawData + delta
    return None

def raw_to_va(pe, raw):
    for s in pe.sections:
        if s.PointerToRawData <= raw < s.PointerToRawData + s.SizeOfRawData:
            return pe.OPTIONAL_HEADER.ImageBase + s.VirtualAddress + raw - s.PointerToRawData
    return None

def section_name(s):
    return s.Name.rstrip(bytes([0])).decode("ascii", "replace")

def section_for_va(pe, va):
    if va is None:
        return None
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    for section in pe.sections:
        span = max(section.Misc_VirtualSize, section.SizeOfRawData)
        if section.VirtualAddress <= rva < section.VirtualAddress + span:
            return section
    return None

def section_flags(section):
    if section is None:
        return "unmapped"
    flags = []
    if section.Characteristics & 0x20000000: flags.append("execute")
    if section.Characteristics & 0x40000000: flags.append("read")
    if section.Characteristics & 0x80000000: flags.append("write")
    return ",".join(flags) or "no-flags"

def vmt_prefix_profile(pe, read_u32_va, imports_by_iat, vmt_va, count=32):
    """Heuristic only: profile initial 32-bit entries; never proves a VMT."""
    executable = imported = nonexec = unmapped = 0
    examples = []
    for index in range(count):
        value = read_u32_va(vmt_va + index * 4)
        if value is None:
            unmapped += 1
            continue
        target_section = section_for_va(pe, value)
        if target_section is not None and target_section.Characteristics & 0x20000000:
            executable += 1
            if len(examples) < 6:
                examples.append(f"+0x{index*4:X}->0x{value:08X}")
        elif value in imports_by_iat:
            imported += 1
        elif target_section is not None:
            nonexec += 1
        else:
            unmapped += 1
    return executable, imported, nonexec, unmapped, examples

def main():
    src = pathlib.Path(sys.argv[1])
    out = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "bpl-analysis/EmwatMethods-vmt-slots.md")
    blob = src.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    hit = find_td32(blob)
    by_va = {}
    proc_ranges = []
    td32_status = "not present; raw VMT and slot addresses only"
    if hit:
        base, end, directory, _ = hit
        _, names, modules, procedures = parse_td32(blob, base, end, directory)
        td32_status = "available"
        for p in procedures:
            if not (1 <= p["segment"] <= len(pe.sections)):
                continue
            sec = pe.sections[p["segment"] - 1]
            mod = modules.get(p["module"])
            seg = next((x for x in mod[1] if x[0] == p["segment"]), None) if mod else None
            if not seg:
                continue
            _, _, segbase, segsize = seg
            if segbase <= p["offset"] < segbase + segsize and p["offset"] < sec.SizeOfRawData:
                va = pe.OPTIONAL_HEADER.ImageBase + sec.VirtualAddress + p["offset"]
                by_va.setdefault(va, []).append(p["name"])
                proc_ranges.append((va, va + p["size"], p["name"]))

    md = Cs(CS_ARCH_X86, CS_MODE_32)
    imports_by_iat = {}
    for descriptor in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []):
        dll_name = descriptor.dll.decode("ascii", "replace") if descriptor.dll else "?"
        for imp in descriptor.imports:
            if imp.address:
                symbol = (imp.name.decode("ascii", "replace") if imp.name else
                          f"ordinal_{imp.ordinal}")
                imports_by_iat[imp.address] = f"{dll_name}!{symbol}"
    def shortstring_at_va(va):
        raw = va_to_raw(pe, va)
        if raw is None or raw >= len(blob): return None
        size = blob[raw]
        if size == 0 or size > 100 or raw + 1 + size > len(blob): return None
        try: return blob[raw + 1:raw + 1 + size].decode("ascii")
        except UnicodeDecodeError: return None

    def read_u32_va(va):
        raw = va_to_raw(pe, va)
        if raw is None or raw + 4 > len(blob): return None
        return u32(blob, raw)

    def normalize_image_pointer(value):
        # Delphi package tables may store an image-relative RVA instead of an absolute VA.
        if value is None:
            return None
        if va_to_raw(pe, value) is not None:
            return value
        candidate = pe.OPTIONAL_HEADER.ImageBase + value
        if va_to_raw(pe, candidate) is not None:
            return candidate
        return None

    def describe_indirect_thunk(target):
        raw = va_to_raw(pe, target)
        if raw is None:
            return None
        ins = next(iter(md.disasm(blob[raw:raw + 16], target)), None)
        if not ins or ins.mnemonic != "jmp" or not ins.op_str.startswith("dword ptr ["):
            return None
        try:
            mem_va = int(ins.op_str.split("[", 1)[1].split("]", 1)[0], 16)
        except ValueError:
            return None
        imported = imports_by_iat.get(mem_va)
        if imported:
            return f"IAT [0x{mem_va:08X}] -> {imported}"
        stored_value = read_u32_va(mem_va)
        destination = normalize_image_pointer(stored_value)
        if destination is None:
            return f"indirect through [0x{mem_va:08X}] -> stored 0x{(stored_value or 0):08X} (unmapped)"
        chain = []
        current = destination
        seen = set()
        for depth in range(4):
            if current in seen:
                chain.append(f"0x{current:08X} (cycle)")
                break
            seen.add(current)
            names = by_va.get(current, [])
            if not names:
                names = [name for start, end, name in proc_ranges if start <= current < end]
            label = f"0x{current:08X}"
            if names:
                label += " (" + ", ".join(names) + ")"
                chain.append(label)
                break
            chain.append(label)
            next_value = read_u32_va(current)
            next_va = normalize_image_pointer(next_value)
            if next_va is None or next_va == current:
                raw_current = va_to_raw(pe, current)
                if raw_current is not None:
                    sample = blob[raw_current:raw_current + 16]
                    chain[-1] += " bytes=" + sample.hex(" ")
                break
            current = next_va
        return f"indirect through [0x{mem_va:08X}] -> " + " -> ".join(chain)

    lines = ["# Delphi VMT slot resolution", "",
             "- PE32 Delphi package; VMT slots are 32-bit method pointers.",
             "- Candidate discovery: Delphi 2009+ Win32 layout: class name at VMT-0x38, instance size at VMT-0x34, parent header at VMT-0x30; self pointer at VMT-0x58. Parent header class name is at parent+0x20.",
             "- Requested slot offsets are byte offsets from the VMT base.", "", f"- TD32 debug data: {td32_status}", ""]
    for cls in TARGET_CLASSES:
        needle = bytes([len(cls)]) + cls.encode("ascii")
        positions = []
        pos = 0
        while True:
            pos = blob.find(needle, pos)
            if pos < 0: break
            positions.append(pos)
            pos += 1
        lines += [f"## {cls}", "", f"- Class-name shortstring occurrences: {len(positions)}"]
        candidates = []
        for string_raw in positions:
            string_va = raw_to_va(pe, string_raw)
            if string_va is None: continue
            ptr_raw = struct.pack("<I", string_va)
            for sec in pe.sections:
                start = sec.PointerToRawData
                stop = start + sec.SizeOfRawData
                p = blob.find(ptr_raw, start, stop)
                while p >= 0:
                    vmt_va = raw_to_va(pe, p) - VMT_CLASSNAME
                    vmt_raw = va_to_raw(pe, vmt_va)
                    if vmt_raw is not None and vmt_raw + 4 <= len(blob):
                        self_raw = va_to_raw(pe, vmt_va + VMT_SELF)
                        inst_raw = va_to_raw(pe, vmt_va + VMT_INSTANCESIZE)
                        parent_raw = va_to_raw(pe, vmt_va + VMT_PARENT)
                        if self_raw is not None and inst_raw is not None and parent_raw is not None:
                            selfptr = u32(blob, self_raw)
                            instsize = u32(blob, inst_raw)
                            parent = u32(blob, parent_raw)
                            if selfptr == vmt_va and 0x20 <= instsize <= 0x10000 and (parent == 0 or va_to_raw(pe, parent) is not None):
                                candidates.append((vmt_va, vmt_raw, True, instsize, parent))
                    p = blob.find(ptr_raw, p + 1, stop)
        uniq = {}
        for c in candidates: uniq[c[0]] = c
        if not uniq:
            lines += ["", "No VMT candidate found through the class-name RTTI pointer.", ""]
            continue
        for vmt_va, vmt_raw, self_ok, instsize, parent in sorted(uniq.values()):
            parent_import = imports_by_iat.get(parent)
            # Delphi vmtParent points to the parent's VMT header (method-table
            # base - 0x58), so its class-name pointer is at header + 0x20.
            parent_header_name_value = read_u32_va(parent + 0x20) if parent else None
            parent_header_name_field = normalize_image_pointer(parent_header_name_value)
            parent_header_name = shortstring_at_va(parent_header_name_field) if parent_header_name_field else None
            # Retain the older method-table-base interpretation as a fallback
            # for package-specific import proxies and nonstandard tables.
            parent_name_value = read_u32_va(parent + VMT_CLASSNAME) if parent else None
            parent_name_field = normalize_image_pointer(parent_name_value)
            parent_name = shortstring_at_va(parent_name_field) if parent_name_field else None
            if parent_header_name:
                parent_note = f" (parent header class: {parent_header_name}; method-table base 0x{(parent + 0x58):08X})"
            elif parent_name:
                parent_note = f" ({parent_name})"
            elif parent_import:
                parent_note = f" (imported parent: {parent_import})"
            else:
                parent_note = ""
            if not parent_header_name and not parent_name and parent_header_name_field:
                name_raw = va_to_raw(pe, parent_header_name_field)
                if name_raw is not None:
                    sample = blob[name_raw:name_raw + 24]
                    parent_note = f" (parent-header class-name target 0x{parent_header_name_field:08X}, bytes={sample.hex(' ')})"
            elif not parent_header_name and not parent_name and parent_name_value and not parent_name_field:
                parent_note = f" (class-name stored=0x{parent_name_value:08X}, unresolved)"
            vmt_sec = section_for_va(pe, vmt_va)
            name_field_va = vmt_va + VMT_CLASSNAME
            name_field_sec = section_for_va(pe, name_field_va)
            executable, imported, nonexec, unmapped, examples = vmt_prefix_profile(pe, read_u32_va, imports_by_iat, vmt_va)
            context = blob[max(0, vmt_raw - 0x60):min(len(blob), vmt_raw + 0x80)]
            lines += ["", f"### Unverified VMT candidate 0x{vmt_va:08X}",
                      f"- Raw offset: 0x{vmt_raw:X}",
                      f"- Candidate section: {section_name(vmt_sec).rstrip(chr(0)) if vmt_sec else 'unmapped'} ({section_flags(vmt_sec)})",
                      f"- Class-name pointer field: 0x{name_field_va:08X} in {section_name(name_field_sec).rstrip(chr(0)) if name_field_sec else 'unmapped'} ({section_flags(name_field_sec)})",
                      f"- First 32 dwords profile: {executable} executable pointers, {imported} IAT-slot values, {nonexec} non-executable mapped values, {unmapped} unmapped/zero values",
                      f"- Executable pointer examples: {', '.join(examples) if examples else 'none'}",
                      f"- Bytes around candidate (-0x60..+0x7F): {context.hex(' ')}",
                      f"- Self pointer matches VMT: {'yes' if self_ok else 'no'}",
                      f"- Instance size: 0x{instsize:X}",
                      f"- Parent VMT: 0x{parent:08X}" + parent_note]
            # Delphi interface table: DWORD count followed by 28-byte entries
            # (IID[16], interface VTable[4], ImplGetter[4], ImplGetterCode[4]).
            intf_table = read_u32_va(vmt_va + VMT_INTF_TABLE)
            intf_raw = va_to_raw(pe, intf_table) if intf_table else None
            if intf_raw is None:
                lines.append("- Interface table: none/unmapped")
            else:
                entry_count = u32(blob, intf_raw)
                lines.append(f"- Interface table: 0x{intf_table:08X}; entries={entry_count}")
                if 0 < entry_count <= 64:
                    for intf_index in range(entry_count):
                        entry = intf_raw + 4 + intf_index * 28
                        if entry + 28 > len(blob):
                            lines.append(f"  - Interface entry {intf_index}: truncated")
                            break
                        iid = blob[entry:entry + 16].hex()
                        interface_vtable = u32(blob, entry + 16)
                        impl_getter = u32(blob, entry + 20)
                        impl_getter_code = u32(blob, entry + 24)
                        lines.append(
                            f"  - Interface entry {intf_index}: IID={iid}; "
                            f"vtable=0x{interface_vtable:08X}; "
                            f"implGetter=0x{impl_getter:08X}; "
                            f"implGetterCode=0x{impl_getter_code:08X}"
                        )
                        interface_raw = va_to_raw(pe, interface_vtable)
                        if interface_raw is None:
                            lines.append("    - Interface vtable is not mapped to raw data")
                            continue
                        for method_index in range(128):
                            method_offset = interface_raw + method_index * 4
                            if method_offset + 4 > len(blob):
                                break
                            method_va = u32(blob, method_offset)
                            method_raw = va_to_raw(pe, method_va)
                            method_names = by_va.get(method_va, [])
                            if not method_names:
                                method_names = [
                                    name for start, finish, name in proc_ranges
                                    if start <= method_va < finish
                                ]
                            resolved = None
                            if method_raw is not None and blob[method_raw] == 0xE9:
                                displacement = struct.unpack_from("<i", blob, method_raw + 1)[0]
                                destination = (method_va + 5 + displacement) & 0xFFFFFFFF
                                resolved_names = by_va.get(destination, [])
                                if not resolved_names:
                                    resolved_names = [
                                        name for start, finish, name in proc_ranges
                                        if start <= destination < finish
                                    ]
                                if resolved_names:
                                    resolved = f"jmp 0x{destination:08X} ({', '.join(resolved_names)})"
                                else:
                                    resolved = f"jmp 0x{destination:08X}"
                            elif method_raw is not None and blob[method_raw:method_raw + 2] == b"\xFF\x25":
                                iat_va = u32(blob, method_raw + 2)
                                resolved = f"jmp [0x{iat_va:08X}]"
                            if method_index < 3 or method_index in (13, 44, 89) or method_names or resolved:
                                suffix = f"; {', '.join(method_names)}" if method_names else ""
                                if resolved:
                                    suffix += f"; {resolved}"
                                lines.append(
                                    f"    - VTable slot {method_index} (+0x{method_index * 4:X}): "
                                    f"0x{method_va:08X}{suffix}"
                                )
                                if method_index in (13, 44, 89) and method_raw is not None:
                                    slot_code = blob[method_raw:method_raw + 32]
                                    slot_insns = list(md.disasm(slot_code, method_va))
                                    for ins in slot_insns[:8]:
                                        lines.append(
                                            f"      - 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}"
                                        )
                else:
                    lines.append("  - Entry count outside safety bound; table not expanded")
            for slot in SLOTS:
                slot_raw = va_to_raw(pe, vmt_va + slot)
                if slot_raw is None or slot_raw + 4 > len(blob):
                    lines.append(f"- Slot +0x{slot:X}: outside mapped raw data")
                    continue
                target = u32(blob, slot_raw)
                target_raw = va_to_raw(pe, target)
                target_names = by_va.get(target, [])
                if not target_names:
                    target_names = [name for start, end, name in proc_ranges if start <= target < end]
                if target_raw is not None:
                    lines.append(f"- Slot +0x{slot:X}: 0x{target:08X}" +
                                 (f" — inside TD32 procedure: {', '.join(target_names)}" if target_names else " — executable/data section address; no TD32 procedure range match"))
                    code = blob[target_raw:target_raw + 48]
                    insns = list(md.disasm(code, target))
                    lines.append("  - Entry disassembly:")
                    for ins in insns[:10]:
                        lines.append(f"    - 0x{ins.address:08X}: {ins.mnemonic} {ins.op_str}")
                    indirect = describe_indirect_thunk(target)
                    if indirect:
                        lines.append(f"  - Thunk resolution: {indirect}")
                elif target in imports_by_iat:
                    lines.append(f"- Slot +0x{slot:X}: IAT import {imports_by_iat[target]}")
                else:
                    lines.append(f"- Slot +0x{slot:X}: 0x{target:08X} — not mapped to PE section")
        lines.append("")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {out}")

if __name__ == "__main__":
    main()
