"""Read-only validation of EMWAT print intent against discovered CUPS data.

This is a preflight only: it never submits a job or invents recipient/job ordering.
"""
from __future__ import annotations

from dataclasses import dataclass

from emwat_linux.cups_backend import CupsBackendError, CupsPrinterBackend
from emwat_linux.print_request import PrintRequest


@dataclass(frozen=True, slots=True)
class PrintPreflightResult:
    printer_name: str
    ready: bool
    errors: tuple[str, ...]
    warnings: tuple[str, ...]


_COPY_FIELDS = (
    ("copy_main_enabled", "copies_main", "main-recipient"),
    ("copy_cc_enabled", "copies_cc", "CC"),
    ("copy_archive_enabled", "copies_archive", "archive"),
    ("copy_selected_enabled", "copies_selected", "selected"),
)


def validate_print_request(
    request: PrintRequest,
    backend: CupsPrinterBackend,
) -> PrintPreflightResult:
    """Check printer existence/acceptance and advertised copy limits.

    Unknown CUPS attributes are warnings, not guessed defaults. Each copy
    category is checked independently; this function does not expand it into
    jobs or decide which recipients/documents should be printed.
    """
    if not isinstance(request, PrintRequest):
        raise TypeError("request must be a PrintRequest")
    if request.printer_id is None:
        raise ValueError("print request must select a printer before preflight")

    try:
        printers = backend.list_printers()
    except CupsBackendError as exc:
        return PrintPreflightResult(
            request.printer_id, False, (f"CUPS printer discovery failed: {exc}",), ()
        )
    printer = next((item for item in printers if item.name == request.printer_id), None)
    if printer is None:
        return PrintPreflightResult(
            request.printer_id, False, ("selected printer was not found in CUPS",), ()
        )

    errors: list[str] = []
    warnings: list[str] = []
    if printer.accepting_jobs is False:
        errors.append("selected printer is not accepting jobs")
    elif printer.accepting_jobs is None:
        warnings.append("CUPS did not report whether the printer accepts jobs")
    if printer.state == 5:
        warnings.append("CUPS reports that the printer queue is stopped")
    elif printer.state is None:
        warnings.append("CUPS did not report a valid printer state")

    try:
        capabilities = backend.get_capabilities(printer.name)
    except CupsBackendError as exc:
        errors.append(f"CUPS printer capability query failed: {exc}")
        return PrintPreflightResult(
            printer.name, False, tuple(errors), tuple(warnings)
        )
    supported = capabilities.copies_supported
    if supported is None:
        warnings.append("CUPS did not report a valid copies-supported range")
    else:
        minimum, maximum = supported
        for enabled_field, count_field, label in _COPY_FIELDS:
            if not getattr(request, enabled_field):
                continue
            count = getattr(request, count_field)
            if not minimum <= count <= maximum:
                errors.append(
                    f"{label} copy count {count} is outside printer range "
                    f"{minimum}..{maximum}"
                )

    return PrintPreflightResult(
        printer.name, not errors, tuple(errors), tuple(warnings)
    )


__all__ = ["PrintPreflightResult", "validate_print_request"]
