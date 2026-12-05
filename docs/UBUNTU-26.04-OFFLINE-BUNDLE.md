# Ubuntu 26.04 amd64 offline bundle

Target: a clean Ubuntu 26.04 LTS amd64 installation with LibreOffice Writer already installed.

The bundle is intended to contain the EMWAT application and the dependency closure needed for its Linux desktop runtime, Writer UNO integration, and base printer/scanner services. LibreOffice Writer itself is deliberately excluded.

## Included by the application package dependency closure

- Python UNO bindings (python3-uno) for the installed LibreOffice.
- GTK 4 and PyGObject (gir1.2-gtk-4.0, python3-gi).
- CUPS client and print service packages.
- SANE runtime and command-line scanner tools.
- Python recovery support packages where recommended by the package.

The offline builder resolves the package closure inside a clean Ubuntu 26.04 amd64 container. It must not rely on packages preinstalled on the build runner. Installation uses the local APT repository and --no-download.

## Service lifecycle

The package installs `emwat-linux-bridge.service` for the invoking desktop user. `emwat.service` is a compatibility symlink to the same unit, not a second service. The bridge is a user process and is not run as root. If no user session bus is available during installation, log into the Ubuntu desktop and run:

```sh
systemctl --user daemon-reload
systemctl --user enable --now emwat-linux-bridge.service
```

See [EMWAT systemd service operations](EMWAT-SYSTEMD-SERVICE-OPERATIONS.md) for troubleshooting and recovery.

## Build and install

From a machine with Docker and network access:

    packaging/build-offline-bundle.sh 0.1.0 ./dist

Transfer the resulting archive to the target, disconnect it from the network, extract it, and run:

    tar -xzf emwat-linux-offline-ubuntu-26.04-amd64.tar.gz
    cd emwat-linux-offline-ubuntu-26.04-amd64
    sudo ./install-offline-bundle.sh

The installer validates Ubuntu release, architecture and checksums, then installs exclusively from the local bundle. LibreOffice Writer is not installed or upgraded by this bundle.

## Important capability boundaries

- CUPS/SANE packages provide base operating-system print and scan infrastructure; they do not guarantee that every vendor-specific device has a driver or firmware.
- Physical USB/network printer and scanner support must be checked against the actual device model and its Ubuntu driver/backend.
- The current scanner backend has an explicit simplex ADF batch path; duplex ADF is not implemented/accepted.
- The package includes the per-user systemd bridge unit, environment template, desktop-login helper, and service installation logic. Automated packaging checks validate their presence and the service process can be smoke-tested in a container; only a real logged-in Ubuntu desktop test can validate user-bus activation and Almas discovery. This does not prove Almas/Writer workflow parity or a complete physical-device management UI.
- Do not treat successful offline package installation as proof of physical device support or production readiness.

## Verified printer/scanner tooling boundary — 2026-12-05

The latest verified archive contains `system-config-printer`, `simple-scan`,
CUPS daemon/client components, `sane-utils`, and the SANE runtime. The GTK
desktop's device section currently launches the external
`system-config-printer` and `simple-scan` applications when those commands
are installed. It is a launcher/integration point, not yet a native
printer-queue/job management UI or a complete scanner configuration/preview
workflow inside EMWAT.

The Linux SANE backend provides device discovery, capability inspection,
single-page scanning and guarded simplex ADF batch acquisition. Duplex ADF,
device-specific hardware acceptance, EMWAT's legacy GAM queue/driver parity,
and native in-app printer management remain open. The package therefore
provides the OS tooling and bridge foundation; do not describe it as complete
printer/scanner feature parity.

Persian font redistribution is tracked separately in [the 40-family candidate audit](PERSIAN-FONT-BUNDLE-AUDIT-2026-12-05.md). Those fonts are not part of this artifact until each upstream license and the extracted TTF/OTF payload have been verified.
