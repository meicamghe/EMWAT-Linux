#!/usr/bin/env python3
"""Inspect Delphi BPL package import descriptors and their thunk tables."""
from __future__ import annotations
import pathlib, struct, sys
import pefile

def cstr(blob, offset):
    if offset is None or offset < 0 or offset >= len(blob):
        return ""
    end = blob.find(b"\0", offset)
    return "" if end < 0 else blob[offset:end].decode("ascii", "replace")

def rva_offset(pe, rva):
    try:
        return pe.get_offset_from_rva(rva)
    except Exception:
        return None

def main():
    if len(sys.argv) < 2:
        raise SystemExit("usage: scan_bpl_package_imports.py <bpl-file> [target-iat-va ...]")
    source = pathlib.Path(sys.argv[1])
    targets = {int(v, 0) & 0xFFFFFFFF for v in sys.argv[2:]}
    blob = source.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    base = pe.OPTIONAL_HEADER.ImageBase
    section = next((s for s in pe.sections if s.Name.rstrip(b"\0") == b".idata"), None)
    print("# Delphi BPL .idata package/import crosswalk\n")
    print(f"- Input: {source}")
    print(f"- Image base: 0x{base:08X}")
    if section is None:
        print("- No .idata section found.")
        return
    raw = section.get_data()
    print(f"- .idata RVA: 0x{section.VirtualAddress:08X}; raw size: 0x{len(raw):X}")
    print("\n## Descriptor walk\n")
    count = 0
    matched = set()
    for offset in range(0, max(0, len(raw) - 19), 4):
        fields = struct.unpack_from("<IIIII", raw, offset)
        if not any(fields):
            if count:
                break
            continue
        oft, timestamp, forwarder, name_rva, first = fields
        noff = rva_offset(pe, name_rva) if name_rva else None
        dll = cstr(blob, noff)
        if not dll.lower().endswith((".bpl", ".dll")) or not first:
            continue
        count += 1
        print(f"### Descriptor {count}")
        print(f"- Descriptor VA: 0x{base + section.VirtualAddress + offset:08X}")
        print(f"- Module: {dll}")
        print(f"- OriginalFirstThunk: 0x{oft:08X}; FirstThunk: 0x{first:08X}")
        source_thunk = oft or first
        for index in range(8192):
            toff = rva_offset(pe, source_thunk + index * 4)
            ioff = rva_offset(pe, first + index * 4)
            if toff is None or ioff is None or toff + 4 > len(blob) or ioff + 4 > len(blob):
                break
            tv = struct.unpack_from("<I", blob, toff)[0]
            iv = struct.unpack_from("<I", blob, ioff)[0]
            if tv == 0 and iv == 0:
                break
            symbol = "opaque"
            if tv & 0x80000000:
                symbol = f"ordinal {tv & 0xFFFF}"
            else:
                hnoff = rva_offset(pe, tv)
                candidate = cstr(blob, hnoff + 2) if hnoff is not None else ""
                if candidate and all(32 <= ord(ch) < 127 for ch in candidate):
                    symbol = candidate
            iat_va = base + first + index * 4
            if iat_va in targets:
                matched.add(iat_va)
            if iat_va in targets or not targets:
                print(f"- [{index}] IAT 0x{iat_va:08X} -> 0x{iv:08X}; lookup=0x{tv:08X}; symbol={symbol}")
        print("")
    print("## Requested IAT targets\n")
    for target in sorted(targets):
        print(f"- 0x{target:08X}: " + ("matched descriptor FirstThunk entry" if target in matched else "not matched by descriptor FirstThunk table"))
    if count == 0:
        print("- No plausible .idata import descriptors found by bounded scan.")

if __name__ == "__main__":
    main()
