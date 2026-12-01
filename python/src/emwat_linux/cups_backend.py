"""Read-only CUPS printer discovery and capability inspection.

This adapter intentionally does not submit, cancel, or reorder print jobs.
The CUPS binding is loaded lazily so the core request model remains usable
without system CUPS packages and tests can inject a deterministic connection.
"""
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


class CupsBackendError(RuntimeError):
    """Raised when CUPS is unavailable or cannot answer a read-only query."""


@dataclass(frozen=True, slots=True)
class CupsPrinter:
    name: str
    info: str | None
    location: str | None
    make_and_model: str | None
    state: int | None
    accepting_jobs: bool | None
    shared: bool | None
    is_default: bool


@dataclass(frozen=True, slots=True)
class CupsPrinterCapabilities:
    color_modes: tuple[str, ...]
    sides: tuple[str, ...]
    media: tuple[str, ...]
    resolutions: tuple[str, ...]
    copies_supported: tuple[int, int] | None


_CAPABILITY_ATTRIBUTES = (
    "print-color-mode-supported",
    "sides-supported",
    "media-supported",
    "printer-resolution-supported",
    "copies-supported",
)


def _optional_text(value: Any) -> str | None:
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        return None
    return value


def _optional_bool(value: Any) -> bool | None:
    return value if isinstance(value, bool) else None


def _optional_state(value: Any) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value not in (3, 4, 5):
        return None
    return value


def _string_values(value: Any) -> tuple[str, ...]:
    if isinstance(value, str):
        values = (value,)
    elif isinstance(value, (tuple, list)):
        values = tuple(value)
    else:
        return ()
    result = []
    for item in values:
        text = _optional_text(item)
        if text is not None and text not in result:
            result.append(text)
    return tuple(result)


def _resolution_values(value: Any) -> tuple[str, ...]:
    """Normalize pycups IPP resolution tuples without assuming string output."""
    if isinstance(value, str):
        return _string_values(value)
    if isinstance(value, (tuple, list)) and len(value) == 3 and all(
        isinstance(part, int) and not isinstance(part, bool) for part in value
    ):
        candidates = (value,)
    elif isinstance(value, (tuple, list)):
        candidates = tuple(value)
    else:
        return ()
    result = []
    for item in candidates:
        if isinstance(item, str):
            rendered = _optional_text(item)
        elif (
            isinstance(item, (tuple, list)) and len(item) == 3
            and all(isinstance(part, int) and not isinstance(part, bool) for part in item)
        ):
            x_dpi, y_dpi, units = item
            if x_dpi <= 0 or y_dpi <= 0 or units not in (3, 4):
                continue
            suffix = "dpi" if units == 3 else "dpcm"
            rendered = f"{x_dpi}x{y_dpi}{suffix}"
        else:
            rendered = None
        if rendered is not None and rendered not in result:
            result.append(rendered)
    return tuple(result)


def _copies_range(value: Any) -> tuple[int, int] | None:
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        return None
    minimum, maximum = value
    if (
        isinstance(minimum, bool) or not isinstance(minimum, int)
        or isinstance(maximum, bool) or not isinstance(maximum, int)
        or minimum < 1 or maximum < minimum
    ):
        return None
    return minimum, maximum


class CupsPrinterBackend:
    """Read-only adapter over a pycups-compatible connection object."""

    def __init__(self, connection: object | None = None) -> None:
        self._connection = connection

    def _get_connection(self) -> object:
        if self._connection is not None:
            return self._connection
        try:
            import cups  # type: ignore[import-not-found]
        except ImportError as exc:
            raise CupsBackendError(
                "CUPS Python bindings are unavailable; install the system python3-cups package"
            ) from exc
        try:
            self._connection = cups.Connection()
        except Exception as exc:
            raise CupsBackendError("Cannot connect to the local CUPS service") from exc
        return self._connection

    def list_printers(self) -> tuple[CupsPrinter, ...]:
        connection = self._get_connection()
        try:
            raw_printers = connection.getPrinters()
            default_name = connection.getDefault()
        except Exception as exc:
            raise CupsBackendError("CUPS printer discovery failed") from exc
        if not isinstance(raw_printers, Mapping):
            raise CupsBackendError("CUPS returned an invalid printer inventory")

        printers = []
        for name, attributes in raw_printers.items():
            printer_name = _optional_text(name)
            if printer_name is None or not isinstance(attributes, Mapping):
                continue
            printers.append(CupsPrinter(
                name=printer_name,
                info=_optional_text(attributes.get("printer-info")),
                location=_optional_text(attributes.get("printer-location")),
                make_and_model=_optional_text(attributes.get("printer-make-and-model")),
                state=_optional_state(attributes.get("printer-state")),
                accepting_jobs=_optional_bool(attributes.get("printer-is-accepting-jobs")),
                shared=_optional_bool(attributes.get("printer-is-shared")),
                is_default=printer_name == default_name,
            ))
        return tuple(sorted(printers, key=lambda printer: printer.name.casefold()))

    def get_capabilities(self, printer_name: str) -> CupsPrinterCapabilities:
        if _optional_text(printer_name) is None:
            raise ValueError("printer_name must be non-empty text without NUL")
        connection = self._get_connection()
        try:
            attributes = connection.getPrinterAttributes(
                printer_name, requested_attributes=list(_CAPABILITY_ATTRIBUTES)
            )
        except Exception as exc:
            raise CupsBackendError("CUPS printer capability query failed") from exc
        if not isinstance(attributes, Mapping):
            raise CupsBackendError("CUPS returned invalid printer capabilities")
        return CupsPrinterCapabilities(
            color_modes=_string_values(attributes.get("print-color-mode-supported")),
            sides=_string_values(attributes.get("sides-supported")),
            media=_string_values(attributes.get("media-supported")),
            resolutions=_resolution_values(attributes.get("printer-resolution-supported")),
            copies_supported=_copies_range(attributes.get("copies-supported")),
        )


__all__ = [
    "CupsBackendError",
    "CupsPrinter",
    "CupsPrinterCapabilities",
    "CupsPrinterBackend",
]
