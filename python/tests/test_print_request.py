import pytest

from emwat_linux.print_request import (
    PageMode,
    PageSelection,
    PrintRequest,
    resolve_page_selection,
)


def test_default_request_is_immutable_and_represents_all_pages():
    request = PrintRequest()
    assert request.page_selection == PageSelection(PageMode.ALL)
    assert request.copies_main == request.copies_cc == 1
    with pytest.raises((AttributeError, TypeError)):
        request.copies_main = 2


def test_copy_category_enable_flags_preserve_form_defaults():
    request = PrintRequest()
    assert request.copy_main_enabled is True
    assert request.copy_cc_enabled is False
    assert request.copy_archive_enabled is False
    assert request.copy_selected_enabled is False


@pytest.mark.parametrize("field", [
    "copy_main_enabled", "copy_cc_enabled",
    "copy_archive_enabled", "copy_selected_enabled",
])
def test_copy_category_enable_flags_require_booleans(field):
    with pytest.raises(ValueError):
        PrintRequest(**{field: 1})


def test_explicit_page_selection_keeps_expression_without_interpreting_it():
    selection = PageSelection(PageMode.EXPLICIT, "2,3,5-10")
    assert selection.expression == "2,3,5-10"


@pytest.mark.parametrize("selection", [
    PageSelection(PageMode.ALL),
    PageSelection(PageMode.CURRENT),
])
def test_non_explicit_modes_have_no_expression(selection):
    assert selection.expression is None


def test_explicit_mode_requires_expression():
    with pytest.raises(ValueError):
        PageSelection(PageMode.EXPLICIT)
    with pytest.raises(ValueError):
        PageSelection(PageMode.EXPLICIT, "  ")


def test_expression_is_rejected_for_all_and_current_modes():
    with pytest.raises(ValueError):
        PageSelection(PageMode.ALL, "1-2")
    with pytest.raises(ValueError):
        PageSelection(PageMode.CURRENT, "1")


def test_request_keeps_recipient_groups_and_flags_separate():
    request = PrintRequest(
        main_recipient_ids=("main-1", "main-2"),
        cc_recipient_ids=("cc-1",),
        print_cc_on_main=True,
        selected_cc_only=True,
        remember_settings=True,
    )
    assert request.main_recipient_ids == ("main-1", "main-2")
    assert request.cc_recipient_ids == ("cc-1",)
    assert request.print_cc_on_main and request.selected_cc_only
    assert request.remember_settings


@pytest.mark.parametrize("value", [0, 201, -1, True, 1.5, "2", None])
def test_copy_counts_are_bounded_integers(value):
    with pytest.raises(ValueError):
        PrintRequest(copies_main=value)


@pytest.mark.parametrize("field", [
    "copies_main", "copies_cc", "copies_archive", "copies_selected",
])
def test_every_copy_category_accepts_boundary_values(field):
    assert getattr(PrintRequest(**{field: 1}), field) == 1
    assert getattr(PrintRequest(**{field: 200}), field) == 200


def test_rejects_malformed_identifiers_and_non_boolean_flags():
    with pytest.raises(ValueError):
        PrintRequest(main_recipient_ids=["main-1"])
    with pytest.raises(ValueError):
        PrintRequest(cc_recipient_ids=("",))
    with pytest.raises(ValueError):
        PrintRequest(main_recipient_ids=("recipient\0tail",))
    with pytest.raises(ValueError):
        PrintRequest(cc_recipient_ids=("cc\0tail",))
    with pytest.raises(ValueError):
        PrintRequest(print_cc_on_main=1)
    with pytest.raises(ValueError):
        PrintRequest(printer_id="  ")
    with pytest.raises(ValueError):
        PrintRequest(printer_id="printer\0other")


@pytest.mark.parametrize("value", [(" ",), ("\t",), ("\n",)])
def test_rejects_whitespace_only_recipient_identifiers(value):
    with pytest.raises(ValueError):
        PrintRequest(main_recipient_ids=value)


def test_preserves_nonblank_recipient_identifier_verbatim():
    request = PrintRequest(main_recipient_ids=("  recipient-7  ",))
    assert request.main_recipient_ids == ("  recipient-7  ",)


@pytest.mark.parametrize(
    ("selection", "current_page", "expected"),
    [
        (PageSelection(PageMode.ALL), None, (1, 2, 3, 4)),
        (PageSelection(PageMode.CURRENT), 3, (3,)),
        (PageSelection(PageMode.EXPLICIT, "2,4-5"), None, (2, 4, 5)),
    ],
)
def test_resolves_request_page_selection(selection, current_page, expected):
    assert resolve_page_selection(
        selection, 5 if selection.mode is PageMode.EXPLICIT else 4,
        current_page=current_page,
    ) == expected


def test_rejects_missing_or_incompatible_current_page_for_request_mode():
    with pytest.raises(ValueError):
        resolve_page_selection(PageSelection(PageMode.CURRENT), 4)
    with pytest.raises(ValueError):
        resolve_page_selection(PageSelection(PageMode.ALL), 4, current_page=1)
    with pytest.raises(ValueError):
        resolve_page_selection(
            PageSelection(PageMode.EXPLICIT, "1-2"), 4, current_page=1
        )


def test_rejects_non_page_selection_input():
    with pytest.raises(ValueError):
        resolve_page_selection("all", 4)
