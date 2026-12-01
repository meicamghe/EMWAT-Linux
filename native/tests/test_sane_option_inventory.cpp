#include "emwat/scanner.hpp"

#include <sane/sane.h>

#include <cstdint>
#include <cstring>
#include <stdexcept>
#include <string>
#include <vector>

#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>

namespace {

SANE_Option_Descriptor option{};
SANE_Char option_name[] = "resolution";
SANE_Char option_title[] = "Resolution";
SANE_Char option_description[] = "Mock scanner option";
SANE_Range numeric_range{75, 600, 25};
SANE_Range fixed_range{SANE_FIX(75), SANE_FIX(600), SANE_FIX(25)};
const SANE_Word numeric_words[]{4, 75, 150, 300, 600};
const SANE_String_Const string_values[]{"Flatbed", "ADF", nullptr};
bool fail_value_read{};
SANE_Int descriptor_count = 1;
SANE_Int value_read_count = 0;
SANE_Int descriptor_lookup_count = 0;
SANE_Int set_value_count = 0;

void configure(SANE_Value_Type type, SANE_Constraint_Type constraint, SANE_Int size) {
    option = {};
    option.name = option_name;
    option.title = option_title;
    option.desc = option_description;
    option.type = type;
    option.unit = type == SANE_TYPE_STRING ? SANE_UNIT_NONE : SANE_UNIT_DPI;
    option.size = size;
    option.cap = SANE_CAP_SOFT_DETECT | SANE_CAP_SOFT_SELECT;
    option.constraint_type = constraint;
}

} // namespace

extern "C" {

SANE_Status sane_init(SANE_Int* version_code, SANE_Auth_Callback authorize) {
    (void)authorize;
    if (version_code) *version_code = SANE_VERSION_CODE(1, 0, 0);
    return SANE_STATUS_GOOD;
}

void sane_exit(void) {}

SANE_Status sane_open(SANE_String_Const name, SANE_Handle* handle) {
    (void)name;
    if (!handle) return SANE_STATUS_INVAL;
    *handle = reinterpret_cast<SANE_Handle>(static_cast<std::uintptr_t>(1));
    return SANE_STATUS_GOOD;
}

void sane_close(SANE_Handle handle) { (void)handle; }

const SANE_Option_Descriptor* sane_get_option_descriptor(SANE_Handle handle, SANE_Int index) {
    (void)handle;
    ++descriptor_lookup_count;
    return index >= 1 && index <= descriptor_count ? &option : nullptr;
}

SANE_Status sane_control_option(
    SANE_Handle handle, SANE_Int index, SANE_Action action, void* value, SANE_Int* info) {
    (void)handle;
    (void)index;
    if (info) *info = 0;
    if (action == SANE_ACTION_SET_VALUE) {
        ++set_value_count;
        return SANE_STATUS_INVAL;
    }
    if (action != SANE_ACTION_GET_VALUE || !value) return SANE_STATUS_INVAL;
    ++value_read_count;
    if (fail_value_read) return SANE_STATUS_IO_ERROR;
    if (option.type == SANE_TYPE_STRING) {
        std::strcpy(static_cast<char*>(value), "Auto");
    } else {
        *static_cast<SANE_Word*>(value) = 300;
    }
    return SANE_STATUS_GOOD;
}

} // extern "C"

int main() {
    emwat::SaneScannerBackend backend;

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_RANGE, sizeof(SANE_Word));
    option.constraint.range = &numeric_range;
    auto inventory = backend.inspect_options("mock:scanner");
    assert(inventory.complete);
    assert(inventory.options.size() == 1);
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::readable);
    assert(inventory.options[0].range_min == 75.0);
    assert(inventory.options[0].range_max == 600.0);
    assert(inventory.options[0].range_quantization == 25.0);

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_RANGE, sizeof(SANE_Word));
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::malformed);

    configure(SANE_TYPE_STRING, SANE_CONSTRAINT_RANGE, 16);
    option.constraint.range = &numeric_range;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::malformed);

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_WORD_LIST, sizeof(SANE_Word));
    option.constraint.word_list = numeric_words;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::readable);
    assert(inventory.options[0].numeric_values.size() == 4);
    assert(inventory.options[0].numeric_values.front() == 75.0);
    assert(inventory.options[0].numeric_values.back() == 600.0);

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_WORD_LIST, sizeof(SANE_Word));
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::malformed);

    configure(SANE_TYPE_STRING, SANE_CONSTRAINT_STRING_LIST, 16);
    option.constraint.string_list = string_values;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::readable);
    assert(inventory.options[0].string_values.size() == 2);
    assert(inventory.options[0].string_values[0] == "Flatbed");
    assert(inventory.options[0].string_values[1] == "ADF");

    configure(SANE_TYPE_STRING, SANE_CONSTRAINT_STRING_LIST, 16);
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::malformed);

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_RANGE, sizeof(SANE_Word));
    option.constraint.range = &numeric_range;
    fail_value_read = true;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::read_error);
    fail_value_read = false;

    configure(SANE_TYPE_FIXED, SANE_CONSTRAINT_RANGE, sizeof(SANE_Word));
    option.constraint.range = &fixed_range;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::readable);
    assert(inventory.options[0].range_min == 75.0);
    assert(inventory.options[0].range_max == 600.0);
    assert(inventory.options[0].range_quantization == 25.0);

    configure(SANE_TYPE_BOOL, SANE_CONSTRAINT_NONE, sizeof(SANE_Word));
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::readable);

    configure(SANE_TYPE_STRING, SANE_CONSTRAINT_NONE, 16);
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::readable);

    configure(SANE_TYPE_BUTTON, SANE_CONSTRAINT_NONE, 0);
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::not_readable);

    configure(SANE_TYPE_GROUP, SANE_CONSTRAINT_NONE, 0);
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::not_readable);

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_NONE, sizeof(SANE_Word));
    option.cap = SANE_CAP_INACTIVE;
    value_read_count = 0;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::not_readable);
    assert(value_read_count == 0);

    configure(SANE_TYPE_INT, SANE_CONSTRAINT_NONE, sizeof(SANE_Word));
    option.cap &= ~SANE_CAP_SOFT_DETECT;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.options[0].read_status == emwat::ScannerOptionReadStatus::not_readable);
    assert(value_read_count == 0);

    assert(set_value_count == 0);

    // The inventory is bounded and performs exactly one sentinel lookup.
    configure(SANE_TYPE_INT, SANE_CONSTRAINT_RANGE, sizeof(SANE_Word));
    option.cap = SANE_CAP_INACTIVE;
    descriptor_count = 4097;
    value_read_count = 0;
    descriptor_lookup_count = 0;
    inventory = backend.inspect_options("mock:scanner");
    assert(!inventory.complete);
    assert(inventory.options.size() == 4096);
    assert(value_read_count == 0);
    assert(descriptor_lookup_count == 4097);
    descriptor_count = 1;

    // The per-descriptor bound must not multiply into an unbounded aggregate.
    std::vector<SANE_Word> large_words(4097, 300);
    large_words[0] = 4096;
    configure(SANE_TYPE_INT, SANE_CONSTRAINT_WORD_LIST, sizeof(SANE_Word));
    option.constraint.word_list = large_words.data();
    descriptor_count = 17;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.complete);
    assert(inventory.options.size() == 17);
    std::size_t retained_numeric_values = 0;
    for (const auto& item : inventory.options)
        retained_numeric_values += item.numeric_values.size();
    assert(retained_numeric_values == 65536);
    assert(inventory.options.back().read_status == emwat::ScannerOptionReadStatus::truncated);
    assert(inventory.options.back().numeric_values.empty());
    descriptor_count = 1;

    // Aggregate string payload bytes are bounded across all descriptors too.
    std::vector<std::string> large_strings(256, std::string(255, 'x'));
    std::vector<SANE_String_Const> large_string_pointers;
    large_string_pointers.reserve(large_strings.size() + 1);
    for (const auto& value : large_strings)
        large_string_pointers.push_back(value.c_str());
    large_string_pointers.push_back(nullptr);
    configure(SANE_TYPE_STRING, SANE_CONSTRAINT_STRING_LIST, 256);
    option.constraint.string_list = large_string_pointers.data();
    descriptor_count = 65;
    inventory = backend.inspect_options("mock:scanner");
    assert(inventory.complete);
    assert(inventory.options.size() == 65);
    std::size_t retained_string_values = 0;
    std::size_t retained_string_bytes = 0;
    for (const auto& item : inventory.options) {
        retained_string_values += item.string_values.size();
        for (const auto& value : item.string_values)
            retained_string_bytes += value.size();
    }
    assert(retained_string_values == 16448);
    assert(retained_string_bytes == 16448 * 255);
    assert(retained_string_bytes <= 4 * 1024 * 1024);
    assert(inventory.options.back().read_status == emwat::ScannerOptionReadStatus::truncated);
    assert(inventory.options.back().string_values.size() == 64);
    descriptor_count = 1;

    return 0;
}
