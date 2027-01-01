#!/usr/bin/env python3
"""Resolve VMTs for the graphics classes used by ProcessWords.

Reuse the shared Delphi VMT/TD32 resolver while extending its class set only
for this signature-image trace. This avoids broadening unrelated workflows.
"""
import resolve_delphi_vmt_slots as resolver

resolver.TARGET_CLASSES = tuple(resolver.TARGET_CLASSES) + (
    "TBitmap",
    "TCanvas",
    "TFont",
    "TComponent",
)

if __name__ == "__main__":
    resolver.main()
