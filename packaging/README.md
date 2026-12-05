# EMWAT Linux service

The canonical user unit is `emwat-linux-bridge.service`. Installer also
creates `emwat.service` as a compatibility symlink to the same unit, so only
one bridge process exists. The per-user environment file is created only if
absent; existing settings are preserved. An XDG desktop-login helper imports
the real display and DBus variables and checks port 1984 before startup.

LibreOffice Writer is supplied by Ubuntu and is not included in the offline
bundle. Printer/scanner dependencies remain part of the application package.
