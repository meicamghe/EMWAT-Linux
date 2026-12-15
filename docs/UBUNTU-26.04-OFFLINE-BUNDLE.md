# Ubuntu 26.04 amd64 offline bundle

## Previous verified artifact — 2026-12-13

The latest branch artifact was built and installed by [workflow run 49093243709](https://github.com/meicamghe/EMWAT-Linux/actions/runs/49093243709) on tested code head `9bde5eacf92ecd59045f313be7ffa0ae59fe2a06`.

The application package now uses the driverless CUPS dependency set (`cups-daemon`, `cups-client`, `cups-core-drivers`, `cups-filters-core-drivers`, `cups-ipp-utils`, `python3-cups`, and `system-config-printer`) rather than the full `cups` metapackage. This retains IPP/PDF/PostScript/PWG-Raster/Apple-Raster/PCL driverless printing while avoiding Ghostscript's mandatory `fonts-urw-base35` dependency. Traditional vendor PPD/legacy filters are not included in this minimal offline base and may require separate, device-specific installation. The current user's optional Persian `fonts/` directory remains unbundled and is installed only if supplied.

**Current candidate note (2026-12-15):** the dependency set has been changed to this driverless CUPS baseline and the offline builder now rejects any `fonts-*`, `ttf-*`, `otf-*`, Ghostscript, or `libgs*` package. The revised archive has not yet completed its latest-head CI build; do not treat the older artifact above as containing this dependency correction.

- Artifact: `emwat-linux-offline-ubuntu-26.04-amd64`
- Artifact ID: `16667865354`
- ZIP size: 145,677,665 bytes
- ZIP SHA-256: `0c379be2b44c72dba36be7fb52eb4eb289b2ee0e5b6d5d04a73d5b3d9bf6036b`
- Inner TAR.GZ size: 145,633,563 bytes
- Inner TAR.GZ SHA-256: `3419c37aa53c2fc4ac921b9dd8ace7bab83c56c4d2c5d2e2b5ce3cb7ed4a6f15`
- All 236 internal `SHA256SUMS` entries passed independent verification.
- 229 Debian packages; no `libreoffice*.deb` packages; no bundled TTF/OTF fonts.
- The extracted `install-offline-bundle.sh` now has mode `0755`; the workflow explicitly extracts the archive and asserts that the installer is executable.
- The offline workflow installed the bundle in a clean Ubuntu 26.04 container with networking disabled. Python bridge, LibreOffice UNO, GTK desktop smoke test, Debian package lifecycle, and offline installer workflows all passed on this exact code head.
- The installer continues to support an optional sibling `fonts/` directory containing user-supplied `.ttf`/`.otf` files. Fonts are not downloaded or bundled; if no supported files are present, installation continues.

This verifies the artifact and the CI test image only. It does not prove installation on every updated Ubuntu desktop, live Almas request acceptance, Word field/signature parity, or physical printer/scanner support. Confirm the installed Writer core version on the target before installation.
---

Target: a clean Ubuntu 26.04 LTS amd64 installation with LibreOffice Writer already installed.

The bundle is intended to contain the EMWAT application and the dependency closure needed for its Linux desktop runtime, Writer UNO integration, and base printer/scanner services. LibreOffice Writer itself is deliberately excluded.

## Included by the application package dependency closure

- Python UNO bindings (python3-uno) for the installed LibreOffice.
- GTK 4 and PyGObject (gir1.2-gtk-4.0, python3-gi).
- CUPS daemon/client, driverless core filters, IPP utilities, and GTK printer configuration packages. The dependency set intentionally avoids the full `cups` metapackage / Ghostscript filter chain so the offline archive does not pull the Ubuntu URW PostScript font package.
- SANE runtime and command-line scanner tools.
- Python recovery support packages where recommended by the package.

The offline builder resolves the package closure inside a clean Ubuntu 26.04 amd64 container. It must not rely on packages preinstalled on the build runner. Installation uses the local APT repository and --no-download. The archive builder sets the extracted `install-offline-bundle.sh` executable so the documented `sudo ./install-offline-bundle.sh` command works directly.

## LibreOffice / python3-uno ABI compatibility

The offline bundle deliberately excludes `libreoffice-core` and `libreoffice-writer`, but it currently includes Ubuntu's `python3-uno` package. That package has an exact ABI dependency on the LibreOffice core version from the same Ubuntu archive snapshot.

For the latest fully inspected artifact built by workflow run `48044883866` (artifact ID `16160424086`), the packaged `python3-uno` dependency is:

```
libreoffice-core (= 4:26.2.7.3-0ubuntu0.26.04.1)
or libreoffice-core-nogui (= 4:26.2.7.3-0ubuntu0.26.04.1)
```

The installer checks the installed core version, selects the matching `python3-uno` package, and now passes that exact package version to APT. It aborts before package installation if no matching binding exists. This prevents a broken PyUNO ABI, but it also means that "Ubuntu 26.04 with LibreOffice installed" is not sufficient by itself: the installed Writer/core must match one of the bundle's supported UNO package versions.

Check the target before installing:

```sh
dpkg-query -W -f='${Version}\n' libreoffice-core libreoffice-core-nogui 2>/dev/null
dpkg-deb -f debs/python3-uno_*.deb Depends
```

Only one of `libreoffice-core` or `libreoffice-core-nogui` may be installed, so a missing-package message for the other is expected.

Latest artifact verification (run `48044883866`, artifact `16160424086`): 230 Debian packages, zero `libreoffice*.deb` packages, all three UNO ABI packages, and all 237 entries in `SHA256SUMS` independently verified. ZIP SHA-256: `68e057dec826362d1f153081b7b8ccbd4e38152cde486103efb2db2801afbb08`; inner tar.gz SHA-256: `9a47d8f05747f9cb69cee09e1e1e4a8e8a06b228c6c19df734dc3534cef72dfc`. The archive contains no user `fonts/` directory; optional fonts are supplied by the user. [Actions artifact page](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48044883866). The CI install test succeeded with Writer core 26.2.7.3 and the installer explicitly pins the matching UNO package version. The 26.2.5.2 and 26.2.6.3 bindings are metadata-checked; the full offline install smoke test currently uses a matching 26.2.7.3 Writer image. If the installed core differs from both supported versions, do not bypass the installer's guard. Rebuild the offline bundle against the target's LibreOffice archive version or deliberately update the existing LibreOffice installation from a matching offline package set. Do not silently bundle or upgrade LibreOffice as part of the EMWAT package.

The CI offline-install test uses a matching Ubuntu 26.04 package snapshot. It proves the bundle installs in that matched test image with networking disabled; it does not prove compatibility with every separately updated Ubuntu desktop.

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

Persian fonts are not downloaded or bundled. The user may place their own licensed `.ttf`/`.otf` files in a `fonts/` folder beside the extracted installer; the installer copies them to `/usr/local/share/fonts/truetype/emwat`, refreshes the font cache when `fc-cache` is available, and continues normally if the folder or supported font files are absent.


## Superseding artifact verification — branch code head 0d61bd0 (2026-12-08)

The latest offline installer run for code head `0d61bd0b934aa8a021c5ca309295ceb700896a7d` is [run 48044277013](https://github.com/meicamghe/EMWAT-Linux/actions/runs/48044277013), successful. Its artifact is `emwat-linux-offline-ubuntu-26.04-amd64`, artifact ID `16160087409`, size 147,900,333 bytes.

The downloaded ZIP and inner tarball were independently inspected:
- ZIP SHA-256: `3ba338ed43b41003a5c8806324e7b8badb2a153fba71370591f44224a576df7f`
- Inner tar.gz SHA-256: `a36220c54dc61e2226af25523fc5575be56ecf4cd4e5c338c0a7ab848a1dd53d`
- 230 Debian packages; no `libreoffice*.deb` packages.
- Both exact `python3-uno` ABI variants are present:
  - LibreOffice core `4:26.2.6.3-0ubuntu0.26.04.2`
  - LibreOffice core `4:26.2.7.3-0ubuntu0.26.04.1`
- All 237 entries in `SHA256SUMS` match their extracted file bytes.
- The installer selects the UNO binding matching the already-installed `libreoffice-core` or `libreoffice-core-nogui`; it does not install, upgrade, or downgrade LibreOffice.
- The packaged bridge retains the strict `init_origin_not_allowed` rejection and explicitly allows the captured Almas parent origin in `allowed_parent_origins`; POST `allowed_origins` remains loopback-only. The legacy empty-root probe and heartbeat routes are retained.
- The optional user-supplied `fonts/` directory remains unbundled. The installer copies supported `.ttf`/`.otf` files if supplied and continues when absent.

The CI run also completed the offline install test successfully in its matched Ubuntu 26.04 test image with networking disabled. This validates the tested image and artifact contents; it is not a substitute for installing on the user's actual Ubuntu desktop, verifying its installed LibreOffice version, and exercising the live Almas request path.
