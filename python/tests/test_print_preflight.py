import pytest

from emwat_linux.cups_backend import CupsPrinterBackend
from emwat_linux.print_preflight import validate_print_request
from emwat_linux.print_request import PrintRequest


class FakeConnection:
    def __init__(self, *, accepting=True, state=3, copies=(1, 200), include_copies=True):
        self.accepting = accepting
        self.state = state
        self.copies = copies
        self.include_copies = include_copies
        self.capability_queries = 0

    def getPrinters(self):
        return {
            "office": {
                "printer-state": self.state,
                "printer-is-accepting-jobs": self.accepting,
            }
        }

    def getDefault(self):
        return "office"

    def getPrinterAttributes(self, name, requested_attributes=None):
        self.capability_queries += 1
        return {"copies-supported": self.copies} if self.include_copies else {}


def test_preflight_accepts_known_printer_and_independent_copy_counts():
    backend = CupsPrinterBackend(FakeConnection())
    result = validate_print_request(
        PrintRequest(
            printer_id="office",
            copies_main=2,
            copies_cc=3,
            copies_archive=4,
            copies_selected=5,
            copy_cc_enabled=True,
            copy_archive_enabled=True,
            copy_selected_enabled=True,
        ),
        backend,
    )
    assert result.ready
    assert result.errors == ()
    assert result.warnings == ()


def test_stopped_queue_is_not_ready_even_if_accepting_jobs_is_true():
    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(FakeConnection(accepting=True, state=5)),
    )
    assert not result.ready
    assert result.errors == ("CUPS reports that the printer queue is stopped",)
    assert result.warnings == ()


def test_unknown_printer_state_is_reported_without_inventing_a_state():
    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(FakeConnection(accepting=True, state=None)),
    )
    assert result.ready
    assert result.warnings == ("CUPS did not report a valid printer state",)


def test_preflight_rejects_printer_that_is_not_accepting_jobs():
    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(FakeConnection(accepting=False)),
    )
    assert not result.ready
    assert result.errors == ("selected printer is not accepting jobs",)


def test_preflight_reports_each_copy_category_outside_advertised_range():
    result = validate_print_request(
        PrintRequest(
            printer_id="office",
            copies_main=1,
            copies_cc=3,
            copies_archive=5,
            copies_selected=2,
            copy_archive_enabled=True,
        ),
        CupsPrinterBackend(FakeConnection(copies=(2, 4))),
    )
    assert not result.ready
    assert len(result.errors) == 2
    assert "main-recipient copy count 1" in result.errors[0]
    assert "archive copy count 5" in result.errors[1]


def test_preflight_ignores_copy_counts_for_disabled_categories():
    result = validate_print_request(
        PrintRequest(
            printer_id="office",
            copies_main=1,
            copies_cc=200,
            copies_archive=199,
            copies_selected=150,
            copy_cc_enabled=False,
            copy_archive_enabled=False,
            copy_selected_enabled=False,
        ),
        CupsPrinterBackend(FakeConnection(copies=(1, 1))),
    )
    assert result.ready
    assert result.errors == ()


def test_preflight_checks_enabled_non_main_copy_categories():
    result = validate_print_request(
        PrintRequest(
            printer_id="office",
            copies_main=1,
            copies_cc=2,
            copy_cc_enabled=True,
        ),
        CupsPrinterBackend(FakeConnection(copies=(1, 1))),
    )
    assert not result.ready
    assert result.errors == ("CC copy count 2 is outside printer range 1..1",)


def test_missing_copies_capability_is_warning_not_a_guessed_default():
    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(FakeConnection(include_copies=False)),
    )
    assert result.ready
    assert result.warnings == ("CUPS did not report a valid copies-supported range",)


def test_missing_printer_does_not_query_capabilities():
    class MissingPrinter(FakeConnection):
        def getPrinters(self):
            return {}

    missing = MissingPrinter()
    result = validate_print_request(
        PrintRequest(printer_id="missing"),
        CupsPrinterBackend(missing),
    )
    assert not result.ready
    assert missing.capability_queries == 0
    assert "not found" in result.errors[0]


def test_unknown_acceptance_state_is_warning():
    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(FakeConnection(accepting=None)),
    )
    assert result.ready
    assert result.warnings == ("CUPS did not report whether the printer accepts jobs",)


@pytest.mark.parametrize("candidate", [None, "invalid"])
def test_preflight_rejects_wrong_request_type(candidate):
    with pytest.raises(TypeError):
        validate_print_request(candidate, CupsPrinterBackend(FakeConnection()))


def test_preflight_requires_explicit_printer_selection():
    with pytest.raises(ValueError, match="select a printer"):
        validate_print_request(PrintRequest(), CupsPrinterBackend(FakeConnection()))



def test_preflight_reports_cups_discovery_failure_as_not_ready():
    from emwat_linux.cups_backend import CupsBackendError

    class BrokenDiscovery:
        def list_printers(self):
            raise CupsBackendError("Cannot connect to the local CUPS service")

    result = validate_print_request(PrintRequest(printer_id="office"), BrokenDiscovery())
    assert not result.ready
    assert result.printer_name == "office"
    assert result.errors == ("CUPS printer discovery failed: Cannot connect to the local CUPS service",)


def test_preflight_reports_capability_query_failure_as_not_ready():
    from emwat_linux.cups_backend import CupsBackendError

    class BrokenCapabilities(FakeConnection):
        def getPrinterAttributes(self, name, requested_attributes=None):
            raise RuntimeError("transport unavailable")

    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(BrokenCapabilities()),
    )
    assert not result.ready
    assert result.printer_name == "office"
    assert result.errors == ("CUPS printer capability query failed: CUPS printer capability query failed",)


def test_capability_failure_preserves_known_printer_rejection():
    class RejectedAndUnavailable(FakeConnection):
        def __init__(self):
            super().__init__(accepting=False)

        def getPrinterAttributes(self, name, requested_attributes=None):
            raise RuntimeError("transport unavailable")

    result = validate_print_request(
        PrintRequest(printer_id="office"),
        CupsPrinterBackend(RejectedAndUnavailable()),
    )
    assert not result.ready
    assert result.errors == (
        "selected printer is not accepting jobs",
        "CUPS printer capability query failed: CUPS printer capability query failed",
    )
