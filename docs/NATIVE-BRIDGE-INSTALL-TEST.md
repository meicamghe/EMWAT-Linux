# Native EMWAT bridge — installation and first test

This package adds a user-level systemd service that runs the Python HTTP bridge
and opens each EditWordDocument session in a separate visible LibreOffice
Writer process. It does not use Wine.

## Evidence-backed settings

The current configuration is based on the captured Almas browser bridge:

- Local HTTP endpoint: 127.0.0.1:1984
- XHR Origin: http://127.0.0.1:1984
- Almas parent-page Referer origin observed in the init capture:
  https://automation.bsi.ir
- Method: EditWordDocument
- Successful response: HTTP 200, text/html; charset=ISO-8859-1, XML
  response-word envelope with a Base64 application/msword payload.

The installer creates a private environment file. Its parent origin must remain
an exact allowlisted origin; wildcard CORS is not enabled for POST requests.

## Prerequisites

On Ubuntu/Debian, install the native desktop dependencies using the distro
packages:

~~~sh
sudo apt install libreoffice-writer python3-uno
~~~

The installer expects:
- a running graphical desktop session (X11 or Wayland);
- soffice;
- python3, python3-uno, systemd --user;
- the repository checkout on the target Linux machine.

No Wine package or Windows EMWAT binary is used by this service.

## Install

From the repository root:

~~~sh
bash scripts/install-user-service.sh
~~~

Review ~/.config/emwat-linux/bridge.env. The captured default is
https://automation.bsi.ir. If the Almas installation uses another parent
origin, replace it with the exact origin shown by the browser address bar;
multiple verified origins may be comma-separated. Do not add paths or *.

The installer creates a venv with --system-site-packages so the distribution's
PyUNO modules remain visible, installs the local Python package without
downloading dependencies, installs a user systemd unit, and enables it for
the user session. It does not stop, disable, or delete the Wine service.

If port 1984 is still occupied by the Wine Agent, the installer leaves the
native unit installed but does not enable or start it. Stop that old service
using the service manager that owns it, then start the native service:

~~~sh
systemctl --user enable --now emwat-linux-bridge.service
~~~

If the old Agent is a system service rather than a user service, stop it through
its existing system-level service manager. Do not uninstall it until the
native test passes.

## Verify service startup

~~~sh
systemctl --user status emwat-linux-bridge.service
journalctl --user -u emwat-linux-bridge.service -n 100 --no-pager
~/.local/share/emwat-linux/venv/bin/emwat-linux-bridge-check
~~~

The diagnostic command must report both /healthz and /?heartbeat as ok.
It verifies transport only; it does not prove the document round trip.

## Almas test

1. Stop the old Wine Agent so port 1984 is free.
2. Start/restart emwat-linux-bridge.service.
3. Open the Almas page from the configured parent origin.
4. Open one test letter and confirm that a LibreOffice Writer window appears.
5. Edit a harmless test field, close Writer, and observe whether Almas receives
   and persists the returned letter.
6. Repeat with Save and with closing without pressing Save. Do not use a
   customer document for the first test.
7. Record the browser Network entry for POST /?invoke=... (status, request
   content type, response content type/length) and the service journal. Redact
   letter content, names, IDs, cookies, and tokens before sharing.

## Explicit limits — not yet a full EMWAT replacement

The current implementation opens the supplied DOC/CFB or DOCX document in
LibreOffice and returns a legacy Word DOC snapshot after confirmed close. The
successful response-word envelope is implemented from the captured protocol.
The LibreOffice close listener snapshots the document before the close is
completed, so an ordinary close (including closing without an explicit Save)
returns the latest snapshot; a vetoed Cancel keeps the session open.

Still not implemented or not proven:
- the complete EMWAT wordConfig field mapping and all template fields;
- letterImages and signData transformations, signatures and image placement;
- all Word formatting, permissions, print, scanner, TIFF and Excel workflows;
- the precise Almas error/cancel response contract;
- persistence in the real Almas deployment.

A non-returned document is reported as HTTP 500, never as a fabricated success
response. Do not treat service startup or a successful Writer open as proof of
Almas integration. Keep the Wine service available for rollback until the
Save/no-Save Almas test succeeds.
