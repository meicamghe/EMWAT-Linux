from types import SimpleNamespace

from trace_pe_target import va_to_raw


class FakeSection:
    VirtualAddress = 0x1000
    Misc_VirtualSize = 0x300
    SizeOfRawData = 0x100
    PointerToRawData = 0x400


class FakePE:
    OPTIONAL_HEADER = SimpleNamespace(ImageBase=0x400000)
    sections = [FakeSection()]
    __data__ = bytes(0x1000)


def test_maps_address_inside_file_backed_section():
    raw, section = va_to_raw(FakePE(), 0x400000 + 0x1080)
    assert raw == 0x480
    assert section is FakePE.sections[0]


def test_rejects_virtual_zero_fill_tail():
    raw, section = va_to_raw(FakePE(), 0x400000 + 0x1100)
    assert raw is None
    assert section is None


def test_rejects_address_before_image_base():
    raw, section = va_to_raw(FakePE(), 0x3FFFFF)
    assert raw is None
    assert section is None


def test_rejects_file_offset_beyond_input_blob():
    pe = FakePE()
    pe.__data__ = bytes(0x450)
    raw, section = va_to_raw(pe, 0x400000 + 0x1080)
    assert raw is None
    assert section is None
