# Ubuntu 26.04 amd64 offline preview bundle

This bundle is built specifically for **Ubuntu 26.04 LTS, amd64**. It contains the EMWAT source tree, a prebuilt Python wheel, and the Ubuntu runtime .deb packages needed by the preview (including LibreOffice Writer, UNO, GTK 4, PyGObject, Python and Git).

## Build and obtain the archive

1. Open the repository's **Actions** tab.
2. Run **Build Ubuntu 26.04 amd64 offline bundle** with **Run workflow**, or push a change to the preview branch that touches one of its watched paths.
3. Wait for the workflow to finish successfully.
4. Open its run and download the artifact named `emwat-linux-ubuntu-26.04-amd64-offline`.
5. Copy the downloaded ZIP artifact to the Ubuntu 26.04 amd64 target machine. Extract the ZIP; inside it is `emwat-linux-ubuntu-26.04-amd64-offline.tar.gz`.

The workflow builds the runtime package closure in a clean Ubuntu 26.04 container and verifies that the local .deb files can be installed with APT's `--no-download` option. The GitHub Actions artifact is retained for 30 days, so save a copy somewhere safe.

## Install without network

Disconnect the target machine from the network, then extract the tarball and run:

```bash
tar -xzf emwat-linux-ubuntu-26.04-amd64-offline.tar.gz
cd <extracted-directory>
bash install-offline.sh
```

The installer checks Ubuntu release and architecture, installs only bundled Debian packages with `--no-download`, installs the bundled Python wheel without an index, runs the local runtime doctor, and creates the desktop launcher. It requires administrator authorization (sudo) for system packages. It refuses to overwrite an existing `~/.local/share/emwat-linux` directory.

Launch and diagnostics:

```bash
~/.local/bin/emwat-linux
~/.local/bin/emwat-linux-doctor
```

## Scope and limitations

- Exact target: Ubuntu 26.04 LTS, amd64. Do not use this archive on another Ubuntu release or architecture.
- The offline installer itself does not access the network. Building and downloading the artifact require a connected build/download machine.
- This is an engineering preview, not a stable EMWAT/Almas release. Successful package installation does not prove live Almas communication, document fidelity, printer/scanner support, or complete Save/Discard/Cancel protocol parity.
