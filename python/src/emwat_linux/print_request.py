"""Toolkit- and backend-independent print request data model.

The model records recovered UI dimensions without assuming print ordering or
Windows event-handler semantics that have not yet been reverse-engineered.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from emwat_linux.print_page_range import resolve_print_pages


class PageMode(str, Enum):
    ALL = "all"
    CURRENT = "current"
    EXPLICIT = "explicit"


@dataclass(frozen=True, slots=True)
class PageSelection:
    mode: PageMode = PageMode.ALL
    expression: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.mode, PageMode):
            raise ValueError("page mode must be a PageMode value")
        if self.mode is PageMode.EXPLICIT:
            if not isinstance(self.expression, str) or not self.expression.strip():
                raise ValueError("explicit page mode requires a non-empty expression")
        elif self.expression is not None:
            raise ValueError("page expression is only valid in explicit page mode")



def resolve_page_selection(
    selection: PageSelection,
    page_count: int,
    *,
    current_page: int | None = None,
) -> tuple[int, ...]:
    """Resolve a validated request selection once document pagination is known."""
    if not isinstance(selection, PageSelection):
        raise ValueError("selection must be a PageSelection")
    return resolve_print_pages(
        selection.mode.value,
        page_count,
        current_page=current_page,
        expression=selection.expression,
    )


@dataclass(frozen=True, slots=True)
class PrintRequest:
    """Immutable print intent; it does not prescribe unit ordering or dispatch."""

    printer_id: str | None = None
    main_recipient_ids: tuple[str, ...] = ()
    cc_recipient_ids: tuple[str, ...] = ()
    print_cc_on_main: bool = False
    selected_cc_only: bool = False
    page_selection: PageSelection = PageSelection()
    copies_main: int = 1
    copies_cc: int = 1
    copies_archive: int = 1
    copies_selected: int = 1
    copy_main_enabled: bool = True
    copy_cc_enabled: bool = False
    copy_archive_enabled: bool = False
    copy_selected_enabled: bool = False
    remember_settings: bool = False

    def __post_init__(self) -> None:
        if self.printer_id is not None and (
            not isinstance(self.printer_id, str)
            or not self.printer_id.strip()
            or "\0" in self.printer_id
        ):
            raise ValueError("printer_id must be a non-empty string when supplied")
        for name in ("main_recipient_ids", "cc_recipient_ids"):
            values = getattr(self, name)
            if not isinstance(values, tuple) or any(
                not isinstance(item, str) or not item.strip() or "\0" in item for item in values
            ):
                raise ValueError(f"{name} must be a tuple of non-empty string identifiers")
        for name in ("copies_main", "copies_cc", "copies_archive", "copies_selected"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 200:
                raise ValueError(f"{name} must be an integer between 1 and 200")
        for name in (
            "print_cc_on_main", "selected_cc_only", "copy_main_enabled",
            "copy_cc_enabled", "copy_archive_enabled", "copy_selected_enabled",
            "remember_settings",
        ):
            if not isinstance(getattr(self, name), bool):
                raise ValueError(f"{name} must be a boolean")
        if not isinstance(self.page_selection, PageSelection):
            raise ValueError("page_selection must be a PageSelection")
