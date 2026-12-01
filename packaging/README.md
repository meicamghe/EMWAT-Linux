# EMWAT Linux desktop launcher and user service

The offline bundle contains `install-offline-bundle.sh` and its matching
`emwat.service` in the same directory. The main installer copies that unit
into the invoking desktop user's `~/.config/systemd/user/emwat.service`.
No separate service-install script is required for the offline installation.

When the install is run with `sudo` from an active Ubuntu desktop session,
the installer reloads the user's systemd manager, enables and starts
`emwat.service`, and verifies that systemd reports it as active. It never
enables a root-owned graphical service and does not enable lingering.

If no user session bus is available during installation, the unit is still
copied into the user's configuration directory. After logging into the Ubuntu
desktop, run:

```sh
systemctl --user daemon-reload
systemctl --user enable --now emwat.service
systemctl --user is-active emwat.service
```

Check the runtime with:

```sh
systemctl --user status emwat.service --no-pager -l
emwat-linux-doctor --json
```

The service is enabled under `default.target` in the normal user's systemd manager, so it starts at desktop login and is not tied to the lifetime of `graphical-session.target`. It runs as the normal
desktop user. The desktop launcher remains a per-user .desktop entry and
starts the GTK control application directly. The package does not install LibreOffice Writer. It includes CUPS printer
management, the system printer configuration utility, SANE command-line
support, Simple Scan, AirScan and IPP-over-USB backends. Vendor-specific
printer/scanner drivers may still be required for some hardware.

The packaged `emwat-linux-install-user-service` helper remains available for
manual repair/reinstallation, but it is not required by the offline bundle
installer.
