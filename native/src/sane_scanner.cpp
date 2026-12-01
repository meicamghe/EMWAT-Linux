#include "emwat/scanner.hpp"

#include <sane/sane.h>

#include <algorithm>
#include <cmath>
#include <cstring>
#include <array>
#include <limits>
#include <mutex>
#include <string>
#include <utility>

namespace emwat {
namespace {
constexpr SANE_Word max_capability_entries = 4096;
constexpr SANE_Int max_sane_options = 4096;
constexpr std::size_t max_capability_string_length = 256;
constexpr std::size_t max_device_string_length = 256;
constexpr std::size_t max_inventory_constraint_entries = 65536;
constexpr std::size_t max_inventory_string_bytes = 4 * 1024 * 1024;

bool sane_text_equals(const SANE_Char* value, const char* expected) {
    if (!value || !expected) return false;
    std::size_t index = 0;
    while (index < max_capability_string_length && value[index] && expected[index]) {
        if (value[index] != static_cast<SANE_Char>(expected[index])) return false;
        ++index;
    }
    return index < max_capability_string_length && value[index] == 0 && expected[index] == 0;
}
std::mutex& sane_mutex() {
    static std::mutex value;
    return value;
}

class SaneSession {
public:
    SaneSession() {
        SANE_Int version = 0;
        const auto status = sane_init(&version, nullptr);
        if (status != SANE_STATUS_GOOD)
            throw ScannerError(std::string("SANE initialization failed: ") + sane_strstatus(status));
        active_ = true;
    }
    ~SaneSession() { if (active_) sane_exit(); }
    SaneSession(const SaneSession&) = delete;
    SaneSession& operator=(const SaneSession&) = delete;
private:
    bool active_{};
};

class SaneHandle {
public:
    explicit SaneHandle(const std::string& id) {
        require_valid_scanner_device_id(id);
        const auto status = sane_open(reinterpret_cast<const SANE_Char*>(id.c_str()), &handle_);
        if (status != SANE_STATUS_GOOD)
            throw ScannerError(std::string("Cannot open scanner: ") + sane_strstatus(status));
        active_ = true;
    }
    ~SaneHandle() { if (active_) sane_close(handle_); }
    SaneHandle(const SaneHandle&) = delete;
    SaneHandle& operator=(const SaneHandle&) = delete;
    [[nodiscard]] SANE_Handle get() const noexcept { return handle_; }
private:
    SANE_Handle handle_{};
    bool active_{};
};

class SaneScanGuard {
public:
    explicit SaneScanGuard(SANE_Handle handle) noexcept : handle_(handle) {}
    ~SaneScanGuard() {
        if (active_) sane_cancel(handle_);
    }
    SaneScanGuard(const SaneScanGuard&) = delete;
    SaneScanGuard& operator=(const SaneScanGuard&) = delete;
    void complete() noexcept { active_ = false; }
private:
    SANE_Handle handle_{};
    bool active_{true};
};

void set_string_option(SANE_Handle handle, const char* name, const std::string& value) {
    SANE_Int index = 0;
    const SANE_Option_Descriptor* descriptor = nullptr;
    for (index = 1; index <= max_sane_options; ++index) {
        descriptor = sane_get_option_descriptor(handle, index);
        if (!descriptor) break;
        if (descriptor->name && sane_text_equals(descriptor->name, name))
            break;
    }
    if (index > max_sane_options) descriptor = nullptr;
    if (!descriptor) throw ScannerError(std::string("Scanner does not support option: ") + name);
    if (!(descriptor->cap & SANE_CAP_SOFT_SELECT) || !(descriptor->cap & SANE_CAP_SOFT_DETECT) ||
        (descriptor->cap & SANE_CAP_INACTIVE) || descriptor->type != SANE_TYPE_STRING ||
        descriptor->size <= 0)
        throw ScannerError(std::string("Scanner option is unavailable or incompatible: ") + name);
    require_valid_scanner_option_value(value, static_cast<std::size_t>(descriptor->size));
    std::vector<SANE_Char> buffer(static_cast<std::size_t>(descriptor->size), 0);
    std::memcpy(buffer.data(), value.c_str(), value.size() + 1);
    SANE_Int info = 0;
    const auto status = sane_control_option(handle, index, SANE_ACTION_SET_VALUE, buffer.data(), &info);
    if (status != SANE_STATUS_GOOD)
        throw ScannerError(std::string("Cannot set scanner option ") + name + ": " + sane_strstatus(status));
}

void set_resolution_option(SANE_Handle handle, double dpi) {
    if (!std::isfinite(dpi) || dpi <= 0.0 || dpi > 100000.0)
        throw ScannerError("Scan resolution must be finite and between 0 and 100000 DPI");
    SANE_Int index = 0;
    const SANE_Option_Descriptor* descriptor = nullptr;
    for (index = 1; index <= max_sane_options; ++index) {
        descriptor = sane_get_option_descriptor(handle, index);
        if (!descriptor) break;
        if (descriptor->name &&
            sane_text_equals(descriptor->name, "resolution"))
            break;
    }
    if (index > max_sane_options) descriptor = nullptr;
    if (!descriptor) throw ScannerError("Scanner does not support resolution option");
    if (!(descriptor->cap & SANE_CAP_SOFT_SELECT) || !(descriptor->cap & SANE_CAP_SOFT_DETECT) ||
        (descriptor->cap & SANE_CAP_INACTIVE) || descriptor->size != static_cast<SANE_Int>(sizeof(SANE_Word)) ||
        (descriptor->type != SANE_TYPE_INT && descriptor->type != SANE_TYPE_FIXED))
        throw ScannerError("Scanner resolution option is unavailable or incompatible");
    SANE_Word value = descriptor->type == SANE_TYPE_FIXED
        ? static_cast<SANE_Word>(sane_fixed_resolution_word(dpi))
        : static_cast<SANE_Word>(std::lround(dpi));
    SANE_Int info = 0;
    const auto status = sane_control_option(handle, index, SANE_ACTION_SET_VALUE, &value, &info);
    if (status != SANE_STATUS_GOOD)
        throw ScannerError(std::string("Cannot set scanner resolution: ") + sane_strstatus(status));
}


double sane_numeric_value(SANE_Word value, SANE_Value_Type type) {
    return type == SANE_TYPE_FIXED ? SANE_UNFIX(value) : static_cast<double>(value);
}

std::optional<double> read_numeric_option(SANE_Handle handle, const char* name) {
    for (SANE_Int index = 1; index <= max_sane_options; ++index) {
        const auto* descriptor = sane_get_option_descriptor(handle, index);
        if (!descriptor) return std::nullopt;
        if (!descriptor->name ||
            !sane_text_equals(descriptor->name, name))
            continue;
        if ((descriptor->cap & SANE_CAP_INACTIVE) ||
            !(descriptor->cap & SANE_CAP_SOFT_DETECT) ||
            descriptor->size != static_cast<SANE_Int>(sizeof(SANE_Word)) ||
            (descriptor->type != SANE_TYPE_INT && descriptor->type != SANE_TYPE_FIXED))
            return std::nullopt;
        SANE_Word value = 0;
        SANE_Int info = 0;
        const auto status = sane_control_option(handle, index, SANE_ACTION_GET_VALUE, &value, &info);
        if (status != SANE_STATUS_GOOD) return std::nullopt;
        const double dpi = sane_numeric_value(value, descriptor->type);
        if (!std::isfinite(dpi) || dpi <= 0.0 || dpi > 100000.0) return std::nullopt;
        return dpi;
    }
    return std::nullopt;
}

std::pair<std::optional<double>, std::optional<double>> read_scan_dpi(SANE_Handle handle) {
    const auto x = read_numeric_option(handle, "x-resolution");
    const auto y = read_numeric_option(handle, "y-resolution");
    const auto common = (x || y) ? std::optional<double>{}
                                 : read_numeric_option(handle, "resolution");
    return resolve_scan_dpi(x, y, common);
}

void collect_string_values(SANE_Handle handle, const char* option_name,
                           std::vector<std::string>& values) {
    for (SANE_Int index = 1; index <= max_sane_options; ++index) {
        const auto* descriptor = sane_get_option_descriptor(handle, index);
        if (!descriptor) break;
        if (!descriptor->name ||
            !sane_text_equals(descriptor->name, option_name))
            continue;
        if ((descriptor->cap & SANE_CAP_INACTIVE) ||
            !(descriptor->cap & SANE_CAP_SOFT_DETECT) ||
            descriptor->type != SANE_TYPE_STRING ||
            descriptor->constraint_type != SANE_CONSTRAINT_STRING_LIST ||
            !descriptor->constraint.string_list)
            return;
        std::size_t inspected = 0;
        for (const SANE_Char* const* item = descriptor->constraint.string_list;
             inspected < max_capability_entries && values.size() < 256; ++item, ++inspected) {
            if (!*item) break;
            const auto* text = reinterpret_cast<const char*>(*item);
            std::size_t length = 0;
            while (length < max_capability_string_length && text[length] != '\0') ++length;
            if (length > 0 && length < max_capability_string_length)
                values.emplace_back(text, length);
        }
        return;
    }
}

void collect_resolution_values(SANE_Handle handle, ScannerCapabilities& result) {
    for (SANE_Int index = 1; index <= max_sane_options; ++index) {
        const auto* descriptor = sane_get_option_descriptor(handle, index);
        if (!descriptor) break;
        if (!descriptor->name ||
            !sane_text_equals(descriptor->name, "resolution"))
            continue;
        if ((descriptor->cap & SANE_CAP_INACTIVE) ||
            !(descriptor->cap & SANE_CAP_SOFT_DETECT) ||
            (descriptor->type != SANE_TYPE_INT && descriptor->type != SANE_TYPE_FIXED))
            return;

        if (descriptor->constraint_type == SANE_CONSTRAINT_RANGE) {
            if (!descriptor->constraint.range) return;
            const auto* range = descriptor->constraint.range;
            const double minimum = sane_numeric_value(range->min, descriptor->type);
            const double maximum = sane_numeric_value(range->max, descriptor->type);
            if (std::isfinite(minimum) && std::isfinite(maximum) &&
                minimum > 0.0 && maximum >= minimum && maximum <= 100000.0) {
                result.min_resolution_dpi = minimum;
                result.max_resolution_dpi = maximum;
            }
        } else if (descriptor->constraint_type == SANE_CONSTRAINT_WORD_LIST) {
            if (!descriptor->constraint.word_list || descriptor->constraint.word_list[0] <= 0)
                return;
            const auto count = std::min(descriptor->constraint.word_list[0], max_capability_entries);
            for (SANE_Word i = 1; i <= count; ++i) {
                const double value = sane_numeric_value(
                    descriptor->constraint.word_list[i], descriptor->type);
                if (std::isfinite(value) && value > 0.0 && value <= 100000.0)
                    result.discrete_resolutions_dpi.push_back(value);
            }
            auto& values = result.discrete_resolutions_dpi;
            std::sort(values.begin(), values.end());
            values.erase(std::unique(values.begin(), values.end()), values.end());
        }
        return;
    }
}

std::optional<std::string> bounded_sane_string(const SANE_Char* value, std::size_t limit) {
    if (!value) return std::nullopt;
    std::size_t length = 0;
    while (length < limit && value[length] != 0) ++length;
    if (length == limit) return std::nullopt;
    return std::string(reinterpret_cast<const char*>(value), length);
}

std::string safe_string(const SANE_Char* value) {
    const auto text = bounded_sane_string(value, max_device_string_length);
    return text.value_or(std::string{});
}
} // namespace

std::int32_t sane_fixed_resolution_word(double dpi) {
    constexpr double scale = 65536.0;
    constexpr double max_dpi =
        static_cast<double>(std::numeric_limits<std::int32_t>::max()) / scale;
    if (!std::isfinite(dpi) || dpi <= 0.0 || dpi > max_dpi)
        throw ScannerError("Fixed-point scan resolution is outside the signed 16.16 range");
    const auto scaled = std::llround(dpi * scale);
    if (scaled <= 0 || scaled > std::numeric_limits<std::int32_t>::max())
        throw ScannerError("Fixed-point scan resolution cannot be represented");
    return static_cast<std::int32_t>(scaled);
}

std::pair<std::optional<double>, std::optional<double>> resolve_scan_dpi(
    std::optional<double> x_resolution, std::optional<double> y_resolution,
    std::optional<double> common_resolution) {
    if (x_resolution || y_resolution) return {x_resolution, y_resolution};
    return {common_resolution, common_resolution};
}

ScanFrameGeometry resolve_scan_frame_geometry(
    std::int64_t pixels_per_line, std::int64_t lines,
    std::int64_t bytes_per_line, std::size_t channels) {
    constexpr std::size_t max_frame_bytes = 1024ULL * 1024ULL * 1024ULL;
    if (pixels_per_line <= 0 || lines <= 0 || bytes_per_line <= 0 ||
        (channels != 1 && channels != 3) ||
        static_cast<std::uint64_t>(pixels_per_line) > std::numeric_limits<std::uint32_t>::max() ||
        static_cast<std::uint64_t>(lines) > std::numeric_limits<std::uint32_t>::max() ||
        static_cast<std::uint64_t>(pixels_per_line) > std::numeric_limits<std::size_t>::max() ||
        static_cast<std::uint64_t>(lines) > std::numeric_limits<std::size_t>::max() ||
        static_cast<std::uint64_t>(bytes_per_line) > std::numeric_limits<std::size_t>::max()) {
        throw ScannerError("Scanner returned invalid frame dimensions or channel count");
    }
    const auto width = static_cast<std::size_t>(pixels_per_line);
    const auto height = static_cast<std::size_t>(lines);
    if (width > std::numeric_limits<std::size_t>::max() / channels)
        throw ScannerError("Scanner row size overflows addressable memory");
    const auto row_bytes = width * channels;
    const auto stride = static_cast<std::size_t>(bytes_per_line);
    if (stride < row_bytes || stride == 0 || height > max_frame_bytes / stride)
        throw ScannerError("Scanner frame exceeds the 1 GiB safety limit or has invalid stride");
    return ScanFrameGeometry{
        static_cast<std::uint32_t>(pixels_per_line),
        static_cast<std::uint32_t>(lines),
        row_bytes,
        stride,
        stride * height,
    };
}

void require_valid_scanner_device_id(const std::string& device_id) {
    if (device_id.empty() || device_id.find('\0') != std::string::npos)
        throw ScannerError("Scanner device id is empty or contains an embedded NUL");
}

void require_valid_scanner_option_value(const std::string& value, std::size_t buffer_size) {
    if (value.empty() || value.find('\0') != std::string::npos ||
        buffer_size == 0 || value.size() >= buffer_size)
        throw ScannerError("Scanner string option is empty, contains an embedded NUL, or exceeds its buffer");
}

void require_single_scan_frame(bool last_frame) {
    if (!last_frame)
        throw ScannerError("Scanner produced a multi-frame sequence; scan_one supports one complete frame only");
}

std::vector<ScannerDevice> SaneScannerBackend::list_devices() {
    std::lock_guard<std::mutex> lock(sane_mutex());
    SaneSession session;
    const SANE_Device** devices = nullptr;
    const auto status = sane_get_devices(&devices, SANE_FALSE);
    if (status != SANE_STATUS_GOOD)
        throw ScannerError(std::string("SANE device discovery failed: ") + sane_strstatus(status));

    std::vector<ScannerDevice> result;
    if (!devices) return result;
    auto current = devices;
    for (; *current != nullptr && result.size() < max_capability_entries; ++current) {
        result.push_back(ScannerDevice{
            safe_string((*current)->name), safe_string((*current)->vendor),
            safe_string((*current)->model), safe_string((*current)->type)
        });
    }
    // Do not report a silently truncated device inventory as complete.
    // The extra sentinel check is bounded: at most one entry beyond the cap.
    if (result.size() == max_capability_entries && *current != nullptr)
        throw ScannerError("SANE device inventory exceeds the 4096-device safety limit");
    return result;
}

ScannerCapabilities SaneScannerBackend::get_capabilities(const std::string& device_id) {
    require_valid_scanner_device_id(device_id);
    std::lock_guard<std::mutex> lock(sane_mutex());
    SaneSession session;
    SaneHandle device(device_id);
    ScannerCapabilities result;
    collect_string_values(device.get(), "mode", result.modes);
    collect_string_values(device.get(), "source", result.sources);
    collect_resolution_values(device.get(), result);
    return result;
}

ScannerOptionInventory SaneScannerBackend::inspect_options(const std::string& device_id) {
    require_valid_scanner_device_id(device_id);
    std::lock_guard<std::mutex> lock(sane_mutex());
    SaneSession session;
    SaneHandle device(device_id);

    ScannerOptionInventory inventory;
    inventory.options.reserve(64);
    std::size_t inventory_constraint_entries = 0;
    std::size_t inventory_string_bytes = 0;
    for (SANE_Int index = 1; index <= max_sane_options; ++index) {
        const auto* descriptor = sane_get_option_descriptor(device.get(), index);
        if (!descriptor) {
            inventory.complete = true;
            return inventory;
        }

        ScannerOptionDescriptor item;
        item.index = index;
        item.raw_type = static_cast<std::int32_t>(descriptor->type);
        item.raw_unit = static_cast<std::int32_t>(descriptor->unit);
        item.raw_constraint_type = static_cast<std::int32_t>(descriptor->constraint_type);
        item.active = (descriptor->cap & SANE_CAP_INACTIVE) == 0;
        item.soft_detect = (descriptor->cap & SANE_CAP_SOFT_DETECT) != 0;
        item.soft_select = (descriptor->cap & SANE_CAP_SOFT_SELECT) != 0;
        const auto option_name = bounded_sane_string(descriptor->name, max_capability_string_length);
        if (!option_name || option_name->empty() || descriptor->size < 0 ||
            descriptor->size > static_cast<SANE_Int>(max_capability_string_length * 16)) {
            item.read_status = ScannerOptionReadStatus::malformed;
            inventory.options.push_back(std::move(item));
            continue;
        }
        item.name = *option_name;

        // Preserve bounded constraints without interpreting vendor-specific names.
        if (descriptor->constraint_type == SANE_CONSTRAINT_RANGE) {
            if (!descriptor->constraint.range ||
                (descriptor->type != SANE_TYPE_INT && descriptor->type != SANE_TYPE_FIXED)) {
                item.read_status = ScannerOptionReadStatus::malformed;
            } else {
                const auto* range = descriptor->constraint.range;
                const double minimum = sane_numeric_value(range->min, descriptor->type);
                const double maximum = sane_numeric_value(range->max, descriptor->type);
                const double quant = sane_numeric_value(range->quant, descriptor->type);
                if (std::isfinite(minimum) && std::isfinite(maximum) &&
                    std::isfinite(quant) && maximum >= minimum && quant >= 0.0) {
                    item.range_min = minimum;
                    item.range_max = maximum;
                    item.range_quantization = quant;
                } else {
                    item.read_status = ScannerOptionReadStatus::malformed;
                }
            }
        } else if (descriptor->constraint_type == SANE_CONSTRAINT_WORD_LIST) {
            if (!descriptor->constraint.word_list ||
                (descriptor->type != SANE_TYPE_INT && descriptor->type != SANE_TYPE_FIXED)) {
                item.read_status = ScannerOptionReadStatus::malformed;
            } else {
                const SANE_Word count = descriptor->constraint.word_list[0];
                if (count < 0) {
                    item.read_status = ScannerOptionReadStatus::malformed;
                } else {
                    const auto remaining = max_inventory_constraint_entries -
                        inventory_constraint_entries;
                    const auto bounded = std::min(
                        static_cast<std::size_t>(count),
                        std::min(static_cast<std::size_t>(max_capability_entries), remaining));
                    for (std::size_t i = 1; i <= bounded; ++i) {
                        const double value = sane_numeric_value(
                            descriptor->constraint.word_list[i], descriptor->type);
                        if (std::isfinite(value)) item.numeric_values.push_back(value);
                        else item.read_status = ScannerOptionReadStatus::malformed;
                        ++inventory_constraint_entries;
                    }
                    if (static_cast<std::size_t>(count) > bounded)
                        item.read_status = ScannerOptionReadStatus::truncated;
                }
            }
        } else if (descriptor->constraint_type == SANE_CONSTRAINT_STRING_LIST) {
            if (!descriptor->constraint.string_list || descriptor->type != SANE_TYPE_STRING) {
                item.read_status = ScannerOptionReadStatus::malformed;
            } else {
                bool terminated = false;
                for (std::size_t i = 0;
                     i < max_capability_entries && item.string_values.size() < 256 &&
                     inventory_constraint_entries < max_inventory_constraint_entries &&
                     inventory_string_bytes < max_inventory_string_bytes; ++i) {
                    const auto* value = descriptor->constraint.string_list[i];
                    if (!value) {
                        terminated = true;
                        break;
                    }
                    ++inventory_constraint_entries;
                    const auto text = bounded_sane_string(value, max_capability_string_length);
                    if (!text) {
                        item.read_status = ScannerOptionReadStatus::malformed;
                        continue;
                    }
                    if (text->size() > max_inventory_string_bytes - inventory_string_bytes) {
                        item.read_status = ScannerOptionReadStatus::truncated;
                        break;
                    }
                    inventory_string_bytes += text->size();
                    item.string_values.push_back(*text);
                }
                if (!terminated && item.read_status != ScannerOptionReadStatus::malformed)
                    item.read_status = ScannerOptionReadStatus::truncated;
            }
        }

        if (item.read_status != ScannerOptionReadStatus::malformed &&
            item.read_status != ScannerOptionReadStatus::truncated) {
            if (!item.active || !item.soft_detect) {
                item.read_status = ScannerOptionReadStatus::not_readable;
            } else if (descriptor->type == SANE_TYPE_BUTTON || descriptor->type == SANE_TYPE_GROUP) {
                item.read_status = ScannerOptionReadStatus::not_readable;
            } else {
                std::size_t value_size = 0;
                if (descriptor->type == SANE_TYPE_BOOL || descriptor->type == SANE_TYPE_INT ||
                    descriptor->type == SANE_TYPE_FIXED) {
                    value_size = sizeof(SANE_Word);
                    if (descriptor->size != static_cast<SANE_Int>(value_size))
                        item.read_status = ScannerOptionReadStatus::malformed;
                } else if (descriptor->type == SANE_TYPE_STRING) {
                    value_size = static_cast<std::size_t>(descriptor->size);
                    if (value_size == 0 || value_size > max_capability_string_length)
                        item.read_status = ScannerOptionReadStatus::malformed;
                } else {
                    item.read_status = ScannerOptionReadStatus::not_readable;
                }

                if (value_size > 0 && item.read_status != ScannerOptionReadStatus::malformed) {
                    std::vector<SANE_Byte> value(value_size, 0);
                    SANE_Int info = 0;
                    const auto status = sane_control_option(
                        device.get(), index, SANE_ACTION_GET_VALUE, value.data(), &info);
                    item.read_status = status == SANE_STATUS_GOOD
                        ? ScannerOptionReadStatus::readable
                        : ScannerOptionReadStatus::read_error;
                }
            }
        }
        inventory.options.push_back(std::move(item));
    }

    // One sentinel lookup distinguishes a complete inventory from a bounded prefix.
    inventory.complete = sane_get_option_descriptor(device.get(), max_sane_options + 1) == nullptr;
    return inventory;
}

ImagePage SaneScannerBackend::scan_one(const std::string& device_id, const ScanOptions& options) {
    require_valid_scanner_device_id(device_id);
    std::lock_guard<std::mutex> lock(sane_mutex());
    SaneSession session;
    SaneHandle device(device_id);

    // Mode and source changes may reload SANE option descriptors or reset
    // resolution to a device default. Apply them first, then set the requested
    // resolution against the final option state.
    if (options.mode) set_string_option(device.get(), "mode", *options.mode);
    if (options.source) set_string_option(device.get(), "source", *options.source);
    if (options.resolution_dpi) set_resolution_option(device.get(), *options.resolution_dpi);

    // Read the device-selected DPI after applying options; never infer it from a request.
    const auto [dpi_x, dpi_y] = read_scan_dpi(device.get());

    auto status = sane_start(device.get());
    if (status != SANE_STATUS_GOOD)
        throw ScannerError(std::string("Cannot start scan: ") + sane_strstatus(status));
    SaneScanGuard scan_guard(device.get());

    SANE_Parameters params{};
    status = sane_get_parameters(device.get(), &params);
    if (status != SANE_STATUS_GOOD)
        throw ScannerError(std::string("Cannot read scan parameters: ") + sane_strstatus(status));

    // scan_one() promises one complete image. SANE may expose a
    // multi-frame sequence (for example separate color planes); returning
    // only its first frame would silently corrupt the acquired page.
    require_single_scan_frame(params.last_frame != SANE_FALSE);

    PixelFormat format;
    std::size_t channels = 0;
    if (params.format == SANE_FRAME_GRAY && params.depth == 8) {
        format = PixelFormat::Gray8;
        channels = 1;
    } else if (params.format == SANE_FRAME_RGB && params.depth == 8) {
        format = PixelFormat::RGB8;
        channels = 3;
    } else {
        throw ScannerError("Scanner output must be 8-bit grayscale or 8-bit RGB");
    }

    const auto geometry = resolve_scan_frame_geometry(
        params.pixels_per_line, params.lines, params.bytes_per_line, channels);

    PixelBuffer pixels;
    pixels.width = geometry.width;
    pixels.height = geometry.height;
    pixels.stride = geometry.stride;
    pixels.format = format;
    pixels.bytes.reserve(geometry.total_bytes);

    std::array<SANE_Byte, 64 * 1024> chunk{};
    for (;;) {
        SANE_Int received = 0;
        status = sane_read(device.get(), chunk.data(), static_cast<SANE_Int>(chunk.size()), &received);
        if (received < 0 || static_cast<std::size_t>(received) > chunk.size()) {
            throw ScannerError("Scanner returned an invalid read length");
        }
        if (received > 0) {
            if (static_cast<std::size_t>(received) > geometry.total_bytes - pixels.bytes.size()) {
                throw ScannerError("Scanner returned more image data than declared");
            }
            pixels.bytes.insert(pixels.bytes.end(), chunk.begin(), chunk.begin() + received);
        }
        if (status == SANE_STATUS_EOF) break;
        if (status != SANE_STATUS_GOOD) {
            throw ScannerError(std::string("Scanner read failed: ") + sane_strstatus(status));
        }
        if (received == 0) {
            throw ScannerError("Scanner returned no data before end-of-frame");
        }
    }

    scan_guard.complete();
    if (pixels.bytes.size() != geometry.total_bytes) {
        throw ScannerError("Scanner returned an incomplete image frame");
    }
    if (!pixels.valid()) throw ScannerError("Scanner produced an invalid pixel buffer");
    return ImagePage{std::move(pixels), dpi_x, dpi_y};
}

} // namespace emwat
