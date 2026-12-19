# Win32 printer import trace — 2026-12-08

## Evidence

Static PE import-table / executable-section reference scan for `EmwatMethods.bpl1`:

| Imported API | IAT VA | Executable-section reference |
|---|---:|---:|
| `gdi32.dll!DeleteDC` | `0x0062F044` | `0x0040297A` |
| `winspool.drv!OpenPrinterA` | `0x0062F9E4` | `0x004044E6` |
| `winspool.drv!OpenPrinterW` | `0x0062F9E8` | `0x004044DE` |
| `winspool.drv!GetPrinterA` | `0x0062F9EC` | `0x004044D6` |
| `winspool.drv!EnumPrintersA` | `0x0062F9F0` | `0x004044CE` |
| `winspool.drv!EnumPrintersW` | `0x0062F9F4` | `0x004044C6` |
| `winspool.drv!EnumJobsW` | `0x0062F9F8` | `0x004044BE` |
| `winspool.drv!ClosePrinter` | `0x0062F9FC` | `0x004044B6` |

- Workflow: [parallel contract closure run 48046028099](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48046028099)
- Artifact: `16161117540`, `emwat-contract-winspool-xrefs.zip`

## Interpretation boundary

The listed executable references are import thunks around the IAT, not proof that each API is called by an application path. No printer enumeration/job-management callsite or structure contract is established by this artifact alone. Do not claim Windows printer-manager parity from import presence.

## Next trace

1. Resolve callers of the import thunks and map the actual printer enumeration / open / query / close sequence.
2. Recover the structures and buffer-size retry behavior used by `EnumPrinters`, `GetPrinter`, and `EnumJobs`.
3. Compare those behaviors with the Linux CUPS adapter and mark supported / partial / unsupported operations.
4. Keep physical printer acceptance separate from static API evidence.
