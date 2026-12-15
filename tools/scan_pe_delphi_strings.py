#!/usr/bin/env python3
"""Find Delphi static UnicodeString headers in a bounded PE VA range."""
import argparse
import pathlib
import pefile


def va_to_raw(pe, va):
    rva = va - pe.OPTIONAL_HEADER.ImageBase
    for section in pe.sections:
        start = section.VirtualAddress
        span = max(section.Misc_VirtualSize, section.SizeOfRawData)
        if start <= rva < start + span:
            raw = section.PointerToRawData + rva - start
            if raw < len(pe.__data__):
                return raw, section
    return None, None


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=pathlib.Path)
    parser.add_argument("start_va", type=lambda value: int(value, 0))
    parser.add_argument("end_va", type=lambda value: int(value, 0))
    parser.add_argument("--max-length", type=int, default=256)
    args = parser.parse_args()

    blob = args.input.read_bytes()
    pe = pefile.PE(data=blob, fast_load=False)
    start_raw, section = va_to_raw(pe, args.start_va)
    end_raw, end_section = va_to_raw(pe, args.end_va - 1)
    if start_raw is None or end_raw is None or section != end_section:
        raise SystemExit("scan range must be file-backed by one PE section")
    image_base = pe.OPTIONAL_HEADER.ImageBase
    section_name = section.Name.rstrip(bytes([0])).decode("ascii", "replace")
    print(f"# Delphi UnicodeString scan: 0x{args.start_va:08X}–0x{args.end_va:08X}")
    print(f"- PE section: {section_name}")
    found = 0
    for data_raw in range(start_raw, end_raw + 1):
        if data_raw < 8:
            continue
        refcount = int.from_bytes(blob[data_raw - 8:data_raw - 4], "little", signed=True)
        if refcount != -1:
            continue
        length = int.from_bytes(blob[data_raw - 4:data_raw], "little", signed=True)
        if not (1 <= length <= args.max_length):
            continue
        data_end = data_raw + length * 2
        if data_end + 1 >= len(blob) or blob[data_end:data_end + 2] != bytes([0, 0]):
            continue
        raw_text = blob[data_raw:data_end]
        try:
            value = raw_text.decode("utf-16le")
        except UnicodeDecodeError:
            continue
        if not value or not all(ch.isprintable() or ch in "\\t\\r\\n" for ch in value):
            continue
        va = image_base + section.VirtualAddress + data_raw - section.PointerToRawData
        print(f"- VA 0x{va:08X} (raw 0x{data_raw:08X}, length {length}): {value!r}")
        found += 1
    print(f"\\nFound {found} static UnicodeString(s).")


if __name__ == "__main__":
    main()
