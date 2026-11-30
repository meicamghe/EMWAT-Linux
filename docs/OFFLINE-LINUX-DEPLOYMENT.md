# Offline deployment of the native EMWAT bridge

This procedure prepares a source archive, a prebuilt Python wheel, and
operating-system packages on a connected machine, then transfers them to the
isolated Almas Linux machine. The archive intentionally excludes
EMWAT_Extracted.zip, Git metadata, virtual environments, Python caches, and
analysis-only binaries.

## 1. Create the source archive on a connected machine

Use a checkout of this branch and run:

```sh
bash scripts/make-offline-source-bundle.sh
```

The script uses pip's build isolation on the connected machine to produce a
wheel, stages only the required runtime source/configuration files, and writes:

- `dist/emwat-linux-offline-source.tar.gz`
- `dist/emwat-linux-offline-source.tar.gz.sha256`

The archive contains `offline-wheels/emwat_linux_bridge-*.whl`. The offline
installer detects that wheel and installs it with `--no-deps --no-index`,
so the target does not need to download or build Python packages. The wheel
is architecture-independent Python code; the system UNO bindings still come
from the target distribution.

## 2. Prepare OS packages on a matching connected machine

Use a clean/minimal machine or VM with the same Ubuntu/Debian release and CPU
architecture as the offline target. Package dependencies already installed
on the donor may not be downloaded by APT, so a pre-existing fully configured
desktop is not a reliable source for a complete dependency bundle.

On the connected donor:

```sh
mkdir -p ~/emwat-debs
sudo apt-get update
sudo apt-get --download-only \
  -o Dir::Cache::archives="$HOME/emwat-debs/" \
  install libreoffice-writer python3-uno python3-venv
sha256sum ~/emwat-debs/*.deb > ~/emwat-debs/SHA256SUMS
```

The donor should be a clean matching install so APT has to download the
dependency closure instead of relying on packages already present. Do not mix
packages from different distro releases or architectures.

## 3. Install on the offline target

Transfer the DEB directory, source archive, and SHA-256 sidecar. Verify hashes:

```sh
cd /path/to/emwat-debs
sha256sum -c SHA256SUMS
sudo apt install ./*.deb
cd /path/to/archive
sha256sum -c emwat-linux-offline-source.tar.gz.sha256
tar -xzf emwat-linux-offline-source.tar.gz
cd emwat-linux-offline-source
bash scripts/install-user-service.sh
```

The installer creates a system-site-packages virtual environment so the
distribution's PyUNO modules remain visible. It installs the bundled wheel
without contacting an index or resolving dependencies. PyUNO must belong to
the same system Python used by `python3`.

## 4. Verify

```sh
systemctl --user status emwat-linux-bridge.service
journalctl --user -u emwat-linux-bridge.service -n 100 --no-pager
~/.local/share/emwat-linux/venv/bin/emwat-linux-bridge-check
```

This checks local service installation and transport diagnostics only. It
does not prove the real Almas save/no-save round trip, image insertion,
signature rendering, or printer/scanner compatibility. Keep the existing
Wine Agent available for rollback until the Almas test passes.

## Important limits

- APT bundles are release- and architecture-specific.
- The donor must have a sufficiently complete APT package index and access to
  the correct repositories.
- The target still needs a logged-in graphical session and a functioning
  systemd user manager.
- If APT reports missing dependencies offline, the package bundle is
  incomplete; do not bypass dependency checks with forced dpkg installation.
- This is a source-plus-DEB transfer workflow, not a self-contained universal
  installer.
