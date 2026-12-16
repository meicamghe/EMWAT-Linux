# Ubuntu 26.04 offline installer

Status: implementation added; the latest clean-container GitHub Actions run must pass before this bundle is accepted.
Target: Ubuntu 26.04 LTS (Resolute), amd64 only.

## Goal

Produce one transferable archive containing the EMWAT application package and
the complete APT dependency closure required by that package. The target
machine must not need internet access during installation.

The dependency closure is resolved inside a clean `ubuntu:26.04` amd64
container, not on the developer host. This avoids silently omitting packages
that happen to be preinstalled on a CI runner or build workstation.

The bundle includes:
- the `emwat-linux` Debian application package;
- GTK 4 / PyGObject runtime packages;
- LibreOffice Writer and the matching distro UNO bindings;
- Python runtime dependencies declared by the application package;
- the optional `python3-cryptography` and `python3-keyring` packages;
- a local APT package index, installer, target manifest and SHA-256 checksums.

## Build

Build host requirements: Docker with amd64 image support, `dpkg-deb`,
`sha256sum`, and `tar`.

From the repository root:

```sh
sh packaging/build-offline-bundle.sh 0.1.0 ./dist
```

Output:

```
dist/emwat-linux-offline-ubuntu-26.04-amd64.tar.gz
```

The builder downloads packages only while preparing the archive. It does not
install or remove packages on the build host; dependency resolution occurs in
a disposable Ubuntu 26.04 container.

## Service lifecycle after installation\n\nThe installer configures the canonical per-user unit `emwat-linux-bridge.service` and the `emwat.service` compatibility alias for the invoking desktop user. It never runs the bridge as root. If the install was run outside an active user session bus, log into the Ubuntu desktop and run:\n\n```sh\nsystemctl --user daemon-reload\nsystemctl --user enable --now emwat-linux-bridge.service\n```\n\nThe unit and desktop-login helper are included in the archive. See [EMWAT systemd service operations](EMWAT-SYSTEMD-SERVICE-OPERATIONS.md) for detailed lifecycle and recovery commands.\n\n## Install on the offline Ubuntu machine

1. Transfer the archive to the target machine using USB or another offline
   transfer method.
2. Extract it:

   ```sh
   tar -xzf emwat-linux-offline-ubuntu-26.04-amd64.tar.gz
   cd emwat-linux-offline-ubuntu-26.04-amd64
   ```

3. Install:

   ```sh
   sudo ./install-offline-bundle.sh
   ```

The installer verifies Ubuntu release, architecture, bundle target metadata,
and every bundled file checksum. It creates a temporary APT configuration
whose only source is the bundle's local file repository, refreshes that local
index, and installs with `--no-download`. It does not contact Ubuntu mirrors
or any other network endpoint.

After installation:

```sh
emwat-linux-doctor
emwat-linux
```

## Validation boundary

The workflow builds the archive on an Ubuntu 26.04 amd64 runner, then installs
it inside a clean Ubuntu 26.04 container with Docker networking disabled. It
checks package installation, Python/GTK module imports, and the diagnostic
command's UNO probe.

This proves offline package installation in that clean container when the
workflow passes. It does not prove a live Almas connection, real document
open/edit/save/close behavior, physical printer/scanner support, or production
deployment configuration. The normal application entry point must continue to
respect the explicit Almas endpoint/origin configuration and must not invent
a listener policy.

The archive is release-ready only after its workflow succeeds and its exact
artifact has been inspected. Do not label a preview bundle as a supported
Almas-compatible release.
