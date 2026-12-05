# EMWAT Linux service

The canonical per-user systemd unit is `emwat-linux-bridge.service`. The installer also creates `emwat.service` as a compatibility symlink to that same unit; these names must never start separate bridge processes. The unit is enabled for the logged-in desktop user's `default.target`, not as a root/system daemon and not through lingering.

The offline installer installs the unit, an example environment file, and a desktop-login helper. It preserves an existing `~/.config/emwat-linux/bridge.env`. The helper imports the active display and DBus session environment before asking the user systemd manager to start the service. If installation runs without an active user bus, it leaves the unit installed/enabled and prints the command to start it after desktop login.

Operational lifecycle, upgrade, removal, compatibility alias, diagnostics, and port-1984 recovery procedures are documented in [EMWAT systemd service operations](../docs/EMWAT-SYSTEMD-SERVICE-OPERATIONS.md).

LibreOffice Writer is a prerequisite supplied by Ubuntu and is deliberately not included in the offline bundle. The bundle includes the matching distro `python3-uno` binding and the EMWAT runtime dependency closure. CUPS/SANE utilities provide base printer/scanner infrastructure; actual device support still depends on the model, driver and firmware. See [the offline bundle guide](../docs/UBUNTU-26.04-OFFLINE-BUNDLE.md).
