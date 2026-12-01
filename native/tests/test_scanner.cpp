#include "emwat/scanner.hpp"

#include <cmath>
#include <cstdint>
#include <limits>
#include <stdexcept>
#include <utility>

#ifdef NDEBUG
#undef NDEBUG
#endif
#include <cassert>

using namespace emwat;

class FakeScannerBackend final : public ScannerBackend {
public:
    std::vector<ScannerDevice> devices;
    bool fail{};

    ScannerCapabilities get_capabilities(const std::string&) override {
        if (fail) throw ScannerError("simulated capability failure");
        ScannerCapabilities result;
        result.modes = {"Color", "Gray"};
        result.sources = {"Flatbed"};
        result.min_resolution_dpi = 75.0;
        result.max_resolution_dpi = 600.0;
        result.discrete_resolutions_dpi = {75.0, 150.0, 300.0, 600.0};
        return result;
    }

    ImagePage scan_one(const std::string&, const ScanOptions& = {}) override {
        if (fail) throw ScannerError("simulated scan failure");
        PixelBuffer pixels{1, 1, 1, PixelFormat::Gray8, {42}};
        return ImagePage{std::move(pixels), 300.0, 300.0};
    }

    std::vector<ScannerDevice> list_devices() override {
        if (fail) throw ScannerError("simulated discovery failure");
        return devices;
    }
};

int main() {

    // Device IDs pass through a C-string API and must not be silently truncated.
    require_valid_scanner_device_id("test:scanner0");
    bool invalid_device_id_rejected = false;
    try { require_valid_scanner_device_id(""); }
    catch (const ScannerError&) { invalid_device_id_rejected = true; }
    assert(invalid_device_id_rejected);
    invalid_device_id_rejected = false;
    try { require_valid_scanner_device_id(std::string("scanner\0other", 13)); }
    catch (const ScannerError&) { invalid_device_id_rejected = true; }
    assert(invalid_device_id_rejected);

    // SANE string options must fit including the terminating NUL and may not
    // contain an embedded NUL that would silently truncate the selected value.
    require_valid_scanner_option_value("Color", 6);
    bool invalid_string_option_rejected = false;
    try { require_valid_scanner_option_value("", 8); }
    catch (const ScannerError&) { invalid_string_option_rejected = true; }
    assert(invalid_string_option_rejected);
    invalid_string_option_rejected = false;
    try { require_valid_scanner_option_value("Color", 5); }
    catch (const ScannerError&) { invalid_string_option_rejected = true; }
    assert(invalid_string_option_rejected);
    invalid_string_option_rejected = false;
    try { require_valid_scanner_option_value(std::string("Col\0or", 6), 16); }
    catch (const ScannerError&) { invalid_string_option_rejected = true; }
    assert(invalid_string_option_rejected);
    invalid_string_option_rejected = false;
    try { require_valid_scanner_option_value("Color", 0); }
    catch (const ScannerError&) { invalid_string_option_rejected = true; }
    assert(invalid_string_option_rejected);

    // Checked SANE signed 16.16 conversion: normal, maximum and invalid inputs.
    assert(sane_fixed_resolution_word(300.0) == 19660800);
    constexpr double max_fixed_dpi =
        static_cast<double>(std::numeric_limits<std::int32_t>::max()) / 65536.0;
    assert(sane_fixed_resolution_word(max_fixed_dpi) ==
           std::numeric_limits<std::int32_t>::max());
    bool invalid_fixed_rejected = false;
    try { (void)sane_fixed_resolution_word(0.0); }
    catch (const ScannerError&) { invalid_fixed_rejected = true; }
    assert(invalid_fixed_rejected);
    invalid_fixed_rejected = false;
    try { (void)sane_fixed_resolution_word(std::numeric_limits<double>::infinity()); }
    catch (const ScannerError&) { invalid_fixed_rejected = true; }
    assert(invalid_fixed_rejected);
    invalid_fixed_rejected = false;
    try { (void)sane_fixed_resolution_word(std::numeric_limits<double>::quiet_NaN()); }
    catch (const ScannerError&) { invalid_fixed_rejected = true; }
    assert(invalid_fixed_rejected);
    invalid_fixed_rejected = false;
    try {
        (void)sane_fixed_resolution_word(
            std::nextafter(max_fixed_dpi, std::numeric_limits<double>::infinity()));
    } catch (const ScannerError&) { invalid_fixed_rejected = true; }
    assert(invalid_fixed_rejected);
    invalid_fixed_rejected = false;
    try { (void)sane_fixed_resolution_word(1.0e-8); }
    catch (const ScannerError&) { invalid_fixed_rejected = true; }
    assert(invalid_fixed_rejected);
    invalid_fixed_rejected = false;
    try { (void)sane_fixed_resolution_word(32768.0); }
    catch (const ScannerError&) { invalid_fixed_rejected = true; }
    assert(invalid_fixed_rejected);

    // Axis-specific DPI readback must never be copied to an unreported axis.
    {
        const auto [x, y] = resolve_scan_dpi(300.0, 600.0, 150.0);
        assert(x == 300.0 && y == 600.0);
        const auto [x_only, y_unknown] = resolve_scan_dpi(300.0, std::nullopt, std::nullopt);
        assert(x_only == 300.0 && !y_unknown);
        const auto [x_unknown, y_only] = resolve_scan_dpi(std::nullopt, 600.0, std::nullopt);
        assert(!x_unknown && y_only == 600.0);
        const auto [common_x, common_y] = resolve_scan_dpi(std::nullopt, std::nullopt, 300.0);
        assert(common_x == 300.0 && common_y == 300.0);
        const auto [unknown_x, unknown_y] =
            resolve_scan_dpi(std::nullopt, std::nullopt, std::nullopt);
        assert(!unknown_x && !unknown_y);
    }

    // Frame geometry validation is hardware-independent and precedes allocation.
    {
        const auto gray = resolve_scan_frame_geometry(100, 20, 100, 1);
        assert(gray.width == 100 && gray.height == 20);
        assert(gray.row_bytes == 100 && gray.stride == 100 && gray.total_bytes == 2000);
        const auto padded_rgb = resolve_scan_frame_geometry(10, 5, 32, 3);
        assert(padded_rgb.width == 10 && padded_rgb.height == 5);
        assert(padded_rgb.row_bytes == 30 && padded_rgb.stride == 32);
        assert(padded_rgb.total_bytes == 160);

        const auto rejects_geometry = [](std::int64_t width, std::int64_t height,
                                         std::int64_t stride, std::size_t channels) {
            try { (void)resolve_scan_frame_geometry(width, height, stride, channels); }
            catch (const ScannerError&) { return true; }
            return false;
        };
        assert(rejects_geometry(0, 1, 1, 1));
        assert(rejects_geometry(1, 0, 1, 1));
        assert(rejects_geometry(1, 1, 0, 1));
        assert(rejects_geometry(-1, 1, 1, 1));
        assert(rejects_geometry(1, 1, 1, 2));
        assert(rejects_geometry(10, 1, 29, 3));
        assert(rejects_geometry(std::numeric_limits<std::int64_t>::max(), 1,
                                std::numeric_limits<std::int64_t>::max(), 3));
        assert(rejects_geometry(1, std::numeric_limits<std::int64_t>::max(), 1, 1));
        assert(rejects_geometry(1, 1, 1024LL * 1024LL * 1024LL + 1, 1));
        assert(rejects_geometry(1, 60000, 20000, 1));
        assert(rejects_geometry(
            static_cast<std::int64_t>(std::numeric_limits<std::uint32_t>::max()) + 1,
            1, 1, 1));
    }

    // The SANE adapter's multi-frame rejection is a pure, hardware-independent contract.
    require_single_scan_frame(true);
    bool multi_frame_rejected = false;
    try { require_single_scan_frame(false); }
    catch (const ScannerError&) { multi_frame_rejected = true; }
    assert(multi_frame_rejected);

    FakeScannerBackend backend;
    backend.devices.push_back({"test:scanner0", "Example", "Virtual Scanner", "flatbed"});
    const auto devices = backend.list_devices();
    assert(devices.size() == 1);
    assert(devices[0].id == "test:scanner0");
    assert(devices[0].vendor == "Example");
    assert(devices[0].model == "Virtual Scanner");
    assert(devices[0].type == "flatbed");

    backend.devices.clear();
    assert(backend.list_devices().empty());

    const auto capabilities = backend.get_capabilities("test:scanner0");
    assert(capabilities.modes.size() == 2);
    assert(capabilities.modes[0] == "Color");
    assert(capabilities.sources.size() == 1);
    assert(capabilities.min_resolution_dpi == 75.0);
    assert(capabilities.max_resolution_dpi == 600.0);
    assert(capabilities.discrete_resolutions_dpi.size() == 4);

    const auto scanned = backend.scan_one("test:scanner0");
    assert(scanned.pixels.valid());
    assert(scanned.pixels.bytes[0] == 42);
    assert(scanned.dpi_x == 300.0);
    assert(scanned.dpi_y == 300.0);

    backend.fail = true;
    bool threw = false;
    try { (void)backend.list_devices(); }
    catch (const ScannerError&) { threw = true; }
    assert(threw);
    threw = false;
    try { (void)backend.get_capabilities("test:scanner0"); }
    catch (const ScannerError&) { threw = true; }
    assert(threw);
    threw = false;
    try { (void)backend.scan_one("test:scanner0"); }
    catch (const ScannerError&) { threw = true; }
    assert(threw);
    return 0;
}
