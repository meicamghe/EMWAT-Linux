#!/usr/bin/env python3
"""List PE image bases in an installer ZIP and resolve target VAs to modules."""
from __future__ import annotations

import argparse
import zipfile
from pathlib import PurePosixPath

import pefile


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("archive")
    parser.add_argument("--targets", nargs="*", default=[])
    args = parser.parse_args()
    targets = [int(value, 0) for value in args.targets]

    rows: list[tuple[str, int, int, int, str]] = []
    with zipfile.ZipFile(args.archive) as archive:
        for member in archive.namelist():
            path = PurePosixPath(member)
            if not member or member.endswith("/") or ".." in path.parts:
                continue
            try:
                data = archive.read(member)
                if not data.startswith(b"MZ"):
                    continue
                pe = pefile.PE(data=data, fast_load=True)
                image_base = int(pe.OPTIONAL_HEADER.ImageBase)
                image_size = int(pe.OPTIONAL_HEADER.SizeOfImage)
                matches: list[str] = []
                for target in targets:
                    if image_base <= target < image_base + image_size:
                        rva = target - image_base
                        section_name = "headers/unmapped"
                        for section in pe.sections:
                            start = int(section.VirtualAddress)
                            span = max(
                                int(section.Misc_VirtualSize),
                                int(section.SizeOfRawData),
                            )
                            if start <= rva < start + span:
                                name = section.Name.rstrip(b"\\0").decode(
                                    "ascii", errors="replace"
                                )
                                executable = bool(
                                    int(section.Characteristics)
                                    & 0x20000000
                                )
                                section_name = (
                                    f"{name} (RVA 0x{rva:X}, "
                                    f"executable={executable})"
                                )
                                break
                        matches.append(
                            f"0x{target:08X}: {section_name}"
                        )
                rows.append(
                    (
                        member,
                        image_base,
                        image_size,
                        len(data),
                        "; ".join(matches) if matches else "—",
                    )
                )
            except Exception as exc:  # malformed/non-PE archive member
                rows.append((member, 0, 0, 0, f"PE parse error: {exc}"))

    print("# Installer PE image-base inventory")
    print()
    print(f"- Archive: `{args.archive}`")
    print(f"- PE members parsed: {len(rows)}")
    print()
    print("| Archive member | ImageBase | SizeOfImage | File bytes | Target VA membership |")
    print("|---|---:|---:|---:|---|")
    for member, image_base, image_size, file_size, matches in sorted(rows):
        if image_base:
            print(
                f"| `{member}` | `0x{image_base:08X}` | "
                f"`0x{image_size:X}` | {file_size} | {matches} |"
            )
        else:
            print(f"| `{member}` | — | — | — | {matches} |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
