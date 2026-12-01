import pytest

from emwat_linux.cups_backend import (
    CupsBackendError,
    CupsPrinterBackend,
)


class FakeCupsConnection:
    def __init__(self):
        self.capability_request = None

    def getPrinters(self):
        return {
            "z-office": {
                "printer-info": "Office laser",
                "printer-location": "Floor 2",
                "printer-make-and-model": "Example Laser",
                "printer-state": 3,
                "printer-is-accepting-jobs": True,
                "printer-is-shared": False,
            },
            "a-label": {
                "printer-info": "Label printer",
                "printer-state": 5,
                "printer-is-accepting-jobs": False,
                "printer-is-shared": True,
            },
            "bad\0name": {"printer-state": 3},
            "invalid-attributes": None,
        }

    def getDefault(self):
        return "z-office"

    def getPrinterAttributes(self, name, requested_attributes=None):
        self.capability_request = (name, requested_attributes)
        return {
            "print-color-mode-supported": ["monochrome", "color", "color"],
            "sides-supported": ("one-sided", "two-sided-long-edge"),
            "media-supported": ["iso_a4_210x297mm", "na_letter_8.5x11in"],
            "printer-resolution-supported": [(300, 300, 3), (600, 600, 3), (300, 300, 3)],
            "copies-supported": (1, 200),
        }


def test_lists_printers_in_stable_order_and_marks_default():
    backend = CupsPrinterBackend(FakeCupsConnection())
    printers = backend.list_printers()
    assert [printer.name for printer in printers] == ["a-label", "z-office"]
    assert printers[0].state == 5
    assert printers[0].accepting_jobs is False
    assert printers[0].shared is True
    assert printers[1].is_default is True
    assert printers[1].info == "Office laser"
    assert printers[0].location is None


def test_reads_capabilities_without_guessing_missing_values():
    connection = FakeCupsConnection()
    capabilities = CupsPrinterBackend(connection).get_capabilities("z-office")
    assert capabilities.color_modes == ("monochrome", "color")
    assert capabilities.sides == ("one-sided", "two-sided-long-edge")
    assert capabilities.media == ("iso_a4_210x297mm", "na_letter_8.5x11in")
    assert capabilities.resolutions == ("300x300dpi", "600x600dpi")
    assert capabilities.copies_supported == (1, 200)
    assert connection.capability_request[0] == "z-office"
    assert "sides-supported" in connection.capability_request[1]


@pytest.mark.parametrize("value", ["", " ", "bad\0printer", None, 4])
def test_rejects_invalid_printer_name_before_query(value):
    connection = FakeCupsConnection()
    with pytest.raises(ValueError):
        CupsPrinterBackend(connection).get_capabilities(value)
    assert connection.capability_request is None


def test_invalid_or_unknown_capability_values_remain_unavailable():
    class SparseConnection(FakeCupsConnection):
        def getPrinterAttributes(self, name, requested_attributes=None):
            return {
                "print-color-mode-supported": 42,
                "sides-supported": ["duplex\0hidden", "", "simplex"],
                "copies-supported": (0, 100),
            }

    capabilities = CupsPrinterBackend(SparseConnection()).get_capabilities("a-label")
    assert capabilities.color_modes == ()
    assert capabilities.sides == ("simplex",)
    assert capabilities.copies_supported is None
    assert capabilities.media == ()



def test_normalizes_cups_ipp_resolution_tuples_and_rejects_invalid_units():
    class ResolutionConnection(FakeCupsConnection):
        def getPrinterAttributes(self, name, requested_attributes=None):
            return {
                "printer-resolution-supported": [
                    (300, 300, 3), (118, 118, 4), (0, 300, 3),
                    (300, 300, 9), (True, 300, 3), "1200dpi",
                ]
            }

    capabilities = CupsPrinterBackend(ResolutionConnection()).get_capabilities("z-office")
    assert capabilities.resolutions == ("300x300dpi", "118x118dpcm", "1200dpi")
    class ListTripleConnection(FakeCupsConnection):
        def getPrinterAttributes(self, name, requested_attributes=None):
            return {"printer-resolution-supported": [300, 300, 3]}

    assert CupsPrinterBackend(ListTripleConnection()).get_capabilities("z-office").resolutions == ("300x300dpi",)

def test_cups_query_failures_are_normalized():
    class BrokenConnection:
        def getPrinters(self):
            raise RuntimeError("private daemon detail")

        def getDefault(self):
            return None

    with pytest.raises(CupsBackendError, match="discovery failed") as error:
        CupsPrinterBackend(BrokenConnection()).list_printers()
    assert "private daemon detail" not in str(error.value)


def test_invalid_inventory_shape_is_rejected():
    class BrokenInventory:
        def getPrinters(self):
            return []

        def getDefault(self):
            return None

    with pytest.raises(CupsBackendError, match="invalid printer inventory"):
        CupsPrinterBackend(BrokenInventory()).list_printers()
