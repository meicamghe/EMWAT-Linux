# EMWAT systemd service operations

This is the operational reference for the packaged Ubuntu per-user bridge service. It describes the systemd user unit and its desktop-session helper; it is separate from the in-process Python `BridgeSupervisor` documented in [BRIDGE-SUPERVISOR-LIFECYCLE.md](BRIDGE-SUPERVISOR-LIFECYCLE.md).

## Components and ownership

- Canonical unit: `~/.config/systemd/user/emwat-linux-bridge.service`.
- Compatibility name: `~/.config/systemd/user/emwat.service`, a symlink to the canonical unit. It must not be copied as an independent unit or run as a second daemon.
- Per-user settings: `~/.config/emwat-linux/bridge.env`. Installation creates the example only when the file is absent; upgrades preserve user settings.
- Session helper: `~/.local/share/emwat-linux/bin/emwat-linux-session-start`.
- XDG autostart entry: `~/.config/autostart/emwat-linux-bridge.desktop`.
- The bridge runs as the logged-in desktop user, never as root. No lingering is enabled. The service is bound to loopback; do not expose port 1984 on a LAN interface.

## Install and activate

The supported path is the Ubuntu 26.04 offline bundle installer, run with sudo from the extracted bundle:

```sh
sudo ./install-offline-bundle.sh
```

When invoked from a desktop terminal, the installer configures the invoking user. If the user's DBus bus is available, it reloads and enables the canonical unit. If installation happens outside an active desktop session, log into the Ubuntu desktop and run as the normal user:

```sh
systemctl --user daemon-reload
systemctl --user enable --now emwat-linux-bridge.service
```

Do not run `systemctl --user` under root or with a root-owned HOME. Do not enable lingering to make this desktop integration appear as a system daemon.

## Inspect status (read-only)

Run from the logged-in desktop user's terminal:

```sh
systemctl --user is-enabled emwat-linux-bridge.service
systemctl --user is-active emwat-linux-bridge.service
systemctl --user --no-pager --full status emwat-linux-bridge.service
journalctl --user -u emwat-linux-bridge.service -b --no-pager
emwat-linux-doctor
ss -ltnp | grep ':1984'
```

A successful doctor check and a listening socket prove local runtime availability only. They do not prove that Almas recognizes the expected HTTP response contract or that real document editing is compatible.

## Start, stop and restart

```sh
systemctl --user start emwat-linux-bridge.service
systemctl --user stop emwat-linux-bridge.service
systemctl --user restart emwat-linux-bridge.service
```

Use the canonical name for all lifecycle operations. The compatibility alias refers to the same unit; do not start both names as separate processes.

### Stop/restart while a letter is open

The production bridge drains already accepted EditWordDocument requests before exiting. An open Writer letter therefore keeps the service in `deactivating` until the user completes the Save/Don't Save/Cancel flow and closes the document. The packaged GTK controller runs stop/restart operations away from the GTK main thread and does not impose a short client timeout on these drain operations. The management window should remain responsive and display the transitional state.

This wait is intentional data protection, not a hung service. Do not force-kill the EMWAT cgroup or unrelated LibreOffice processes to make the command return. If a document is genuinely stuck, inspect the lifecycle diagnostics and recovery snapshot first; any force-stop/recovery action must be an explicit operator decision.


## Port 1984 already in use

Before changing anything, identify the listener:

```sh
ss -ltnp | grep ':1984'
```

Do not kill an unknown process automatically. If the listener is an already-running EMWAT bridge, inspect its PID and service status first. The installer intentionally avoids starting a second bridge when port 1984 is occupied. A port listener by itself does not establish that it is the correct bridge instance.

## Desktop login and environment

The XDG autostart helper imports the current display/Wayland and DBus environment into the user systemd manager before startup. The bridge is a desktop-user service; it is not expected to run before login. If the service fails immediately after boot, log into the desktop first and inspect the journal and unit environment rather than enabling lingering or running the bridge as root.

## Upgrade and configuration preservation

Upgrade through the new application/offline package. The installer replaces the unit and session helper but preserves an existing `~/.config/emwat-linux/bridge.env`. Review new `bridge.env.example` changes manually; do not overwrite local settings blindly. After upgrade:

```sh
systemctl --user daemon-reload
systemctl --user restart emwat-linux-bridge.service
systemctl --user --no-pager --full status emwat-linux-bridge.service
```

## Remove the user service

Use the packaged user-service removal helper when available:

```sh
sh packaging/uninstall-user-service.sh
```

This removes the installed unit, compatibility symlink, session helper and autostart entry for the current user. It should not delete the user's `bridge.env` unless the user explicitly chooses to remove that configuration. Removing the application package and removing per-user configuration are separate actions.

## Acceptance boundary

CI can validate unit syntax, package contents, offline dependency installation, imports, and a loopback service smoke test in a container. A container does not provide a real graphical login session, a user's DBus activation path, actual Almas discovery, Writer GUI interactions, or physical printer/scanner hardware. Those require acceptance testing on the target Ubuntu desktop. Printer/scanner command availability is not proof of device-specific driver support or a complete management interface.


## Automatic private Word/Writer diagnostics

The current bridge writes a metadata-only JSON report whenever an EditWordDocument request successfully opens in Writer. Reports are stored under:

    ~/.local/share/emwat-linux/diagnostics/

Collection is enabled by default when EMWAT_DIAGNOSTICS is unset; set EMWAT_DIAGNOSTICS=0 in ~/.config/emwat-linux/bridge.env to disable it, then restart the user service. Reports are owner-only (directory 0700, files 0600) and retention is limited to the newest 20 files. They exclude document text, field values, request payloads, and image bytes.

See [LOCAL-DIAGNOSTICS.md](LOCAL-DIAGNOSTICS.md) for report contents, privacy boundaries, and commands to locate/copy the newest JSON file.

## Current user-reported boot readiness issue — 2026-12-15

The user confirmed that, after one full reboot/login, the unit could report `enabled` and `active`, while `/healthz` and `/?heartbeat` both returned success. However, the first Almas request did not reliably show the intended Writer document; restarting the EMWAT unit manually restored operation in that occurrence. This remains open under [Issue #24](https://github.com/meicamghe/EMWAT-Linux/issues/24). The successful HTTP probes prove bridge transport only, not UNO/Writer readiness.

The latest engineering candidates are:
- [PR #27](https://github.com/meicamghe/EMWAT-Linux/pull/27): compare the bridge process's inherited DISPLAY/Wayland/DBus/XAUTHORITY environment with the current graphical login, clear stale/unset values and restart only the EMWAT unit when needed.
- [PR #29](https://github.com/meicamghe/EMWAT-Linux/pull/29): owner-only, metadata-only LibreOffice lifecycle trace distinguishing process spawn, UNO connection, document load, close, export and cleanup.
- [PR #34](https://github.com/meicamghe/EMWAT-Linux/pull/34): detect a failed serving thread in the headless service and exit non-zero so systemd can apply `Restart=on-failure`.

These source/CI changes do not yet prove the root cause or replace two clean reboot/login tests followed by successful first real Almas requests. Do not enable lingering, run as root, or kill arbitrary LibreOffice processes as a workaround.

The old installer log also included `Local: 13: Syntax error: end of file unexpected (expecting "fi")`. The current session-helper extraction and CI syntax checks cover the refactored script, but the exact historical failing installation should be reproduced on a clean target before claiming that particular error's root cause is known.

See [consolidated user issue register](USER-ACCEPTANCE-AND-OPEN-ISSUES-2026-12-13.md), [Issue #24](https://github.com/meicamghe/EMWAT-Linux/issues/24), and [Issue #33](https://github.com/meicamghe/EMWAT-Linux/issues/33).
