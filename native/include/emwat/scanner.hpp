#pragma once

#include "emwat/image_document.hpp"

#include <cstdint>
#include <cstddef>
#include <optional>
#include <stdexcept>
#include <string>
#include <vector>
#include <utility>

namespace emwat {

struct ScannerDevice {
    std::string id;
    std::string vendor;
    std::string model;
    std::string type;
};

class ScannerError : public std::runtime_error {
public:
    using std::runtime_error::runtime_error;
};

// Device discovery is independent of image decoding and editor state.
struct ScannerCapabilities {
    std::vector<std::string> modes;
    std::vector<std::string> sources;
    std::optional<double> min_resolution_dpi;
    std::optional<double> max_resolution_dpi;
    std::vector<double> discrete_resolutions_dpi;
};

struct ScanOptions {
    std::optional<double> resolution_dpi;
    std::optional<std::string> mode;
    std::optional<std::string> source;
};

enum class ScannerOptionReadStatus {
    not_readable,
    readable,
    read_error,
    malformed,
    truncated,
};

// Raw SANE metadata is retained; no vendor option name is promoted to a
// normalized ADF/duplex feature by this inventory.
struct ScannerOptionDescriptor {
    std::int32_t index{};
    std::string name;
    std::int32_t raw_type{};
    std::int32_t raw_unit{};
    std::int32_t raw_constraint_type{};
    bool active{};
    bool soft_detect{};
    bool soft_select{};
    ScannerOptionReadStatus read_status{ScannerOptionReadStatus::not_readable};
    std::optional<double> range_min;
    std::optional<double> range_max;
    std::optional<double> range_quantization;
    std::vector<double> numeric_values;
    std::vector<std::string> string_values;
};

struct ScannerOptionInventory {
    std::vector<ScannerOptionDescriptor> options;
    bool complete{};
};

class ScannerBackend {
public:
    virtual ~ScannerBackend() = default;
    [[nodiscard]] virtual std::vector<ScannerDevice> list_devices() = 0;
    [[nodiscard]] virtual ScannerCapabilities get_capabilities(const std::string& device_id) = 0;
    // Captures one 8-bit grayscale or RGB frame using the device's current defaults.
    [[nodiscard]] virtual ImagePage scan_one(const std::string& device_id,
                                             const ScanOptions& options = {}) = 0;
};

// Keep independently reported axis DPI values independent; use the common option only
// when neither axis-specific value is available.
[[nodiscard]] std::pair<std::optional<double>, std::optional<double>> resolve_scan_dpi(
    std::optional<double> x_resolution, std::optional<double> y_resolution,
    std::optional<double> common_resolution);

// Validated, bounded geometry for one 8-bit grayscale or RGB SANE frame.
struct ScanFrameGeometry {
    std::uint32_t width{};
    std::uint32_t height{};
    std::size_t row_bytes{};
    std::size_t stride{};
    std::size_t total_bytes{};
};

// Reject invalid dimensions, unsupported channel counts, undersized strides and frames
// larger than the scanner adapter's 1 GiB bound before allocating image memory.
[[nodiscard]] ScanFrameGeometry resolve_scan_frame_geometry(
    std::int64_t pixels_per_line, std::int64_t lines,
    std::int64_t bytes_per_line, std::size_t channels);

// Shared single-frame contract used by the SANE adapter and hardware-independent tests.
// Throws ScannerError when a device reports that additional frames follow.
void require_single_scan_frame(bool last_frame);

// Reject empty or embedded-NUL device IDs before passing them through SANE's C-string API.
void require_valid_scanner_device_id(const std::string& device_id);

// Validate a string option before copying it into a SANE option buffer.
// Reject empty values, embedded NULs, and values that cannot fit with a terminator.
void require_valid_scanner_option_value(const std::string& value, std::size_t buffer_size);

// Convert a DPI value to signed SANE 16.16 fixed-point without overflow.
// Throws ScannerError for non-finite, non-positive, or out-of-range values.
std::int32_t sane_fixed_resolution_word(double dpi);

// SANE-backed discovery. Each call owns a complete SANE init/exit lifetime.
class SaneScannerBackend final : public ScannerBackend {
public:
    [[nodiscard]] std::vector<ScannerDevice> list_devices() override;
    [[nodiscard]] ScannerCapabilities get_capabilities(const std::string& device_id) override;
    // Read-only, bounded raw descriptor inventory. complete=false means the
    // option-count limit was reached; callers must preserve unknown semantics.
    [[nodiscard]] ScannerOptionInventory inspect_options(const std::string& device_id);
    [[nodiscard]] ImagePage scan_one(const std::string& device_id,
                                     const ScanOptions& options = {}) override;
};

} // namespace emwat
