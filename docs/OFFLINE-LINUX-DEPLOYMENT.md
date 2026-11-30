# Offline deployment of the native EMWAT bridge

This procedure prepares a source archive and operating-system packages on a
connected machine, then transfers them to the isolated Almas Linux machine.
The archive intentionally excludes EMWAT_Extracted.zip, Git metadata, virtual
environments, Python caches, and analysis-only binaries.

## 1. Create the source archive

From a clean checkout of this branch:

```sh
bash scripts/make-offline-source-bundle.sh
```

The script verifies the required installer/runtime files, creates
`dist/emwat-linux-offline-source.tar.gz`, checks that the user-supplied
`EMWAT_Extracted.zip` is absent, and prints the SHA-256 digest.

Transfer the archive and its digest to the offline computer using approved
removable media. The digest can be checked with `sha256sum -c`.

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
  install libreoffice-writer python3-uno python3-venv python3-pip python3-setuptools
sha256sum ~/emwat-debs/*.deb > ~/emwat-debs/SHA256SUMS
```

The donor should be a clean matching install so APT has to download the
dependency closure instead of relying on packages already present. Do not mix
packages from different distro releases or architectures.

## 3. Install on the offline target

Transfer the DEB directory and source archive. Verify hashes first:

```sh
cd /path/to/emwat-debs
sha256sum -c SHA256SUMS
sudo apt install ./*.deb
```

Extract the source archive, verify its digest, and run the installer from the
extracted directory:

```sh
sha256sum -c emwat-linux-offline-source.tar.gz.sha256
tar -xzf emwat-linux-offline-source.tar.gz
cd emwat-linux-offline-source
bash scripts/install-user-service.sh
```

The installer installs the local Python source with pip's dependency download
and build-isolation disabled. The bridge has no third-party Python runtime
dependencies declared in its current project metadata; PyUNO is provided by
the distribution package and must belong to the same system Python used by
`python3`.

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
