# Ubuntu preview installer

This is a per-user engineering preview installer, not a production release.

## Supported target

The installer targets Ubuntu 22.04 LTS, 24.04 LTS and 26.04. It uses
Ubuntu's python3-uno, PyGObject and GTK 4 packages, then creates a Python
virtual environment with system-site-packages. UNO and GTK introspection
bindings are distribution-coupled and should not be replaced with arbitrary
pip wheels.

## Install

Download and inspect the script, then run it:

    curl -fL https://raw.githubusercontent.com/meicamghe/EMWAT-Linux/release/ubuntu-installer-preview/packaging/install-ubuntu-preview.sh -o install-emwat.sh
    less install-emwat.sh
    bash install-emwat.sh

The script installs system dependencies with apt, clones/fast-forwards the
preview branch under ~/.local/share/emwat-linux, installs the Python package
in a per-user virtual environment, creates wrappers in ~/.local/bin, runs
emwat-linux-doctor, and installs the desktop launcher.

It does not run the application as root. It refuses to overwrite local
modifications in an existing checkout. The uninstaller removes launchers only;
source and virtual environment are retained.

## Launch and diagnostics

    ~/.local/bin/emwat-linux
    ~/.local/bin/emwat-linux-doctor

If needed, add ~/.local/bin to PATH:

    echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.profile

## Test boundary

The current preview composition starts the configured loopback bridge and
LibreOffice Writer. This does not establish complete Almas compatibility.
First test with a controlled test account and a non-sensitive document. Save
is the recommended initial path. Do not treat Discard or Cancel as accepted
until exact Almas response behavior is captured and verified. Physical
scanner/printer and complete WordConfig/SignData parity are outside this
installer acceptance.

## Remove launchers

    bash ~/.local/share/emwat-linux/packaging/uninstall-ubuntu-preview.sh

The source checkout and virtual environment remain on disk for review.
