# CUPS print preflight — 2026-12-01

## Scope

The `emwat_linux.print_preflight` module adds a read-only check between the immutable `PrintRequest` model and the CUPS discovery adapter. It checks:

- an explicit printer ID is selected and exactly matches a discovered CUPS queue;
- CUPS explicitly reports whether the queue accepts jobs;
- each of the four independent copy counts is within the queue's advertised `copies-supported` range.

## Unknown data policy

Missing/invalid `copies-supported` or unknown `printer-is-accepting-jobs` values produce warnings, not invented defaults. A printer that explicitly refuses jobs or a known copy-range violation produces an error. The four copy categories are checked separately; no ordering or expansion into print jobs is inferred.

## Explicit non-goals

This module does not submit/cancel jobs, render documents, split recipient copies, decide CC policy, persist settings, select a fallback printer, or claim physical print success. Windows handler semantics remain unresolved as recorded in `PRINT-HANDLER-STATIC-TRACE-MAP-2026-12-01.md`.

## Validation status

Regression tests cover ready queues, stopped acceptance, unknown attributes, missing printers, four independent copy limits, and invalid requests. Tests are committed but have not been executed in the authoring environment.



## Enabled copy categories

Preflight validates the advertised CUPS copy range only for copy categories whose corresponding request checkbox is enabled. Disabled categories are not expanded into jobs and their dormant count values do not block readiness. The request model defaults the main-recipient copy checkbox to enabled and the other three categories to disabled, matching the recovered DFM checkbox state. This is UI-state preservation, not recovered job-planning semantics.


## CUPS transport failures

A CUPS discovery or printer-capability query failure now produces a not-ready preflight result with an explicit error instead of escaping as an unhandled backend exception. Capability-query failure is fail-closed because the preflight cannot establish whether enabled copy counts fit the printer's advertised range. This is distinct from a successful capability response that omits an individual attribute: missing attributes remain warnings under the unknown-data policy.


## Preserve independent preflight findings

When CUPS capability lookup fails, preflight now retains any already-established printer-state errors (for example, a queue explicitly refusing jobs) and appends the capability-query failure. This avoids replacing a known rejection with a less informative transport error. A regression test covers the combined failure case; tests have not been executed in this authoring environment.


## Queue stopped-state visibility

Preflight now reports CUPS printer state 5 (stopped) as a warning independently of the accepting-jobs attribute. A stopped queue may still advertise that it accepts jobs, so the two facts are not collapsed into one Boolean or incorrectly converted into a hard rejection. An unknown/invalid state is also surfaced as a warning. Regression tests cover stopped and unknown states; tests have not been executed in this authoring environment.
