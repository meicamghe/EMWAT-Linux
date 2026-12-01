import struct

import pytest

from analyze_emwat_td32 import parse_td32


def directory_blob(*, header_size=16, entry_size=12, count=0):
    return struct.pack("<HHIII", header_size, entry_size, count, 0, 0)


def test_parse_empty_well_formed_directory():
    entries, names, modules, procedures = parse_td32(
        directory_blob(), base=0, end=16, dir_off=0
    )
    assert entries == []
    assert names == []
    assert modules == {}
    assert procedures == []


@pytest.mark.parametrize(
    ("blob", "base", "end", "directory_offset"),
    [
        (b"\x00" * 8, 0, 8, 0),
        (directory_blob(header_size=8), 0, 16, 0),
        (directory_blob(), -1, 16, 0),
        (directory_blob(), 0, 16, -1),
        (directory_blob(), 0, 16, 4),
        (directory_blob(entry_size=8), 0, 16, 0),
        (directory_blob(count=100001), 0, 16, 0),
        (directory_blob(header_size=32), 0, 16, 0),
    ],
)
def test_rejects_malformed_directory_bounds(blob, base, end, directory_offset):
    with pytest.raises(ValueError):
        parse_td32(blob, base, end, directory_offset)


def test_rejects_directory_table_truncated_by_end_bound():
    blob = directory_blob(count=1) + b"\x00" * 11
    with pytest.raises(ValueError):
        parse_td32(blob, base=0, end=27, dir_off=0)
