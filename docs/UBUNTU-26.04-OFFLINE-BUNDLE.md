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
- This package change does not by itself complete a printer/scanner management UI, install the previously tested per-user service behavior, or prove Almas/Writer workflow parity. Those remain implementation and acceptance gates.
- Do not treat successful offline package installation as proof of physical device support or production readiness.