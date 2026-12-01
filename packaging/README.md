# EMWAT Linux desktop launcher and user service

The Debian package installs the GTK application, diagnostics, a systemd user-unit template, and per-user install/remove helpers. The service runs in the logged-in graphical session (not as root) and launches the EMWAT control window, which starts the loopback bridge using the configured deployment composition.

The offline bundle installer attempts to enable and start the service for the user who invoked sudo, provided that user's systemd session bus is active. If installation was run without an active desktop session, log into Ubuntu and run:

```sh
emwat-linux-install-user-service
```

Check it with:

```sh
systemctl --user status emwat.service --no-pager -l
emwat-linux-doctor --json
```

The service is enabled for `graphical-session.target`, so it starts on future graphical logins. It runs as the normal desktop user; it does not require root or lingering.

Remove/disable it with:

```sh
emwat-linux-uninstall-user-service
```

The desktop launcher remains a per-user .desktop entry. Both launcher and service are user-scoped; neither installs LibreOffice Writer or configures hardware-specific printer/scanner drivers.
