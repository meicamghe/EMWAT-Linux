# CUPS printer discovery adapter — 2026-12-01

## Implemented scope

The Python bridge now has a read-only, injectable pycups adapter in
`python/src/emwat_linux/cups_backend.py`.

- Lists locally configured CUPS printers and sorts by stable case-folded name.
- Marks the configured default only when its name exactly matches an enumerated printer.
- Reports only known printer metadata and valid state/boolean values.
- Reads supported color modes, sides (simplex/duplex declarations), media,
  resolutions (including IPP numeric resolution tuples) and copy-count range from CUPS attributes.
- Keeps missing, malformed or unsupported capability values unavailable rather
  than inventing defaults.
- Loads the system `cups` binding lazily; unit tests inject a fake connection,
  so the print request model does not require CUPS at import time.
- Normalizes daemon/binding exceptions without leaking raw daemon error text.
- Rejects actual embedded NUL characters in printer metadata and query identifiers before passing values across the CUPS boundary; regression fixtures use Python NUL escapes rather than a literal backslash-plus-zero sequence.

## Deliberate non-goals

This is discovery and capability inspection only. It does not submit jobs,
cancel jobs, infer recipient/copy ordering, select a fallback printer, or claim
that a printer physically produced paper. The production environment needs the
system CUPS service and Python CUPS bindings (commonly packaged as
`python3-cups`); the binding is not added as a mandatory PyPI dependency.

## Validation

Fake-connection tests cover deterministic ordering, default selection,
capability parsing, malformed values, invalid printer identifiers, unavailable
capabilities and normalized backend failures. These tests do not replace a
local CUPS daemon or physical printer validation.


## CI evidence

Python bridge transport run #46596918697 passed on code commit d2a135a9223e32436eb181850af66ce1ec6910b7: 228 passed, 2 skipped, 50 subtests passed. The run exercises the injected fake CUPS connection and does not contact a local CUPS daemon.


## IPP resolution sequence compatibility

The resolution normalizer accepts both tuple-form and list-form three-integer IPP resolution values, while retaining validation of positive axes and units (dpi or dpcm). A regression fixture covers a bare list triple as well as a list of multiple resolution tuples. This change has not yet been executed in CI.
